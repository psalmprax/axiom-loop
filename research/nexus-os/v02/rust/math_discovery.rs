//! Native finite-data mathematical hypothesis discovery. No extrapolation claim.
//! Train-only candidate synthesis, independent residual replay, fail-closed ABI.
#[path="math_polynomial.rs"] mod polynomial;
#[path="math_recurrence.rs"] mod recurrence;
#[path="math_conic.rs"] mod conic;

const MAX: usize = 64;
const CAP: i64 = 1_000_000;
pub type Receipt = [i64; 12];

fn shape(kind:u32, train:usize, values:&[i64]) -> Option<usize> {
    if values.len()>MAX || values.iter().any(|&v| !(-CAP..=CAP).contains(&v)) {return None}
    let (observations, min_train)=match kind {
        1=>(values.len(),2),2=>(values.len(),3),
        3 if values.len()%2==0=>(values.len()/2,3), _=>return None,
    };
    if train<min_train || observations.checked_sub(train)?<2{return None}
    Some(observations-train)
}
fn gcd(mut a:u64,mut b:u64)->u64 {while b!=0{let r=a%b;a=b;b=r;}a}

// A nonzero minor modulo a prime certifies nonzero rational rank. The
// direct relation gives an upper rank bound; modular elimination supplies a
// lower bound without reusing the checked-i128 nullspace solver. If all three
// primes hide an independent minor, conservatively abstain.
fn conic_rank(values:&[i64],columns:usize,modulus:i64)->usize {
    let mut m=[[0i64;6];32];
    let rows=values.len()/2;
    for (i,p) in values.chunks_exact(2).enumerate(){
        let x=p[0];let y=p[1];
        for (j,a) in [1,x,y,x*x,x*y,y*y].into_iter().take(columns).enumerate(){m[i][j]=a.rem_euclid(modulus)}
    }
    let mut rank=0;
    for col in 0..columns {
        let Some(p)=(rank..rows).find(|&r|m[r][col]!=0)else{continue};
        m.swap(rank,p);let pivot=m[rank][col];
        for r in rank+1..rows {
            let b=m[r][col];if b==0{continue}
            for c in col..columns {m[r][c]=(pivot*m[r][c]-b*m[rank][c]).rem_euclid(modulus)}
        }
        rank+=1;
        if rank==rows{break}
    }
    rank
}

// Independent value replay: not a claim that data identify a universal law.
// Recurrence evaluated as an integer identity, conic evaluated directly, and
// polynomial evaluated via Pascal's triangle rather than the solver's update.
fn replay(kind:u32, train:usize, values:&[i64], r:&Receipt)->bool {
    let Some(holdout)=shape(kind,train,values) else{return false};
    if r[0]!=i64::from(kind)||r[1]!=1||r[3]!=train as i64||r[4]!=holdout as i64{return false}
    let Ok(n)=usize::try_from(r[2]) else{return false};
    if !(1..=6).contains(&n)||r[5]<=0||r[6+n..].iter().any(|&x|x!=0){return false}
    let c=&r[6..6+n];
    match kind {
        1 => {
            if r[5]!=1||train<n+1||(n>1&&c[n-1]==0){return false}
            let mut row=[0i128;6];row[0]=1;
            for &y in values {
                let v=c.iter().zip(row).map(|(&a,b)|i128::from(a)*b).sum::<i128>();
                if v!=i128::from(y){return false}
                for k in (1..6).rev(){row[k]+=row[k-1]}
            } true
        },
        2 => {
            if n>2||train<2*n+1||c.iter().fold(r[5] as u64,|g,&v|gcd(g,v.unsigned_abs()))!=1{return false}
            // Independently certify the training design has full column
            // rank. Rank two also rules out any identifiable order-one fit.
            if n==1 {
                if !values[..train-1].iter().any(|&v|v!=0){return false}
            } else {
                let mut rank2=false;
                for i in 2..train {
                    for j in i+1..train {
                        if i128::from(values[i-1])*i128::from(values[j-2])!=i128::from(values[j-1])*i128::from(values[i-2]){rank2=true;break}
                    } if rank2{break}
                }
                if !rank2{return false}
            }
            for k in n..values.len(){
                let sum=(0..n).map(|j|i128::from(c[j])*i128::from(values[k-j-1])).sum::<i128>();
                if sum!=i128::from(r[5])*i128::from(values[k]){return false}
            } true
        },
        3 => {
            if !matches!(n,3|6)||r[5]!=1||train<n||c.iter().fold(0,|g,&v|gcd(g,v.unsigned_abs()))!=1||
                c.iter().find(|&&v|v!=0).copied().unwrap_or(0)<=0{return false}
            if ![1_000_000_007,1_000_000_009,998_244_353].iter().any(|&p|conic_rank(&values[..2*train],n,p)==n-1){return false}
            for (i,p) in values.chunks_exact(2).enumerate(){
                if values[..2*i].chunks_exact(2).any(|q|q==p){return false}
                let x=i128::from(p[0]);let y=i128::from(p[1]);let f=[1,x,y,x*x,x*y,y*y];
                if c.iter().zip(f).map(|(&a,b)|i128::from(a)*b).sum::<i128>()!=0{return false}
            } true
        },
        _=>false,
    }
}

