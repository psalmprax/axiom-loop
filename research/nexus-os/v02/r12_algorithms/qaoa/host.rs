mod algorithm;
fn main(){
 let a:Vec<String>=std::env::args().skip(1).collect();
 let nums:Vec<u32>=a.iter().map(|x|x.parse().unwrap()).collect();
 if nums.len()==4 {
  match algorithm::qaoa_grid_point(&nums[..2],nums[2],nums[3]){
   Ok((p,n))=>{print!("P");for x in &p[..n]{print!(" {:.17}",x);}println!();}
   Err(e)=>println!("ERR {e}")
  }
 }else{match algorithm::qaoa(&nums){
  Ok((p,n))=>{print!("R");for x in &p[..n]{print!(" {x}");}println!();}
  Err(e)=>println!("ERR {e}")
 }}
}
