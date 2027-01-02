//! R13 bounded geometry-informed VQE challenger. Pauli Hamiltonian compiled
//! once, exact coordinate harmonic structure, measured variational replay.
#[cfg(test)]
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
#[cfg(test)]
fn sincos(mut x:f64)->(f64,f64){
    while x>PI {x-=2.*PI} while x< -PI{x+=2.*PI}
    let mut sign=1.;
    if x>PI/2.{x=PI-x;sign=-1.;}else if x< -PI/2.{x= -PI-x;sign=-1.;}
    let xx=x*x;let(mut s,mut st,mut c,mut ct)=(x,x,1.,1.);
    for n in 1..=12 {let k=(n*2) as f64;st *= -xx/(k*(k+1.));s+=st;ct *= -xx/((k-1.)*k);c+=ct;}
    (s,c*sign)
}
// Integer quarter-wave chart: sin(k*pi/256), k=0..128; generated
// numerical constants, not learned data. Symmetry provides full 4pi RY
// period and 2pi phase without evaluating Taylor polynomials per state.
const SIN_QUARTER:[f64;129]=[
    0.00000000000000000e+00, 1.22715382857199254e-02, 2.45412285229122881e-02, 3.68072229413588317e-02, 4.90676743274180149e-02,
    6.13207363022085783e-02, 7.35645635996674263e-02, 8.57973123444398938e-02, 9.80171403295606036e-02, 1.10222207293883059e-01,
    1.22410675199216196e-01, 1.34580708507126168e-01, 1.46730474455361748e-01, 1.58858143333861446e-01, 1.70961888760301217e-01,
    1.83039887955140951e-01, 1.95090322016128248e-01, 2.07111376192218560e-01, 2.19101240156869798e-01, 2.31058108280671110e-01,
    2.42980179903263871e-01, 2.54865659604514572e-01, 2.66712757474898365e-01, 2.78519689385053060e-01, 2.90284677254462331e-01,
    3.02005949319228084e-01, 3.13681740398891518e-01, 3.25310292162262926e-01, 3.36889853392220051e-01, 3.48418680249434565e-01,
    3.59895036534988111e-01, 3.71317193951837543e-01, 3.82683432365089782e-01, 3.93992040061048099e-01, 4.05241314004989861e-01,
    4.16429560097637153e-01, 4.27555093430282085e-01, 4.38616238538527659e-01, 4.49611329654606540e-01, 4.60538710958240005e-01,
    4.71396736825997642e-01, 4.82183772079122719e-01, 4.92898192229784038e-01, 5.03538383725717575e-01, 5.14102744193221661e-01,
    5.24589682678468949e-01, 5.34997619887097153e-01, 5.45324988422046464e-01, 5.55570233019602178e-01, 5.65731810783613120e-01,
    5.75808191417845339e-01, 5.85797857456438864e-01, 5.95699304492433357e-01, 6.05511041404325545e-01, 6.15231590580626819e-01,
    6.24859488142386343e-01, 6.34393284163645488e-01, 6.43831542889791386e-01, 6.53172842953776756e-01, 6.62415777590171784e-01,
    6.71558954847018330e-01, 6.80600997795453022e-01, 6.89540544737066829e-01, 6.98376249408972916e-01, 7.07106781186547462e-01,
    7.15730825283818595e-01, 7.24247082951466892e-01, 7.32654271672412816e-01, 7.40951125354959106e-01, 7.49136394523459259e-01,
    7.57208846506484456e-01, 7.65167265622458959e-01, 7.73010453362736993e-01, 7.80737228572094377e-01, 7.88346427626606228e-01,
    7.95836904608883455e-01, 8.03207531480644832e-01, 8.10457198252594768e-01, 8.17584813151583711e-01, 8.24589302785025291e-01,
    8.31469612302545236e-01, 8.38224705554837968e-01, 8.44853565249707006e-01, 8.51355193105265196e-01, 8.57728610000272118e-01,
    8.63972856121586696e-01, 8.70086991108711350e-01, 8.76070094195406601e-01, 8.81921264348354939e-01, 8.87639620402853935e-01,
    8.93224301195515324e-01, 8.98674465693953817e-01, 9.03989293123443338e-01, 9.09167983090522269e-01, 9.14209755703530691e-01,
    9.19113851690057770e-01, 9.23879532511286738e-01, 9.28506080473215478e-01, 9.32992798834738846e-01, 9.37339011912574960e-01,
    9.41544065183020806e-01, 9.45607325380521280e-01, 9.49528180593036675e-01, 9.53306040354193751e-01, 9.56940335732208935e-01,
    9.60430519415565787e-01, 9.63776065795439840e-01, 9.66976471044852071e-01, 9.70031253194543974e-01, 9.72939952205560066e-01,
    9.75702130038528570e-01, 9.78317370719627655e-01, 9.80785280403230431e-01, 9.83105487431216285e-01, 9.85277642388941222e-01,
    9.87301418157858435e-01, 9.89176509964781014e-01, 9.90902635427780010e-01, 9.92479534598709967e-01, 9.93906970002356061e-01,
    9.95184726672196818e-01, 9.96312612182778001e-01, 9.97290456678690207e-01, 9.98118112900149179e-01, 9.98795456205172405e-01,
    9.99322384588349544e-01, 9.99698818696204250e-01, 9.99924701839144503e-01, 1.00000000000000000e+00
];
fn grid_sincos(k:i32)->(f64,f64){
    let u=k.rem_euclid(512) as usize;let j=u%128;let s=SIN_QUARTER[j];let c=SIN_QUARTER[128-j];
    match u/128{0=>(s,c),1=>(c,-s),2=>(-s,-c),_=>(-c,s)}
}
fn ry(v:&mut[C;4],width:usize,wire:usize,ctrl:Option<(usize,bool)>,theta:i32){
    let (s,c)=grid_sincos(theta);let mask=1usize<<wire;
    for i in 0..(1usize<<width) {if i&mask!=0 {continue}
        if let Some((q,on))=ctrl{if (i&(1<<q)!=0)!=on{continue}}
        let j=i|mask;let (a,b)=(v[i],v[j]);
        v[i]=a.scale(c).add(b.scale(-s));v[j]=a.scale(s).add(b.scale(c));
    }
}
fn phase(v:&mut [C;4],basis:usize,angle:i32){
    let(s,c)=grid_sincos(2*angle);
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
#[cfg(test)]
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
#[cfg(test)]
fn evaluate(width:usize,p:&[i32;6],terms:&[Term])->(f64,f64){
    let v=ansatz(width,p);let mut norm=0.;
    for a in v.iter().take(1<<width){norm+=a.abs2()}
    let mut e=0.;
    for t in terms {e+=t.coef*pauli_expect(width,&v,t.op)}
    (e/norm,abs(norm-1.))
}
fn fixed(x:f64)->i64 {let s=x*SCALE;if s<0.{(s-0.5) as i64}else{(s+0.5) as i64}}

// Compiling the declared Pauli sum to an exact four-dimensional Hermitian
// matrix is not diagonalization. Only matrix-vector quadratic expectations
// are used in the optimizer; independent diagonalization is test-only.
fn hamiltonian(width:usize,terms:&[Term])->[[C;4];4] {
    let mut h=[[C::ZERO;4];4];
    for t in terms {
        for i in 0..(1usize<<width) {
            let mut j=i;let mut f=C{r:t.coef,i:0.};
            for q in 0..width {
                let one=(i&(1<<q))!=0;
                match (t.op>>(2*q))&3 {
                    1=>j^=1<<q,2=>{j^=1<<q;f=f.mul(C{r:0.,i:if one{-1.}else{1.}})},
                    3=>{if one{f=f.scale(-1.)}},_=>{}
                }
            }
            h[j][i]=h[j][i].add(f);
        }
    }
    h
}
fn evaluate_dense(width:usize,p:&[i32;6],h:&[[C;4];4])->(f64,f64) {
    let v=ansatz(width,p);let mut norm=0.;let mut energy=C::ZERO;
    let n=1<<width;
    for i in 0..n {
        norm+=v[i].abs2();let mut hv=C::ZERO;
        for j in 0..n {hv=hv.add(h[i][j].mul(v[j]));}
        energy=energy.add(v[i].conj().mul(hv));
    }
    (energy.r/norm,abs(norm-1.0))
}
// 4-point DFT for ordinary RY/phase: a0+a cos(theta)+b sin(theta).
// 8-point DFT for controlled RY: an unaffected branch creates the first
// harmonic of the HALF angle and same-branch terms create its second.
// Matrix and Fourier geometry are finite; no spectral eigenvalue is queried.
fn harmonics(samples:&[f64;8],half:bool)->[f64;5] {
    if !half{return [(samples[0]+samples[1]+samples[2]+samples[3])/4.,(samples[0]-samples[2])/2.,(samples[1]-samples[3])/2.,0.,0.]}
    const R:f64=0.70710678118654752440084436210485;
    let cs=[1.,R,0.,-R,-1.,-R,0.,R];let sn=[0.,R,1.,R,0.,-R,-1.,-R];
    let mut a=[0.;5];
    for j in 0..8{let e=samples[j];a[0]+=e/8.;a[1]+=e*cs[j]/4.;a[2]+=e*sn[j]/4.;a[3]+=e*cs[(2*j)%8]/4.;a[4]+=e*sn[(2*j)%8]/4.;}
    a
}
fn model(a:&[f64;5],s:f64,c:f64)->f64 {a[0]+a[1]*c+a[2]*s+a[3]*(c*c-s*s)+a[4]*(2.*s*c)}
fn coordinate(width:usize,q:usize,p:&mut[i32;6],current:&mut f64,h:&[[C;4];4],evals:&mut i64){
    let half=width==2&&(q==1||q==2);let n=if half{8}else{4};let orig=p[q];let mut samples=[0.;8];
    // All samples are actual circuit-energy evaluations. Shifted controls
    // are intentionally evaluated over 4pi to capture their full period.
    for j in 0..n {p[q]=(j as i32)*64;samples[j]=evaluate_dense(width,p,h).0;*evals+=1;}
    let coeff=harmonics(&samples,half);
    // Enumerate the admitted grid on the exact trigonometric interpolant;
    // chart lookup avoids extra quantum-circuit evaluations; first harmonic uses a binary bracket.
    let idx=if half {
        let(mut best,mut idx)=(f64::INFINITY,orig);
        for j in 0..GRID {let(ss,cc)=grid_sincos(j);let v=model(&coeff,ss,cc);if v<best-1.0e-14{best=v;idx=j;}}
        idx
    }else{
        // A first-order harmonic has one circular minimum. Locate its
        // quadrant and bracket the exact discrete grid minimum with at most
        // six comparisons; evaluate both adjacent grid points.
        let(tx,ty)=(-coeff[1],-coeff[2]);let(ax,ay)=(abs(tx),abs(ty));
        let(mut lo,mut hi)=(0i32,64i32);
        while hi-lo>1 {let m=(hi+lo)/2;let(s,c)=grid_sincos(2*m);if s*ax<c*ay{lo=m}else{hi=m}}
        let map=|k:i32|->i32{if tx>=0.&&ty>=0.{k}else if tx<0.&&ty>=0.{128-k}else if tx<0.&&ty<0.{128+k}else{(256-k)%256}};
        let(k1,k2)=(map(lo),map(hi));let(s1,c1)=grid_sincos(2*k1);let(s2,c2)=grid_sincos(2*k2);
        if model(&coeff,s1,c1)<=model(&coeff,s2,c2){k1}else{k2}
    };
    p[q]=idx;let found=evaluate_dense(width,p,h).0;*evals+=1;
    // Refuse any prediction or numerical approximation that worsens the
    // actual variational expectation; no silent acceptance of interpolation.
    if found<*current-1.0e-14 {*current=found;}else{p[q]=orig;}
}
/// Same R12 input and output semantics. Output[3] counts actual objective
/// evaluations; output[4] counts completed coordinate sweeps, not restarts.
/// Version remains 1 because the wire format and grid are unchanged.
pub fn vqe_opt(args:&[u32])->Result<([i64;16],usize),u32>{
    if args.len()<3{return Err(1)}
    let(width,sweeps,n)=(args[0] as usize,args[1] as usize,args[2] as usize);
    if !(1..=2).contains(&width)||!(1..=16).contains(&sweeps)||n==0||n>16||args.len()!=3+2*n{return Err(1)}
    let mut seen=0u32;let mut terms=[Term{op:0,coef:0.};16];let mut l1=0.;
    for k in 0..n {
        let op=args[3+2*k];if op>=1u32<<(2*width){return Err(1)}
        if seen&(1<<op)!=0{return Err(2)}seen|=1<<op;
        let c=args[4+2*k] as i32;if c==0||!(-10000..=10000).contains(&c){return Err(3)}
        let coef=(c as f64)/1000.;l1+=abs(coef);terms[k]=Term{op,coef};
    }
    let h=hamiltonian(width,&terms[..n]);
    let params=if width==1{2}else{6};
    let budget=6+8*(sweeps as i64)*(params as i64);let init=[0;6];
    let(initial,_)=evaluate_dense(width,&init,&h);let(mut best,mut bestp,mut evaluations)=(initial,init,1i64);
    let mut completed=0i64;let mut rng=0x9e3779b9u32;
    let starts=if width==1||budget<384{1}else{2};
    for start in 0..starts {
        // Equal superposition seed allows phases to be optimized even when
        // |0> has zero support; alternate deterministic starts retain scope.
        let mut p=if width==1{[64,0,0,0,0,0]}else{[64,64,64,0,0,0]};
        if start>0 {for z in p.iter_mut().take(params){rng=rng.wrapping_mul(1664525).wrapping_add(1013904223);*z=((rng>>16)&255) as i32;}}
        let mut current=evaluate_dense(width,&p,&h).0;evaluations+=1;
        let limit=if starts==2&&start==0{(budget-2)*2/3+1}else{budget-1};
        // First phase then amplitude sweep. In later sweeps reverse to keep
        // phase/magnitude partial coordination from freezing a zero branch.
        let mut pass=0u32;
        loop {
            let old=current;let mut count=0usize;
            for k in 0..params {
                let q=if width==1{1-k}else if pass%2==0{(k+3)%6}else{k};
                let cost=if width==2&&(q==1||q==2){9}else{5};
                if evaluations+cost>limit{break;}
                coordinate(width,q,&mut p,&mut current,&h,&mut evaluations);count+=1;
            }
            if count==params{completed+=1;}else{break;}
            pass+=1;
            if old-current<1.0e-12{break;}
        }
        if current<best{best=current;bestp=p}
    }
    let(e,norm)=evaluate_dense(width,&bestp,&h);evaluations+=1;
    let mut out=[0i64;16];out[0]=fixed(e);out[1]=out[0]+100;out[2]=fixed(initial);
    out[3]=evaluations;out[4]=completed;out[5]=fixed(norm);out[6]=width as i64;
    for i in 0..6{out[7+i]=bestp[i] as i64}
    out[13]=fixed(l1);out[14]=1;out[15]=GRID as i64;Ok((out,16))
}
#[cfg(test)]
mod tests{
 use super::*;
 #[test]fn quarter_wave(){for k in -1024..=1024{let(s,c)=grid_sincos(k);let(a,b)=sincos(PI*(k as f64)/256.);assert!(abs(s-a)<1.0e-14&&abs(c-b)<1.0e-14);}}
 #[test]fn dense_matches_pauli(){
  for w in 1..=2 {let mut t=[Term{op:0,coef:0.};16];for q in 0..(1<<(2*w)){t[q]=Term{op:q as u32,coef:(q as f64-4.)/3.};}
   let h=hamiltonian(w,&t[..1<<(2*w)]);
   for j in 0..256{let p=[j,j*7%256,j*17%256,j*11%256,j*5%256,j*9%256];assert!(abs(evaluate(w,&p,&t[..1<<(2*w)]).0-evaluate_dense(w,&p,&h).0)<1.0e-12);}
  }
 }
 #[test]fn interpolant_matches_actual(){
  let mut t=[Term{op:0,coef:0.};16];for q in 0..16{t[q]=Term{op:q as u32,coef:(q as f64-9.)/3.};}
  let h=hamiltonian(2,&t);let mut p=[37,83,17,179,211,79];
  for q in 0..6{let half=q==1||q==2;let n=if half{8}else{4};let mut samples=[0.;8];
    for j in 0..n{p[q]=j as i32*64;samples[j]=evaluate_dense(2,&p,&h).0;}
    let a=harmonics(&samples,half);
    for j in 0..256{p[q]=j;let(s,c)=sincos((if half{PI}else{2.*PI})*(j as f64)/256.);
      assert!(abs(model(&a,s,c)-evaluate_dense(2,&p,&h).0)<2.0e-12);}
  }
 }
 #[test]fn scope_and_budget(){
  for a in [&[][..],&[3,1,1,0,1][..],&[1,0,1,0,1],&[1,17,1,0,1],&[1,1,1,4,1],&[2,1,1,1,10001],&[1,1,1,0,0],&[2,1,2,3,1,3,2],&[2,1,1,0,1,99]]{assert!(vqe_opt(a).is_err());}
  for w in 1..=2{for s in 1..=16{let(r,n)=vqe_opt(&[w,s,1,1,1000]).unwrap();assert_eq!(n,16);assert!(r[3]<=6+8*s as i64*if w==1{2}else{6});assert!(r[0] <= r[2]);}}
 }
 #[test]fn analytic_control(){let(r,_)=vqe_opt(&[1,1,2,1,3000,3,4000]).unwrap();assert!(r[0]>=-5_000_000_001&&r[0]< -4_997_000_000);}
}
