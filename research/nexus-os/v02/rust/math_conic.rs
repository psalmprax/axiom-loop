//! Exact bounded implicit geometry discovery from integer point observations.
//! Fit only the training prefix; use at least two fresh, distinct holdout points.
//! Rows are reduced by fraction-free elimination over checked i128 arithmetic.
//! This is an equation fitting certificate for supplied data, not a theorem
//! about the origin of the points or general geometry discovery.
const MAX_VALUE:i64=1_000_000;
const MAX_POINTS:usize=32;
const MAX_COLUMNS:usize=6;

fn gcd(mut a:i128,mut b:i128)->Option<i128>{
    a=a.checked_abs()?;
    b=b.checked_abs()?;
    while b!=0{
        let r=a%b;
        a=b;b=r;
    }
    Some(a)
}
/// Primitive coefficients; first nonzero always positive. Avoid abs(MIN).
fn normalize(a:&mut [i128])->Option<()>{
    let mut d=0;
    for &v in a.iter(){d=gcd(d,v)?;}
    if d==0{return Some(());}
    let negative=a.iter().find(|&&v|v!=0).copied()?<0;
    for v in a.iter_mut(){
        *v=v.checked_div(d)?;
        if negative{*v=v.checked_neg()?;}
    }
    Some(())
}
fn features(x:i64,y:i64)->Option<[i128;6]>{
    let a=i128::from(x);let b=i128::from(y);
    Some([1,a,b,a.checked_mul(a)?,a.checked_mul(b)?,b.checked_mul(b)?])
}
fn dot(a:&[i128],b:&[i128])->Option<i128>{
    let mut acc=0i128;
    for (&x,&y) in a.iter().zip(b.iter()){
        acc=acc.checked_add(x.checked_mul(y)?)?;
    }
    Some(acc)
}
/// If rank=n-1, solve a one-dimensional rational nullspace and return its
/// primitive integral generator. All arithmetic is checked; overflow refuses.
fn fit(points:&[i64],train:usize,n:usize)->Option<[i128;6]>{
    let mut mat=[[0i128;MAX_COLUMNS];MAX_POINTS];
    for i in 0..train{
        mat[i]=features(points[2*i],points[2*i+1])?;
        normalize(&mut mat[i][..n])?;
    }
    let mut cols=[0usize;MAX_COLUMNS];
    let mut rank=0usize;
    for col in 0..n{
        // Prefer a small nonzero pivot to restrain intermediate growth.
        let mut pick=None;
        let mut min_abs=i128::MAX;
        for r in rank..train{
            let v=mat[r][col];
            if v!=0{
                let magnitude=v.checked_abs()?;
                if pick.is_none()||magnitude<min_abs{
                    pick=Some(r);min_abs=magnitude;
                }
            }
        }
        let Some(p)=pick else{continue};
        mat.swap(rank,p);
        let pivot=mat[rank];
        for r in rank+1..train{
            let a=mat[r][col];
            if a==0{continue;}
            let d=gcd(a,pivot[col])?;
            let s=pivot[col].checked_div(d)?;
            let t=a.checked_div(d)?;
            // col is exactly zero after this row operation. Earlier entries
            // are zero by construction; avoid unnecessary products.
            mat[r][col]=0;
            for k in col+1..n{
                mat[r][k]=mat[r][k].checked_mul(s)?.checked_sub(pivot[k].checked_mul(t)?)?;
            }
            normalize(&mut mat[r][..n])?;
        }
        cols[rank]=col;rank+=1;
        if rank==n{return None;}
    }
    if rank+1!=n||train<=rank{return None;}
    let free=(0..n).find(|j|!cols[..rank].contains(j))?;
    let mut out=[0i128;MAX_COLUMNS];
    out[free]=1;
    // Back substitution by common denominators, with primitive normalization
    // after each step; preserves all already solved equations.
    for r in (0..rank).rev(){
        let c=cols[r];
        let a=mat[r][c];
        let sum=dot(&mat[r][c+1..n],&out[c+1..n])?;
        let d=gcd(a,sum)?;
        let scale=a.checked_div(d)?;
        for k in c+1..n{out[k]=out[k].checked_mul(scale)?;}
        out[c]=sum.checked_div(d)?.checked_neg()?;
        // Important: if free column lies before c, scale it too. A skipped
        // pivot means later rows have zero in that earlier free column.
        if free<c{out[free]=out[free].checked_mul(scale)?;}
        normalize(&mut out[..n])?;
    }
    normalize(&mut out[..n])?;
    Some(out)
}

