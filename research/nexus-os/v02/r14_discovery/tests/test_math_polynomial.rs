#[path="../../rust/math_polynomial.rs"] mod math_polynomial;
use math_polynomial::discover;

// Deliberately independent arithmetic: construct each basis factor as the
// falling factorial divided by factorial, using i128 on this host only.
fn oracle(coeff: &[i64], n: usize) -> i64 {
    let n = n as i128;
    let mut sum = 0i128;
    for (k, &c) in coeff.iter().enumerate() {
        let numerator: i128 = (0..k).map(|j| n-j as i128).product();
        let denominator: i128 = (1..=k).map(|j| j as i128).product();
        assert_eq!(numerator % denominator, 0);
        sum += numerator / denominator * c as i128;
    }
    i64::try_from(sum).unwrap()
}

fn generated(coef: &[i64], count: usize) -> Vec<i64> {
    (0..count).map(|n| oracle(coef,n)).collect()
}

#[test]
fn signed_exact_minimal_degree_and_holdout() {
    // All six degrees, fourteen positive / negative / zero coefficient
    // patterns, each with three training excesses. The top-degree
    // coefficient stays nonzero and the values stay within the native bound.
    let mut accepts=0;
    let mut rejects=0;
    let mut oracle_comparisons=0;
    for degree in 0..=5 {
        for seed in 0..14i64 {
            for extra in 0..3 {
                let mut expected = [0i64; 6];
                for (k,c) in expected[..=degree].iter_mut().enumerate() {
                    *c = ((seed + 11)*(k as i64 + 13)*7 % 17) - 8;
                }
                if expected[degree]==0 { expected[degree]=1; }
                let train=degree+2+extra;
                let values=generated(&expected[..=degree],train+5);
                assert!(values.iter().all(|v| v.abs()<=1_000_000));
                let (actual,ncoef,denom)=discover(&values,train).unwrap();
                assert_eq!((actual,ncoef,denom),(expected,degree+1,1));
                accepts+=1;
                for (j,&v) in values.iter().enumerate() {
                    assert_eq!(oracle(&actual[..ncoef],j),v);
                    oracle_comparisons+=1;
                }
                // Independent hostile change in each held-out observation:
                // the same training prefix must not trigger refitting.
                for j in train..values.len() {
                    let mut bad=values.clone();
                    bad[j]+=1;
                    assert!(discover(&bad,train).is_none());
                    rejects+=1;
                }
                // Perturb the final redundant training observation. A
                // higher-degree unsupported candidate cannot be accepted
                // because the untouched holdout constrains the polynomial.
                let mut bad=values.clone();
                bad[train-1]+=1;
                assert!(discover(&bad,train).is_none());
                rejects+=1;
            }
        }
    }
    println!("signed_discovery_accepts={accepts} mutated_cases_rejected={rejects} oracle_comparisons={oracle_comparisons}");
}
#[test]
fn exact_integer_valued_polynomial_is_not_integer_monomial_only() {
    // x(x-1)/2+1; the half-rational monomial coefficients are represented
    // exactly by the integer-valued binomial basis.
    assert_eq!(discover(&[1,1,2,4,7,11,16,22],5),Some(([1,0,1,0,0,0],3,1)));
    assert_eq!(discover(&[0,0,0,0,0,0],3),Some(([0;6],1,1)));
    assert_eq!(discover(&[7,7,7,7],2),Some(([7,0,0,0,0,0],1,1)));
}
#[test]
fn all_64_points_and_limits() {
    let values=generated(&[-20,17,-9,3,-1],64);
    assert_eq!(discover(&values,58),Some(([-20,17,-9,3,-1,0],5,1)));
    let constant=[-1_000_000;64];
    assert_eq!(discover(&constant,62),Some(([-1_000_000,0,0,0,0,0],1,1)));
    let slope=generated(&[-1_000_000,30000],64);
    assert_eq!(discover(&slope,60),Some(([-1_000_000,30000,0,0,0,0],2,1)));
}
#[test]
fn ambiguous_and_malformed_inputs() {
    let degree5=generated(&[1,2,3,4,5,6],12);
    let degree6=generated(&[1,2,3,4,5,6,7],12);
    let cases: Vec<(&[i64],usize)> = vec![
        (&degree5,6), // no redundant training observation
        (&degree6,9), // outside candidate family
        (&degree5,11), // one holdout
        (&degree5,13), // training > all observations
        (&[],0), (&[1,1,1],1), (&[1,1,1],2), (&[1,1,1,1,1],0),
        (&[i64::MIN,0,0,0],2), (&[i64::MAX,0,0,0],2),
        (&[-1_000_001,0,0,0],2), (&[1_000_001,0,0,0],2),
        (&[0,0,0,1_000_001],2), (&[0;65],60),
        (&[1,2,4,8,16,32,64,128,256],7), // geometric not polynomial
        (&[0,1,1,2,3,5,8,13,21],7), // Fibonacci not polynomial
    ];
    for (idx,(v,t)) in cases.iter().enumerate() {
        assert!(discover(v,*t).is_none(),"accepted malformed/ambiguous/unsupported {idx}");
    }
    println!("boundary_unsupported_rejected={}",cases.len());
}
