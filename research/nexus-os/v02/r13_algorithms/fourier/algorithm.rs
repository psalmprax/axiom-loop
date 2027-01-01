// R13 scoped tensor contraction / inverse FFT, no heap or std.
// Logical gate counts describe the unmodified R12 circuit, not executed CPU ops.
const SCALE:f64=1_000_000_000.0;
const TAU:f64=core::f64::consts::TAU;
const SQRT_HALF:f64=core::f64::consts::FRAC_1_SQRT_2;
#[derive(Clone,Copy,Debug)] struct Z{re:f64,im:f64}
const ZERO:Z=Z{re:0.0,im:0.0};
const ONE:Z=Z{re:1.0,im:0.0};
impl Z{
    fn add(self,b:Self)->Self{Self{re:self.re+b.re,im:self.im+b.im}}
    fn sub(self,b:Self)->Self{Self{re:self.re-b.re,im:self.im-b.im}}
    fn scale(self,v:f64)->Self{Self{re:self.re*v,im:self.im*v}}
    fn mul(self,b:Self)->Self{Self{re:self.re*b.re-self.im*b.im,im:self.re*b.im+self.im*b.re}}
    fn p(self)->f64{self.re*self.re+self.im*self.im}
}
fn root(num:u32,den:u32,inverse:bool)->Z{
    let r=(num%den) as f64/den as f64;
    let a=TAU*(if r>0.5{r-1.0}else{r})*(if inverse{-1.0}else{1.0});
    let a2=-a*a;
    let(mut c,mut s,mut ct,mut st)=(1.0,a,1.0,a);
    for k in 1..18{let v=(2*k) as f64;ct*=a2/((v-1.0)*v);st*=a2/(v*(v+1.0));c+=ct;s+=st;}
    Z{re:c,im:s}
}
fn scale(v:f64)->i64{let y=v*SCALE;(if y<0.0{y-0.5}else{y+0.5})as i64}
fn amp(n:u32)->f64{let mut a=1.;for _ in 0..n{a*=SQRT_HALF;}a}
fn norm(s:&[Z])->Result<f64,u32>{
    let mut total=0.;
    for a in s{let p=a.p();if !p.is_finite(){return Err(3)}total+=p;}
    if(total-1.0).abs()>1e-10{Err(3)}else{Ok(total)}
}
fn qft_amplitude(n:u32,basis:u32,inv:bool,probe:u32)->Z {
    // Basis-state QFT factors into n two-component phase vectors.
    // Product of phase characters equals root(basis*probe,N).
    root(basis*probe,1<<n,inv).scale(amp(n))
}
pub fn qft_opt(args:&[u32])->Result<([i64;16],usize),u32>{
    if args.len()!=4{return Err(1)}
    let(n,b,inv,j)=(args[0],args[1],args[2],args[3]);
    if n==0||n>8||inv>1||b>=1<<n||j>=1<<n{return Err(2)}
    let v=qft_amplitude(n,b,inv==1,j);
    let factor=amp(n);let total=(1u32<<n)as f64*factor*factor;
    if !v.p().is_finite()||(total-1.).abs()>1e-10{return Err(3)}
    let mut out=[0;16];
    out[..8].copy_from_slice(&[scale(v.re),scale(v.im),scale(v.p()),scale(total),n as i64,(n*(n-1)/2)as i64,(n/2)as i64,n as i64]);
    Ok((out,8))
}
fn inverse_fft(s:&mut[Z]){
    let n=s.len();let bits=n.trailing_zeros();
    for i in 0..n{let j=i.reverse_bits()>>(usize::BITS-bits);if i<j{s.swap(i,j);}}
    let mut width=2;
    while width<=n{
        let w=root(1,width as u32,true);
        let half=width/2;
        let mut z=ONE;
        for k in 0..half{
            for start in(0..n).step_by(width){
                let u=s[start+k];let v=s[start+k+half].mul(z);
                s[start+k]=u.add(v);s[start+k+half]=u.sub(v);
            }
            z=z.mul(w);
        }
        width*=2;
    }
    let factor=amp(bits);for a in s{*a=a.scale(factor);}
}
fn qpe_distribution(t:u32,num:u32,den:u32)->[Z;256]{
    let size=1usize<<t;
    let mut s=[ZERO;256];
    // Exact dyadic theorem: integer bin means discrete characters orthogonal.
    let m=num*(size as u32);
    if m%den==0{s[(m/den)as usize]=ONE;return s;}
    // Since target |1> is a U eigenstate, it never entangles. Prepare
    // counting-register tensor product, expand via one multiplication per
    // nonzero index, contract inverse QFT by decimation-in-time butterflies.
    s[0]=ONE.scale(amp(t));
    for j in 0..t{
        let z=root(num*(1<<j),den,false);
        for k in 0..1<<j{s[k|(1<<j)]=s[k].mul(z);}
    }
    inverse_fft(&mut s[..size]);s
}
pub fn qpe_opt(args:&[u32])->Result<([i64;16],usize),u32>{
    if args.len()!=3{return Err(1)}
    let(t,num,den)=(args[0],args[1],args[2]);
    if t==0||t>8||den==0||den>65536||num>=den{return Err(2)}
    let n=1usize<<t;
    let m=num*(n as u32);
    let(peak,prob,total)=if m%den==0 {
        // Certified orthogonality shortcut; no redundant amplitude array.
        ((m/den) as usize,1.,1.)
    } else {
        let s=qpe_distribution(t,num,den);
        let total=norm(&s[..n])?;
        let(mut peak,mut prob)=(0,0.);
        for(j,a)in s[..n].iter().enumerate(){let p=a.p();if p>prob+1e-13{peak=j;prob=p;}}
        (peak,prob,total)
    };
    let nearest=((2*u64::from(num)*n as u64+u64::from(den))/(2*u64::from(den)))%(n as u64);
    let mut out=[0;16];
    out[..9].copy_from_slice(&[peak as i64,scale(prob),scale(total),nearest as i64,(2*t)as i64,(t+t*(t-1)/2)as i64,(t/2)as i64,1,(t+1)as i64]);
    Ok((out,9))
}
