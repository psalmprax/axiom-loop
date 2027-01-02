mod algorithm;
mod baseline;
use std::{time::Instant,hint::black_box};
fn main(){
 let mut graphs=Vec::<[u32;2]>::new();
 for n in 2..=6{for mask in 1..(1<<(n*(n-1)/2)){graphs.push([n,mask]);}}
 let mut digest=0u64;let mut maxerr=0f64;let mut checks=0usize;
 let start=Instant::now();
 for g in &graphs{
   let base=baseline::qaoa(g);let opt=algorithm::qaoa_opt(g);
   assert_eq!(base,opt,"graph {:?}",g);
   let (v,len)=opt.unwrap();for &x in &v[..len]{digest=digest.rotate_left(5)^x as u64;}
 }
 let seconds=start.elapsed().as_secs_f64();
 // Exhaustive original grid points for a bounded independent parity check
 // of native probabilities; 4 selected graphs and all 128 angles.
 for g in [[2,1],[3,7],[4,33],[6,32767]] {
   for gamma in 0..16{for beta in 0..8{
      let(a,n)=baseline::qaoa_grid_point(&g,gamma,beta).unwrap();
      let(b,m)=algorithm::qaoa_opt_grid_point(&g,gamma,beta).unwrap();
      assert_eq!(n,m);for i in 0..n{let e=(a[i]-b[i]).abs();maxerr=maxerr.max(e);assert!(e<1e-12);checks+=1;}
   }}
 }
 let workload:Vec<_>=graphs.iter().step_by(37).copied().collect();
 let mut before=Vec::new();let mut after=Vec::new();let mut ds=0u64;
 // Warm repeated same workload, alternate execution order.
 for rep in 0..11{
    for opt in [rep%2==0,rep%2!=0]{
        let now=Instant::now();let mut d=0u64;
        for g in &workload{let (v,_)=if opt{algorithm::qaoa_opt(black_box(g))}else{baseline::qaoa(black_box(g))}.unwrap();d=d.rotate_left(5)^v[4] as u64;}
        let ms=now.elapsed().as_secs_f64()*1000.;if opt{after.push(ms);}else{before.push(ms);}
        if ds==0{ds=d;}else{assert_eq!(d,ds);}
    }
 }
 before.sort_by(f64::total_cmp);after.sort_by(f64::total_cmp);
 println!("{{\"graphs_exhaustive\":{},\"baseline_candidate_exact_matches\":{},\"digest\":\"{:016x}\",\"exhaustive_pair_seconds\":{},\"probability_values\":{},\"max_probability_error\":{},\"warm_graphs_per_round\":{},\"warm_rounds\":{},\"warm_baseline_ms\":{:?},\"warm_candidate_ms\":{:?},\"warm_median_speedup\":{},\"scope\":\"native CPU, matched complete output\"}}",
 graphs.len(),graphs.len(),digest,seconds,checks,maxerr,workload.len(),before.len(),before,after,before[before.len()/2]/after[after.len()/2]);
}
