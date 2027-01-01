//! Bounded NEXUS-Q algorithm source/service. Each module has disjoint ownership.
#[path="../r12_algorithms/fourier/algorithm.rs"] mod fourier;
#[path="../r12_algorithms/grover/algorithm.rs"] mod grover;
#[path="../r12_algorithms/shor/algorithm.rs"] mod shor;
#[path="../r12_algorithms/vqe/algorithm.rs"] mod vqe;
#[allow(dead_code)]
#[path="../r12_algorithms/qaoa/algorithm.rs"] mod qaoa;
#[path="../r12_algorithms/hhl/algorithm.rs"] mod hhl;
#[allow(dead_code)]
#[path="../r13_algorithms/fourier/algorithm.rs"] mod opt_fourier;
#[allow(dead_code)]
#[path="../r13_algorithms/grover/algorithm.rs"] mod opt_grover;
#[allow(dead_code)]
#[path="../r13_algorithms/shor/algorithm.rs"] mod opt_shor;
#[allow(dead_code)]
#[path="../r13_algorithms/vqe/algorithm.rs"] mod opt_vqe;
#[allow(dead_code)]
#[path="../r13_algorithms/qaoa/algorithm.rs"] mod opt_qaoa;
#[allow(dead_code)]
#[path="../r13_algorithms/hhl/algorithm.rs"] mod opt_hhl;
#[repr(C)]
#[derive(Clone, Copy, Debug, PartialEq, Eq)]
pub struct NxAlgorithmResult {pub version:u32,pub kind:u32,pub count:u32,pub reserved:u32,pub values:[i64;16]}
const _:()=assert!(core::mem::size_of::<NxAlgorithmResult>()==144);
const MAX_ARGS:usize=67;
fn whitespace(x:u8)->bool{matches!(x,b' '|b'\t'|b'\r'|b'\n')}
fn word<'a>(s:&mut &'a [u8])->Option<&'a[u8]>{let mut a=0;while a<s.len()&&whitespace(s[a]){a+=1} let mut z=a;while z<s.len()&&!whitespace(s[z]){z+=1} let w=&s[a..z];*s=&s[z..];if w.is_empty(){None}else{Some(w)}}
fn number(w:&[u8], signed:bool)->Option<u32>{let neg=w.first()==Some(&b'-');let d=if neg{if !signed{return None} &w[1..]}else{w};if d.is_empty(){return None} let mut n=0u32;for &c in d{if !c.is_ascii_digit(){return None} n=n.checked_mul(10)?.checked_add((c-b'0')as u32)?;}if neg{if n==0||n>0x80000000{return None}Some(0u32.wrapping_sub(n))}else if signed&&n>0x7fffffff{None}else{Some(n)}}
pub fn evaluate(mut src:&[u8])->Result<NxAlgorithmResult,u32>{if src.is_empty()||src.len()>960{return Err(4)}if word(&mut src)!=Some(b"algorithm"){return Err(4)}let kind=match word(&mut src){Some(b"qft")=>1,Some(b"qpe")=>2,Some(b"grover")=>3,Some(b"shor")=>4,Some(b"vqe")=>5,Some(b"qaoa")=>6,Some(b"hhl")=>7,Some(b"opt-qft")=>8,Some(b"opt-qpe")=>9,Some(b"opt-grover")=>10,Some(b"opt-shor")=>11,Some(b"opt-vqe")=>12,Some(b"opt-qaoa")=>13,Some(b"opt-hhl")=>14,_=>return Err(5)};let mut args=[0u32;MAX_ARGS];let mut k=0;while let Some(w)=word(&mut src){if k==MAX_ARGS{return Err(4)}let signed=(kind==5||kind==12)&&k>=4&&k%2==0;args[k]=number(w,signed).ok_or(4u32)?;k+=1;}let a=&args[..k];let (mut values,count)=match kind{1=>fourier::qft(a),2=>fourier::qpe(a),3=>grover::grover(a),4=>shor::shor(a),5=>vqe::vqe(a),6=>qaoa::qaoa(a),7=>hhl::hhl(a),8=>opt_fourier::qft_opt(a),9=>opt_fourier::qpe_opt(a),10=>opt_grover::grover_opt(a),11=>opt_shor::shor_opt(a),12=>opt_vqe::vqe_opt(a),13=>opt_qaoa::qaoa_opt(a),14=>opt_hhl::hhl_opt(a),_=>unreachable!()}?;let expected=[0,8,9,16,16,16,12,16][((kind-1)%7+1) as usize];if count!=expected{return Err(6)}for x in &mut values[count..]{*x=0}Ok(NxAlgorithmResult{version:1,kind,count:count as u32,reserved:0,values})}
/// Caller owns input and out buffers; on refusal out is unchanged. No raw user pointers admitted.
#[no_mangle]
pub unsafe extern "C" fn nx_eval_algorithm(src:*const u8,len:usize,out:*mut NxAlgorithmResult)->u32{if src.is_null()||out.is_null()||len==0||len>960||((out as usize)%core::mem::align_of::<NxAlgorithmResult>()!=0){return 6}match evaluate(unsafe{core::slice::from_raw_parts(src,len)}){Ok(r)=>{unsafe{out.write(r)};0},Err(e)=>e}}
