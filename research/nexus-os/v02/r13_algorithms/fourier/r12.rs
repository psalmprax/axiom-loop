// Fixed-width quantum simulation. All wire indices little-endian.
const MAX: usize = 512;
const SCALE: f64 = 1_000_000_000.0;
const TAU: f64 = core::f64::consts::TAU;
const SQRT_HALF: f64 = core::f64::consts::FRAC_1_SQRT_2;
#[derive(Clone, Copy, Debug)]
struct Z { re: f64, im: f64 }
const ZERO: Z = Z{re:0.0,im:0.0};
const ONE: Z = Z{re:1.0,im:0.0};
impl Z {
    fn add(self,b:Self)->Self { Self{re:self.re+b.re,im:self.im+b.im} }
    fn sub(self,b:Self)->Self { Self{re:self.re-b.re,im:self.im-b.im} }
    fn scale(self,s:f64)->Self { Self{re:self.re*s,im:self.im*s} }
    fn mul(self,b:Self)->Self { Self{re:self.re*b.re-self.im*b.im,im:self.re*b.im+self.im*b.re} }
    fn p(self)->f64 { self.re*self.re+self.im*self.im }
}
// Reduced sine/cosine Taylor recurrence, |angle|<=pi. 18 terms:
// first omitted term bounded by pi^36/36! for cosine.
fn root(num:u32, den:u32, inverse:bool)->Z {
    let r=(num%den) as f64/den as f64;
    let a=TAU*(if r>0.5 {r-1.0} else {r})*(if inverse {-1.0} else {1.0});
    let a2=-a*a;
    let (mut c,mut s,mut ct,mut st)=(1.0,a,1.0,a);
    for k in 1..18 {
        let v=(2*k) as f64;
        ct*=a2/((v-1.0)*v); st*=a2/(v*(v+1.0));
        c+=ct;s+=st;
    }
    Z{re:c,im:s}
}
fn h(s:&mut [Z],wire:usize) {
    let bit=1<<wire;
    for i in 0..s.len() {
        if i&bit==0 {
            let a=s[i];let b=s[i|bit];
            s[i]=a.add(b).scale(SQRT_HALF);
            s[i|bit]=a.sub(b).scale(SQRT_HALF);
        }
    }
}
fn cp(s:&mut [Z],a:usize,b:usize,z:Z) {
    let mask=(1<<a)|(1<<b);
    for (i,v) in s.iter_mut().enumerate() { if i&mask==mask {*v=v.mul(z);} }
}
fn swap(s:&mut [Z],a:usize,b:usize) {
    let (x,y)=(1<<a,1<<b);
    for i in 0..s.len() { if i&x==0 && i&y!=0 {s.swap(i,i^x^y);} }
}
fn x(s:&mut [Z],a:usize) {
    let b=1<<a;
    for i in 0..s.len() { if i&b==0 {s.swap(i,i|b);} }
}
#[derive(Default)]
struct Count { h:i64, cp:i64, swap:i64, x:i64 }
fn transform(s:&mut [Z],n:usize,inverse:bool,c:&mut Count) {
    if inverse {
        for j in 0..n/2 {swap(s,j,n-1-j);c.swap+=1;}
        for target in 0..n {
            for ctrl in 0..target {
                cp(s,ctrl,target,root(1,1u32<<(target-ctrl+1),true));c.cp+=1;
            }
            h(s,target);c.h+=1;
        }
    } else {
        for target in (0..n).rev() {
            h(s,target);c.h+=1;
            for ctrl in 0..target {
                cp(s,ctrl,target,root(1,1u32<<(target-ctrl+1),false));c.cp+=1;
            }
        }
        for j in 0..n/2 {swap(s,j,n-1-j);c.swap+=1;}
    }
}
fn norm(s:&[Z])->Result<f64,u32> {
    let mut sum=0.0;
    for v in s { let p=v.p();if !p.is_finite(){return Err(3)} sum+=p; }
    if (sum-1.0).abs()>1e-10 {Err(3)} else {Ok(sum)}
}
fn scaled(x:f64)->i64 { let y=x*SCALE; (if y<0.0 {y-0.5} else {y+0.5}) as i64 }
fn qft_state(n:usize,basis:usize,inverse:bool)->([Z;MAX],Count) {
    let mut state=[ZERO;MAX]; state[basis]=ONE;
    let mut c=Count::default();
    transform(&mut state[..1<<n],n,inverse,&mut c);
    (state,c)
}
/// args [n,basis,inverse,probe]; 1<=n<=8, inverse exactly 0 or 1.
/// Returns [real*1e9, imaginary*1e9, probability*1e9, norm*1e9,
/// H, controlled phase, SWAP, qubits].
pub fn qft(args:&[u32])->Result<([i64;16],usize),u32> {
    if args.len()!=4{return Err(1)}
    let (n,basis,inverse,probe)=(args[0] as usize,args[1] as usize,args[2],args[3] as usize);
    if n==0||n>8||inverse>1||basis>=1<<n||probe>=1<<n{return Err(2)}
    let (state,c)=qft_state(n,basis,inverse==1);
    let v=state[probe];let total=norm(&state[..1<<n])?;
    let mut out=[0;16];
    out[..8].copy_from_slice(&[scaled(v.re),scaled(v.im),scaled(v.p()),scaled(total),c.h,c.cp,c.swap,n as i64]);
    Ok((out,8))
}
fn qpe_state(t:usize,num:u32,den:u32)->([Z;MAX],Count) {
    let mut state=[ZERO;MAX];state[0]=ONE;
    let s=&mut state[..1<<(t+1)];let mut c=Count::default();
    x(s,t);c.x+=1;
    for j in 0..t {
        h(s,j);c.h+=1;
        cp(s,j,t,root(num*(1u32<<j),den,false));c.cp+=1;
    }
    transform(s,t,true,&mut c);
    (state,c)
}
/// args [t,numerator,denominator]; t=1..8, phase numerator/denominator
/// in [0,1), denominator<=65536. Target eigenstate |1>.
/// Returns [peak bin, peak probability*1e9, norm*1e9, nominal nearest
/// phase bin, H, controlled phase, SWAP, X, total qubits].
pub fn qpe(args:&[u32])->Result<([i64;16],usize),u32> {
    if args.len()!=3{return Err(1)}
    let (t,num,den)=(args[0] as usize,args[1],args[2]);
    if t==0||t>8||den==0||den>65536||num>=den{return Err(2)}
    let (state,c)=qpe_state(t,num,den);let size=1<<t;
    let total=norm(&state[..size*2])?;
    let mut peak=0;let mut prob=0.0;
    for j in 0..size {
        let p=state[j].p()+state[j|size].p();
        // choose the lowest bin among numerically tied outcomes
        if p>prob+1e-13 {peak=j;prob=p;}
    }
    let nearest=((2*u64::from(num)*size as u64+u64::from(den))/(2*u64::from(den)))%(size as u64);
    let mut out=[0;16];
    out[..9].copy_from_slice(&[peak as i64,scaled(prob),scaled(total),nearest as i64,c.h,c.cp,c.swap,c.x,(t+1) as i64]);
    Ok((out,9))
}
