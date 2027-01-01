//! Bounded, deterministic VQE. No allocation, dependencies, eigensolver or
//! hidden oracle in the optimization path. Native gate amplitude evaluation.
const PI:f64=3.1415926535897932384626433832795;
const GRID:i32=256;
const SCALE:f64=1_000_000_000.0;
#[derive(Clone,Copy,Debug)] struct C {r:f64,i:f64}
impl C {
    const ZERO:Self=Self{r:0.,i:0.};
    fn add(self,z:Self)->Self{Self{r:self.r+z.r,i:self.i+z.i}}
    fn mul(self,z:Self)->Self{Self{r:self.r*z.r-self.i*z.i,i:self.r*z.i+self.i*z.r}}
    fn scale(self,v:f64)->Self{Self{r:self.r*v,i:self.i*v}}
    fn conj(self)->Self{Self{r:self.r,i:-self.i}}
    fn abs2(self)->f64{self.r*self.r+self.i*self.i}
}
fn abs(x:f64)->f64 {if x<0. {-x}else{x}}
// Taylor polynomials on [-pi/2,pi/2]; explicit range reduction.
fn sincos(mut x:f64)->(f64,f64){
    while x>PI {x-=2.*PI} while x< -PI{x+=2.*PI}
    let mut sign=1.;
    if x>PI/2.{x=PI-x;sign=-1.;}else if x< -PI/2.{x= -PI-x;sign=-1.;}
    let xx=x*x;let(mut s,mut st,mut c,mut ct)=(x,x,1.,1.);
    for n in 1..=12 {let k=(n*2) as f64;st *= -xx/(k*(k+1.));s+=st;ct *= -xx/((k-1.)*k);c+=ct;}
    (s,c*sign)
}
fn ry(v:&mut[C;4],width:usize,wire:usize,ctrl:Option<(usize,bool)>,theta:i32){
    let (s,c)=sincos(PI*(theta as f64)/(GRID as f64));let mask=1usize<<wire;
    for i in 0..(1usize<<width) {if i&mask!=0 {continue}
        if let Some((q,on))=ctrl{if (i&(1<<q)!=0)!=on{continue}}
        let j=i|mask;let (a,b)=(v[i],v[j]);
        v[i]=a.scale(c).add(b.scale(-s));v[j]=a.scale(s).add(b.scale(c));
    }
}
fn phase(v:&mut [C;4],basis:usize,angle:i32){
    let(s,c)=sincos(2.*PI*(angle as f64)/(GRID as f64));
    v[basis]=v[basis].mul(C{r:c,i:s});
}
fn ansatz(width:usize,p:&[i32;6])->[C;4] {
    let mut v=[C::ZERO;4];v[0]=C{r:1.,i:0.};
    ry(&mut v,width,0,None,p[0]);
    if width==1 {phase(&mut v,1,p[1]);}
    else {
        ry(&mut v,2,1,Some((0,false)),p[1]);ry(&mut v,2,1,Some((0,true)),p[2]);
        for i in 1..4{phase(&mut v,i,p[i+2]);}
    }
    v
}
#[derive(Clone,Copy)] struct Term{op:u32,coef:f64}
fn pauli_expect(width:usize,v:&[C;4],op:u32)->f64{
    let mut z=C::ZERO;
    for i in 0..(1usize<<width){
        let mut j=i;let mut f=C{r:1.,i:0.};
        for q in 0..width {
            let one=((i>>q)&1)!=0;
            match (op>>(2*q))&3 {
                1=>j^=1<<q,
                2=>{j^=1<<q;f=f.mul(C{r:0.,i:if one{-1.}else{1.}})},
                3=>{if one{f=f.scale(-1.)}},_=>{}
            }
        }
        z=z.add(v[j].conj().mul(f).mul(v[i]));
    }
    z.r
}
fn evaluate(width:usize,p:&[i32;6],terms:&[Term])->(f64,f64){
    let v=ansatz(width,p);let mut norm=0.;
    for a in v.iter().take(1<<width){norm+=a.abs2()}
    let mut e=0.;
    for t in terms {e+=t.coef*pauli_expect(width,&v,t.op)}
    (e/norm,abs(norm-1.))
}
fn fixed(x:f64)->i64 {let s=x*SCALE;if s<0.{(s-0.5) as i64}else{(s+0.5) as i64}}
/// args=[width,sweeps,term_count,(Pauli code, signed coefficient milli) ...]
/// Codes: little-endian 2 bits per qubit I0 X1 Y2 Z3. Coefficients i32
/// interpreted by two's-complement u32, nonzero [-10000,10000] millienergy.
/// sweeps=1..16, up to 16 unique terms. Error 1 malformed, 2 duplicate,
/// 3 invalid coefficient. Result: energy, numerical upper estimate,
/// initial |0> energy, evaluations, performed sweeps across four starts,
/// norm residual (all energies/residual fixed 1e9), width,
/// six grid parameters [7..13), coefficient L1 norm (fixed), version, grid.
pub fn vqe(args:&[u32])->Result<([i64;16],usize),u32>{
    if args.len()<3{return Err(1)}
    let (width,sweeps,n)=(args[0] as usize,args[1] as usize,args[2] as usize);
    if !(1..=2).contains(&width)||!(1..=16).contains(&sweeps)||n==0||n>16||args.len()!=3+2*n{return Err(1)}
    let mut seen=0u32;let mut terms=[Term{op:0,coef:0.};16];let mut l1=0.;
    for k in 0..n {
        let op=args[3+2*k];if op>=1u32<<(2*width){return Err(1)}
        if seen&(1<<op)!=0{return Err(2)}seen|=1<<op;
        let c=args[4+2*k] as i32;if c==0||!(-10000..=10000).contains(&c){return Err(3)}
        let coef=(c as f64)/1000.;l1+=abs(coef);terms[k]=Term{op,coef};
    }
    let params=if width==1 {2} else {6};let init=[0;6];
    let(initial,_)=evaluate(width,&init,&terms[..n]);let(mut best,mut bestp,mut evaluations)=(initial,init,1i64);
    let mut rng=0x9e3779b9u32;
    for start in 0..4{
        let mut p=init;
        if start>0 {for z in p.iter_mut().take(params){rng=rng.wrapping_mul(1664525).wrapping_add(1013904223);*z=((rng>>16)&255) as i32;}}
        let(mut current,_)=evaluate(width,&p,&terms[..n]);evaluations+=1;
        // Decreasing angle radius, two passes per resolution. Actual
        // coordinate evaluations include both directions; no energy oracle.
        for sweep in 0..sweeps {
            let step=core::cmp::max(1,64>>(sweep/2));
            for q in 0..params {
                let orig=p[q];let mut chosen=orig;
                for delta in [-step,step] {
                    p[q]=(orig+delta+GRID)%GRID;
                    let(e,_)=evaluate(width,&p,&terms[..n]);evaluations+=1;
                    if e<current-1.0e-14{current=e;chosen=p[q]}
                }
                p[q]=chosen;
            }
        }
        if current<best{best=current;bestp=p}
    }
    // Re-evaluate the exact selected parameterized circuit for the receipt.
    let(e,norm)=evaluate(width,&bestp,&terms[..n]);evaluations+=1;
    let mut out=[0i64;16];
    out[0]=fixed(e);
    // Numerical upward guard: rounding and floating gate/expectation error
    // margin 100 nanounits, not a formal interval-arithmetic certificate.
    out[1]=out[0]+100;
    out[2]=fixed(initial);out[3]=evaluations;out[4]=(4*sweeps) as i64;out[5]=fixed(norm);out[6]=width as i64;
    for i in 0..6{out[7+i]=bestp[i] as i64}
    out[13]=fixed(l1);out[14]=1;out[15]=GRID as i64;
    Ok((out,16))
}
#[cfg(test)]
mod tests{
    use super::*;
    #[test]fn one_qubit_fields(){
        let (r,n)=vqe(&[1,16,2,1,3000,3,4000]).unwrap();assert_eq!(n,16);
        assert!(r[0] >= -5_000_000_001&&r[0]< -4_997_000_000);
        assert!(r[0]<r[2]&&r[1]>=r[0]&&r[3]>200);
        let(r,_)=vqe(&[1,16,1,2,1000]).unwrap();assert!(r[0]< -999_000_000);
    }
    #[test]fn bell_hamiltonian(){
        let(r,_)=vqe(&[2,16,2,5,1000,15,1000]).unwrap();assert!(r[0] >= -2_000_000_001&&r[0]< -1_997_000_000);
    }
    #[test]fn rejects_bad_inputs(){
        for a in [&[][..],&[3,1,1,0,1][..],&[1,0,1,0,1],&[1,17,1,0,1],&[1,1,1,4,1],&[2,1,1,1,10001],&[1,1,1,0,0],&[2,1,2,3,1,3,2],&[2,1,1,0,1,99]]{assert!(vqe(a).is_err());}
    }
    #[test]fn actual_statevector_norm(){for w in 1..=2{for j in 0..256{let v=ansatz(w,&[j,j*7%256,j*17%256,j*11%256,j*5%256,j*9%256]);let mut n=0.;for x in &v[..1<<w]{n+=x.abs2()};assert!(abs(n-1.)<2e-14);}}}
}
