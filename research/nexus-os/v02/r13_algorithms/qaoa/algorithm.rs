//! R13 exact structural QAOA quotient. MaxCut cost and |+>^n preserve global
//! bit-complement symmetry; 128 grid points reduce to 34 conjugacy orbits.
//! Finite precision f64; same R12 numerical tolerance and result ABI.
const HALF:usize=32;
const MAX:usize=64;
const SCALE:f64=1_000_000_000.0;
const EPS:f64=1e-12;
pub const INVALID:u32=1;
pub const INVARIANT:u32=2;
const SIN:[f64;16]=[0.0,0.3826834323650898,0.7071067811865476,0.9238795325112867,1.0,0.9238795325112867,0.7071067811865476,0.3826834323650898,0.0,-0.3826834323650898,-0.7071067811865476,-0.9238795325112867,-1.0,-0.9238795325112867,-0.7071067811865476,-0.3826834323650898];
const INIT:[f64;7]=[1.0,0.7071067811865476,0.5,0.3535533905932738,0.25,0.1767766952966369,0.125];
#[derive(Clone,Copy)] struct C{r:f64,i:f64}
const ZERO:C=C{r:0.0,i:0.0};
impl C{
    fn norm(self)->f64{self.r*self.r+self.i*self.i}
}
fn abs(x:f64)->f64{if x<0.0{-x}else{x}}
fn fixed(x:f64)->i64{(x*SCALE+0.5) as i64}
fn input(args:&[u32])->Result<(usize,u32),u32>{
    if args.len()!=2||!(2..=6).contains(&args[0]){return Err(INVALID);}
    let n=args[0] as usize;
    if args[1]==0||args[1]>=(1u32<<(n*(n-1)/2)){return Err(INVALID);}
    Ok((n,args[1]))
}
fn costs(n:usize,m:u32)->([u8;HALF],usize){
    let mut c=[0;HALF];let mut edge=0;let mut edges=0;
    for a in 0..n{for b in a+1..n{if m&(1<<edge)!=0{
       edges+=1;for (x,cx) in c.iter_mut().enumerate().take(1<<(n-1)){*cx+=(((x>>a)^(x>>b))&1) as u8;}
    }edge+=1;}}
    (c,edges)
}
/// The complement orbit representative has high bit zero. Because MaxCut and
/// uniform initial state are invariant under global complement, the exact
/// full state always has psi(x)=psi(~x). Multiplication by X at last wire thus
/// maps representative x to ((1<<(n-1))-1)^x.
fn phased(n:usize,c:&[u8;HALF],g:usize)->[C;HALF]{
    let mut a=[ZERO;HALF];
    for x in 0..(1<<(n-1)){let k=g*c[x] as usize; a[x]=C{r:INIT[n]*SIN[(k+4)&15],i:INIT[n]*-SIN[k&15]};}
    a
}
fn mix_pair(psi:&mut[C;HALF],x:usize,y:usize,c:f64,s:f64){
    let a=psi[x];let b=psi[y];
    // cos(beta)*a + (-i*sin(beta))*b. Same algebra as original generic
    // complex multiplications, but zero terms removed.
    psi[x]=C{r:a.r*c+b.i*s,i:a.i*c-b.r*s};
    psi[y]=C{r:a.i*s+b.r*c,i:-a.r*s+b.i*c};
}
fn distribution(n:usize,cost:&[u8;HALF],phases:&[C;HALF],b:usize)->([f64;HALF],f64,f64){
    let states=1<<(n-1);let mut psi=*phases;
    let c=SIN[(b+4)&15];let s=SIN[b&15];
    for q in 0..n-1{let bit=1<<q;for x in 0..states{if x&bit==0{mix_pair(&mut psi,x,x|bit,c,s);}}}
    for x in 0..states/2{mix_pair(&mut psi,x,(states-1)^x,c,s);}
    let mut probabilities=[0.;HALF];let mut norm=0.;let mut expected=0.;
    for x in 0..states{let p=psi[x].norm();probabilities[x]=p;norm+=2.*p;expected+=2.*p*f64::from(cost[x]);}
    (probabilities,norm,expected)
}
fn representative(g:usize,b:usize)->(usize,usize){
    let b=b%4;let g2=(16-g)%16;let b2=(4-b)%4;
    if (g,b)<=(g2,b2){(g,b)}else{(g2,b2)}
}
/// Full probability output for direct parity-independent dense oracle tests.
/// Maps to an exact orbit; amplitudes may differ by global phase/conjugation,
/// but probabilities agree.
pub fn qaoa_opt_grid_point(args:&[u32],g:u32,b:u32)->Result<([f64;MAX],usize),u32>{
    let(n,m)=input(args)?;if g>=16||b>=8{return Err(INVALID);}
    let(c,_)=costs(n,m);let(gg,bb)=representative(g as usize,b as usize);
    let(p,norm,e)=distribution(n,&c,&phased(n,&c,gg),bb);
    if abs(norm-1.)>1e-10||e< -EPS{return Err(INVARIANT);}
    let states=1<<n;let mut out=[0.;MAX];for x in 0..states/2{out[x]=p[x];out[(states-1)^x]=p[x];}
    Ok((out,states))
}
/// Exact structural grid quotient, same R12 output schema and tie tolerance.
pub fn qaoa_opt(args:&[u32])->Result<([i64;16],usize),u32>{
    let(n,m)=input(args)?;let(c,edges)=costs(n,m);let states=1<<(n-1);
    let(mut best,mut gamma,mut beta,mut norm)=(-1.,0,0,0.);let mut best_p=[0.;HALF];let mut visited=0;
    for g in 0..=8{
        // Every beta with this gamma shares identical cost phases.
        let first=phased(n,&c,g);
        for b in 0..4{
            if representative(g,b)!=(g,b){continue;}
            visited+=1;
            let(p,mass,e)=distribution(n,&c,&first,b);
            if abs(mass-1.)>1e-10||e< -EPS||e>edges as f64+EPS{return Err(INVARIANT);}
            if e>best+EPS{best=e;gamma=g;beta=b;norm=mass;best_p=p;}
        }
    }
    if visited!=34{return Err(INVARIANT);}
    let optimum=c[..states].iter().copied().max().ok_or(INVARIANT)?;
    let mut success=0.;let mut probable=0;
    for x in 0..states{
        if c[x]==optimum{success+=2.*best_p[x];}
        if best_p[x]>best_p[probable]+EPS{probable=x;}
    }
    if best<edges as f64*0.5-EPS||best>f64::from(optimum)+EPS||success>1.+EPS{return Err(INVARIANT);}
    let mut out=[0i64;16];out[..12].copy_from_slice(&[
        n as i64,edges as i64,gamma as i64,beta as i64,fixed(best),i64::from(optimum),
        fixed(success),fixed(best/f64::from(optimum)),fixed(edges as f64*0.5),probable as i64,fixed(best_p[probable]),fixed(norm)
    ]);Ok((out,12))
}