/// Returns (primitive coefficients, number of active columns, denominator 1).
/// Feature order [1,x,y,x^2,xy,y^2]; line has three active columns.
/// No duplicate points or shared train/holdout points are admitted. Conic
/// nullspace must be exactly one dimensional, with redundant training data.
/// Both training and holdout are independently checked in the original chart.
pub fn discover(values:&[i64],train:usize)->Option<([i64;6],usize,i64)>{
    if values.len()%2!=0||values.len()>2*MAX_POINTS||train<3{return None;}
    let count=values.len()/2;
    if train>count||count-train<2{return None;}
    if values.iter().any(|&v|!(-MAX_VALUE..=MAX_VALUE).contains(&v)){return None;}
    for i in 0..count{
        for j in 0..i{
            if values[2*i]==values[2*j]&&values[2*i+1]==values[2*j+1]{return None;}
        }
    }
    for n in [3usize,6]{
        if train<n{continue;}
        let Some(c)=fit(values,train,n)else{continue};
        let mut out=[0i64;6];
        let mut ok=true;
        for k in 0..n{
            match i64::try_from(c[k]){
                Ok(v)=>out[k]=v,
                Err(_)=>{ok=false;break;}
            }
        }
        if !ok{continue;}
        // Direct integer substitution checks all original observations, not
        // merely the row-reduced matrix; no search using held-out responses.
        for i in 0..count{
            let row=features(values[2*i],values[2*i+1])?;
            if dot(&row[..n],&c[..n])?!=0{ok=false;break;}
        }
        if ok{return Some((out,n,1));}
    }
    None
}

#[cfg(test)]
mod tests{
    use super::*;
    #[test]fn affine_and_vertical(){
        let mut data=[0i64;18];
        for i in 0..9{let x=i as i64-4;data[2*i]=x;data[2*i+1]=3*x-7;}
        assert_eq!(discover(&data,7),Some(([7,-3,1,0,0,0],3,1)));
        for i in 0..9{data[2*i]=5;data[2*i+1]=i as i64-4;}
        assert_eq!(discover(&data,7),Some(([5,-1,0,0,0,0],3,1)));
        for i in 0..9{data[2*i]=i as i64-4;data[2*i+1]=0;}
        assert_eq!(discover(&data,7),Some(([0,0,1,0,0,0],3,1)));
    }
    #[test]fn parabola_rotation_translation(){
        let mut data=[0i64;20];
        for i in 0..10{let t=i as i64-5;data[2*i]=t;data[2*i+1]=t*t+2*t+3;}
        assert_eq!(discover(&data,8),Some(([3,2,-1,1,0,0],6,1)));
        // Invertible integer chart x=u+v+4,y=u-v-2, v=u^2.
        // 2(x-y-6)=(x+y-2)^2.
        for i in 0..10{
            let u=i as i64-5;let v=u*u;
            data[2*i]=u+v+4;data[2*i+1]=u-v-2;
        }
        assert_eq!(discover(&data,8),Some(([16,-6,-2,1,2,1],6,1)));
    }
    #[test]fn circle_signed_cross(){
        let data=[5,0,3,4,0,5,-3,4,-5,0,-3,-4,0,-5,3,-4,4,3,-4,3];
        assert_eq!(discover(&data,8),Some(([25,0,0,-1,0,-1],6,1)));
    }
    #[test]fn ambiguity_overflow_and_holdout(){
        let mut data=[0i64;20];
        for i in 0..10{let t=i as i64-5;data[2*i]=t;data[2*i+1]=t*t;}
        assert_eq!(discover(&data,5),None);
        data[19]+=1;
        assert_eq!(discover(&data,8),None);
        data[19]-=1;
        data[18]=data[0];data[19]=data[1];
        assert_eq!(discover(&data,8),None);
        assert_eq!(discover(&[i64::MIN,0,0,1,1,0,2,0,3,0],3),None);
        assert_eq!(discover(&[0,0,0,1,0,2,0,3,0],3),None);
        assert_eq!(discover(&[],usize::MAX),None);
    }
}
