mod algorithm;
mod baseline;
fn main(){
 let mut a=std::env::args().skip(1);let which=a.next().unwrap().parse::<u32>().unwrap();
 let args:Vec<u32>=a.map(|s|s.parse().unwrap()).collect();
 let t=std::time::Instant::now();
 let r=if which==0{baseline::vqe(&args)}else{algorithm::vqe_opt(&args)}.unwrap();
 println!("{} {} {}",t.elapsed().as_nanos(),r.0[0],r.0[3]);
}
