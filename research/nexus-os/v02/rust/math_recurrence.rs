//! Bounded exact homogeneous recurrence discovery from an integer sequence.
//! Fits on the training prefix only; validation checks two or more later
//! observations without refitting. Minimal uniquely identified order 1 or 2.
//! An admitted relation is evidence on the supplied data, not a proof of
//! extrapolation, causality, or novelty.
const MAX_VALUE: i64 = 1_000_000;
const MAX_LEN: usize = 64;
type Model = ([i64; 6], usize, i64);

fn gcd(mut a: u64, mut b: u64) -> u64 {
    while b != 0 {
        let r = a % b;
        a = b;
        b = r;
    }
    a
}

// All denominators and coefficients come from <=2x2 integer determinants.
// Normalize jointly, rather than each coefficient separately.
fn normalize(mut coeff: [i64; 6], order: usize, mut denom: i64) -> Option<Model> {
    if denom == 0 { return None; }
    if denom < 0 {
        denom = denom.checked_neg()?;
        for c in &mut coeff[..order] { *c = c.checked_neg()?; }
    }
    let mut g = denom.unsigned_abs();
    for &c in &coeff[..order] { g = gcd(g, c.unsigned_abs()); }
    let g = i64::try_from(g).ok()?;
    for c in &mut coeff[..order] { *c /= g; }
    Some((coeff, order, denom / g))
}

fn det(a: i64, b: i64, c: i64, d: i64) -> Option<i64> {
    a.checked_mul(d)?.checked_sub(b.checked_mul(c)?)
}

fn agrees(values: &[i64], model: &Model) -> bool {
    let (coeff, order, denom) = model;
    for n in *order..values.len() {
        let Some(lhs) = values[n].checked_mul(*denom) else { return false; };
        let mut rhs = 0i64;
        for k in 0..*order {
            let Some(term) = coeff[k].checked_mul(values[n-k-1]) else { return false; };
            let Some(next) = rhs.checked_add(term) else { return false; };
            rhs = next;
        }
        if lhs != rhs { return false; }
    }
    true
}

fn fit_order1(train: &[i64]) -> Option<Model> {
    if train.len() < 3 { return None; }
    // A nonzero antecedent identifies the only possible first-order ratio.
    let j = (1..train.len()).find(|&n| train[n-1] != 0)?;
    let mut c = [0; 6];
    c[0] = train[j];
    let model = normalize(c, 1, train[j-1])?;
    agrees(train, &model).then_some(model)
}

fn fit_order2(train: &[i64]) -> Option<Model> {
    if train.len() < 5 { return None; }
    // Find a rank-two training design; rank-deficient designs are never
    // assigned arbitrary parameter values. Only two pivots are necessary.
    let j = (2..train.len()).find(|&n| train[n-1] != 0 || train[n-2] != 0)?;
    for k in j+1..train.len() {
        let (a, b) = (train[j-1], train[j-2]);
        let (c, d) = (train[k-1], train[k-2]);
        let denom = det(a, b, c, d)?;
        if denom == 0 { continue; }
        let mut coeff = [0; 6];
        coeff[0] = det(train[j], b, train[k], d)?;
        coeff[1] = det(a, train[j], c, train[k])?;
        let model = normalize(coeff, 2, denom)?;
        return agrees(train, &model).then_some(model);
    }
    None
}

/// Return ((coefficients padded to six), order, positive shared denominator)
/// for the lowest-order unique exact homogeneous relation in the supported
/// family: denom*y[n]=sum_{j=0}^{order-1} coeff[j]*y[n-j-1].
///
/// A training fit is accepted only with redundant observations and >=2
/// held-out predictions. Models are selected without consulting holdout
/// values; a failed holdout is a refusal rather than a chance to refit.
pub fn discover(values: &[i64], train: usize) -> Option<Model> {
    if values.len() > MAX_LEN || train < 3 || train > values.len().saturating_sub(2)
        || values.iter().any(|&v| !(-MAX_VALUE..=MAX_VALUE).contains(&v)) {
        return None;
    }
    let prefix = &values[..train];
    let model = fit_order1(prefix).or_else(|| fit_order2(prefix))?;
    agrees(values, &model).then_some(model)
}

#[cfg(test)]
mod tests {
    use super::*;
    fn expect(v: &[i64], t: usize, c: &[i64], d: i64) {
        let (got, order, denom) = discover(v, t).unwrap();
        assert_eq!(order, c.len());
        assert_eq!(&got[..order], c);
        assert!(got[order..].iter().all(|&x| x == 0));
        assert_eq!(denom, d);
    }
    #[test] fn exact_examples() {
        expect(&[1, 2, 4, 8, 16, 32], 4, &[2], 1);
        expect(&[16, -24, 36, -54, 81], 3, &[-3], 2);
        expect(&[1000000, -1000000, 1000000, -1000000, 1000000], 3, &[-1], 1);
        expect(&[9, 0, 0, 0, 0], 3, &[0], 1);
        expect(&[0, 1, 1, 2, 3, 5, 8, 13], 6, &[1, 1], 1);
        expect(&[0, 1, 0, 1, 0, 1, 0], 5, &[0, 1], 1);
        expect(&[730,245,85,35,25,35,65], 5, &[7, -2], 3);
    }
    #[test] fn refuse_bad_and_short() {
        for (v,t) in [
            (&[0,0,0,0,0,0][..],4), (&[1,2,4,8,17][..],3),
            (&[1,2,4,8][..],3), (&[1,2,4,8,16][..],2),
            (&[1,2,4,8,16][..],usize::MAX), (&[0,1,1,2,3,5][..],4),
            (&[0,1,1,2,3,5,9][..],5), (&[0,1,1,2,4,5,8][..],5),
            (&[1,1,1,1,1000001][..],3), (&[1,1,1,1,i64::MIN][..],3),
        ] { assert_eq!(discover(v,t),None,"v={v:?}, train={t}"); }
        assert_eq!(discover(&[1;65],63),None);
    }
}
