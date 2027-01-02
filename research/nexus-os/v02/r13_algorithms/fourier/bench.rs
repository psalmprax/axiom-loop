mod challenger {include!("algorithm.rs");}
mod incumbent {include!("r12-connector.rs");}
use std::{hint::black_box,time::Instant,env};
type Call=fn(&[u32])->Result<([i64;16],usize),u32>;
fn execute(f:Call,args:&[u32],repeats:u32)->u128{
    let start=Instant::now();
    for _ in 0..repeats{black_box(f(black_box(args))).unwrap();}
    start.elapsed().as_nanos()
}
fn main(){
    let a:Vec<_>=env::args().collect();
    if a.len()>1{
        let variant=&a[1];let kind=&a[2];
        let f:Call=match(variant.as_str(),kind.as_str()){("old","qft")=>incumbent::qft,("new","qft")=>challenger::qft_opt,("old","qpe")=>incumbent::qpe,("new","qpe")=>challenger::qpe_opt,_=>panic!()};
        let args:Vec<u32>=a[3..].iter().map(|x|x.parse().unwrap()).collect();
        println!("{}",execute(f,&args,1));return;
    }
    let(mut seed,repeat)=(0x17f3b42du32,128);
    println!("kind,width,cases,repeats,old_ns,new_ns");
    for kind in ["qft","qpe_nondyadic","qpe_dyadic"]{
        let(old,new):(Call,Call)=if kind=="qft"{(incumbent::qft,challenger::qft_opt)}else{(incumbent::qpe,challenger::qpe_opt)};
        for n in 1..=8{
            let(mut a,mut b)=(0,0);
            for case in 0..32{
                seed=seed.wrapping_mul(1664525).wrapping_add(1013904223);
                let dim=1<<n;
                let x=seed%dim;
                seed=seed.wrapping_mul(1664525).wrapping_add(1013904223);
                let args=match kind{"qft"=>vec![n,x,case%2,seed%dim],"qpe_dyadic"=>vec![n,x,dim],_=>{let den=3+2*(seed%32767);vec![n,1+seed%(den-1),den]}};
                assert_eq!(old(&args),new(&args));
                if case%2==0{a+=execute(old,&args,repeat);b+=execute(new,&args,repeat);}
                else{b+=execute(new,&args,repeat);a+=execute(old,&args,repeat);}
            }
            println!("{kind},{n},32,{repeat},{a},{b}");
        }
    }
}
