include!("algorithm.rs");
#[test] fn exact_small_dft_columns() {
    for n in 1..=5 {let size=1<<n;
        for i in 0..size {for inv in [false,true] {
            let (mut s,count)=qft_state(n,i,inv);
            for (j,v) in s[..size].iter().enumerate() {
                let angle=TAU*(i*j) as f64/size as f64*if inv{-1.0}else{1.0};
                let amp=1.0/(size as f64).sqrt();
                assert!((v.re-angle.cos()*amp).abs()<2e-13);
                assert!((v.im-angle.sin()*amp).abs()<2e-13);
            }
            assert_eq!(count.h,n as i64); assert_eq!(count.cp,(n*(n-1)/2) as i64);
            transform(&mut s[..size],n,!inv,&mut Count::default());
            for (j,v) in s[..size].iter().enumerate() {
                assert!((v.re-if j==i {1.0}else{0.0}).abs()<2e-13 && v.im.abs()<2e-13);
            }
        }}
    }
}
#[test] fn fresh_wide_dft_and_phase_oracle() {
    let mut rng=0x5badbeef_u32;
    for run in 0..120 {
        rng=rng.wrapping_mul(1664525).wrapping_add(1013904223);
        let n=6+run%3;let size=1<<n;let basis=rng as usize%size;
        let (s,_)=qft_state(n,basis,run%2==0);
        for (j,v) in s[..size].iter().enumerate() {
            let a=TAU*(basis*j) as f64/size as f64*if run%2==0{-1.0}else{1.0};
            let amp=1.0/(size as f64).sqrt();
            assert!((v.re-a.cos()*amp).abs()<3e-13&&(v.im-a.sin()*amp).abs()<3e-13);
        }
    }
    for t in 1..=8 {let size=1<<t;
        for _ in 0..17 {
            rng=rng.wrapping_mul(1664525).wrapping_add(1013904223);
            let d=1+rng%65536;
            rng=rng.wrapping_mul(1664525).wrapping_add(1013904223);
            let p=rng%d; let (state,_)=qpe_state(t,p,d);
            for j in 0..size {
                // Independent direct Fourier sum of analytic pre-IQFT eigenphases.
                let mut re=0.0;let mut im=0.0;
                for k in 0..size {
                    let a=TAU*k as f64*(p as f64/d as f64-j as f64/size as f64);
                    re+=a.cos()/size as f64; im+=a.sin()/size as f64;
                }
                assert!(state[j].p()<1e-25);
                let v=state[j|size];
                assert!((v.re-re).abs()<3e-13&&(v.im-im).abs()<3e-13);
            }
            let result=qpe(&[t as u32,p,d]).unwrap().0;
            assert_eq!(result[2],1_000_000_000);
            assert!((state[(result[0] as usize)|size].p()*SCALE-result[1] as f64).abs()<=0.50001);
        }
    }
}
#[test] fn public_contract_negatives_and_ties() {
    assert_eq!(qft(&[]),Err(1));assert_eq!(qft(&[0,0,0,0]),Err(2));
    assert_eq!(qft(&[9,0,0,0]),Err(2));assert_eq!(qft(&[1,2,0,0]),Err(2));
    assert_eq!(qft(&[1,0,2,0]),Err(2));assert_eq!(qft(&[1,0,0,2]),Err(2));
    assert_eq!(qpe(&[]),Err(1));assert_eq!(qpe(&[9,0,1]),Err(2));
    assert_eq!(qpe(&[2,0,0]),Err(2));assert_eq!(qpe(&[2,2,2]),Err(2));
    assert_eq!(qpe(&[2,0,65537]),Err(2));assert_eq!(qpe(&[u32::MAX,0,1]),Err(2));
    assert_eq!(qft(&[2,1,0,1]).unwrap().0[..8],[0,500000000,250000000,1000000000,2,1,1,2]);
    let exact=qpe(&[8,77,256]).unwrap();assert_eq!(exact.0[..9],[77,1000000000,1000000000,77,16,36,4,1,9]);
    let tie=qpe(&[2,1,8]).unwrap();assert_eq!(tie.0[0],0);assert_eq!(tie.0[3],1);
}