fn discover(kind:u32,train:usize,values:&[i64])->Option<Receipt>{
    let holdout=shape(kind,train,values)?;
    let mut r=[i64::from(kind),2,0,train as i64,holdout as i64,0,0,0,0,0,0,0];
    let model=match kind {
        1=>polynomial::discover(values,train),
        2=>recurrence::discover(values,train),
        3=>conic::discover(values,train), _=>None,
    };
    if let Some((c,n,d))=model {
        let mut candidate=r;candidate[1]=1;candidate[2]=n as i64;candidate[5]=d;
        candidate[6..].copy_from_slice(&c);
        if replay(kind,train,values,&candidate){r=candidate}
    }
    Some(r)
}
fn aligned<T>(p:*const T)->bool{!p.is_null()&&(p as usize)%core::mem::align_of::<T>()==0}
/// Kernel-owned trusted buffers only. 0 valid (admitted or abstained), 1
/// invalid, never writes on invalid. Source and receipt may alias after read.
#[no_mangle]
pub unsafe extern "C" fn nx_math_discover(kind:u32,train:u32,v:*const i64,len:u32,out:*mut i64)->i32{
    if !aligned(v)||!aligned(out)||len==0||len as usize>MAX{return 1}
    let Some(r)=discover(kind,train as usize,unsafe{core::slice::from_raw_parts(v,len as usize)}) else{return 1};
    unsafe{(out as *mut Receipt).write(r)};0
}
/// Replay an admitted receipt against the supplied observations. This checks
/// arithmetic validity, rank certificates, canonical encoding and declared
/// holdout. The separately implemented rational host oracle independently
/// checks uniqueness/minimality; none proves the law outside supplied data.
#[no_mangle]
pub unsafe extern "C" fn nx_math_replay(kind:u32,train:u32,v:*const i64,len:u32,receipt:*const i64)->i32{
    if !aligned(v)||!aligned(receipt)||len==0||len as usize>MAX{return 0}
    i32::from(replay(kind,train as usize,unsafe{core::slice::from_raw_parts(v,len as usize)},unsafe{&*(receipt as *const Receipt)}))
}

#[cfg(test)]
mod tests{
    use super::*;
    #[test]fn replay_signed_and_refuse(){
        let y=[3,6,11,18,27,38,51];
        let good=discover(1,5,&y).unwrap();
        assert_eq!(good,[1,1,3,5,2,1,3,3,2,0,0,0]);
        for j in 0..12{let mut b=good;b[j]+=1;assert!(!replay(1,5,&y,&b),"{j}")}
        let mut bad=y;bad[6]+=1;assert_eq!(discover(1,5,&bad).unwrap()[1],2);
    }
    #[test]fn malformed_abi_does_not_write(){
        let mut r=[-999;12];let v=[1,2,3,4,5];
        let p=v.as_ptr();let o=r.as_mut_ptr();
        for (k,t,l) in [(0,3,5),(1,4,5),(1,2,65),(3,3,5),(2,2,5)]{
            assert_eq!(unsafe{nx_math_discover(k,t,p,l,o)},1);assert_eq!(r,[-999;12])
        }
        assert_eq!(unsafe{nx_math_discover(1,3,core::ptr::null(),5,o)},1);
        assert_eq!(unsafe{nx_math_discover(1,3,p,5,core::ptr::null_mut())},1);
    }
}
