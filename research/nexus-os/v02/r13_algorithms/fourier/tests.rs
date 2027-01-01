include!("algorithm.rs");
mod incumbent {include!("r12-connector.rs");}
#[test] fn exhaustive_qft_receipts(){
    for n in 1..=8{let size=1<<n;for b in 0..size{for inv in 0..=1{
        for j in 0..size{
            let args=[n,b,inv,j];
            assert_eq!(qft_opt(&args),incumbent::qft(&args),"{:?}",args);
        }
    }}}
}
#[test] fn all_signed_fresh_qft(){
    let mut seed=0x9fe5a9a8u32;
    for run in 0..160 {
        seed=seed.wrapping_mul(1664525).wrapping_add(1013904223);
        let n=1+run%8;let size=1<<n;let basis=seed%size;
        for inv in [false,true] {for j in 0..size {
            let v=qft_amplitude(n,basis,inv,j);
            let theta=TAU*(basis*j)as f64/size as f64*if inv{-1.}else{1.};
            let a=1./(size as f64).sqrt();
            assert!((v.re-theta.cos()*a).abs()<2e-13&&(v.im-theta.sin()*a).abs()<2e-13);
        }}
    }
}
#[test] fn qpe_full_amplitudes_and_receipts(){
    let mut seed=0x8c88be03u32;
    for t in 1..=8{let size=1<<t;
        for run in 0..96{
            seed=seed.wrapping_mul(1664525).wrapping_add(1013904223);
            let den=if run<16{size}else if run<32{2*size}else{1+seed%65536};
            seed=seed.wrapping_mul(1664525).wrapping_add(1013904223);
            let num=seed%den;
            let s=qpe_distribution(t,num,den);
            for j in 0..size{
                let(mut re,mut im)=(0.,0.);
                for k in 0..size{let ang=TAU*k as f64*(num as f64/den as f64-j as f64/size as f64);re+=ang.cos()/size as f64;im+=ang.sin()/size as f64;}
                let v=s[j as usize];assert!((v.re-re).abs()<4e-13&&(v.im-im).abs()<4e-13,"{t} {num}/{den} j{j}");
            }
            let args=[t,num,den];assert_eq!(qpe_opt(&args),incumbent::qpe(&args),"{args:?}");
        }
    }
}
#[test] fn reject_bad_and_ties(){
    for a in [vec![],vec![0,0,0,0],vec![9,0,0,0],vec![1,2,0,0],vec![1,0,2,0],vec![1,0,0,2],vec![u32::MAX,0,0,0]]{assert_eq!(qft_opt(&a),incumbent::qft(&a));assert!(qft_opt(&a).is_err());}
    for a in [vec![],vec![0,0,1],vec![9,0,1],vec![2,0,0],vec![2,2,2],vec![2,0,65537],vec![u32::MAX,0,1]]{assert_eq!(qpe_opt(&a),incumbent::qpe(&a));assert!(qpe_opt(&a).is_err());}
    for t in 1..=8 {for k in 0..1<<t{let a=[t,2*k+1,2<<t];assert_eq!(qpe_opt(&a),incumbent::qpe(&a),"{a:?}");}}
}
