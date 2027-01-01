//! Bounded p=1 QAOA MaxCut, with explicit diagonal phase and one X mixer
//! per qubit. Grid search does not use the brute-force optimum as input.
const MAX: usize = 64;
const SCALE: f64 = 1_000_000_000.0;
const EPS: f64 = 1e-12;
pub const INVALID:u32 = 1;
pub const INVARIANT:u32 = 2;
// sin(k*pi/8), fixed constants; cos(k*pi/8)=sin((k+4)*pi/8).
const SIN:[f64;16]=[
    0.0,0.3826834323650898,0.7071067811865476,0.9238795325112867,
    1.0,0.9238795325112867,0.7071067811865476,0.3826834323650898,
    0.0,-0.3826834323650898,-0.7071067811865476,-0.9238795325112867,
    -1.0,-0.9238795325112867,-0.7071067811865476,-0.3826834323650898,
];
const INIT:[f64;7]=[1.0,0.7071067811865476,0.5,0.3535533905932738,0.25,0.1767766952966369,0.125];
#[derive(Clone,Copy)]
struct C {r:f64,i:f64}
const ZERO:C=C{r:0.0,i:0.0};
impl C{
    fn add(self,b:C)->C{C{r:self.r+b.r,i:self.i+b.i}}
    fn mul(self,b:C)->C{C{r:self.r*b.r-self.i*b.i,i:self.r*b.i+self.i*b.r}}
    fn norm(self)->f64{self.r*self.r+self.i*self.i}
}
fn phase(k:usize)->C{C{r:SIN[(k+4)&15],i:-SIN[k&15]}}
fn abs(x:f64)->f64{if x<0.0{-x}else{x}}
fn fixed(x:f64)->i64{(x*SCALE+0.5) as i64}
fn costs(n:usize,edge_mask:u32)->([u8;MAX],usize){
    let mut c=[0;MAX];let mut edge=0;let mut m=0;
    for a in 0..n{for b in a+1..n{
        if edge_mask&(1<<edge)!=0{
            m+=1;for (x,cx) in c.iter_mut().enumerate().take(1<<n){*cx+=(((x>>a)^(x>>b))&1) as u8;}
        }
        edge+=1;
    }}
    (c,m)
}
fn input(args:&[u32])->Result<(usize,u32),u32>{
    if args.len()!=2||!(2..=6).contains(&args[0]){return Err(INVALID);}
    let n=args[0] as usize;let edges=n*(n-1)/2;
    if args[1]==0||args[1]>=(1u32<<edges){return Err(INVALID);}
    Ok((n,args[1]))
}
fn distribution(n:usize,c:&[u8;MAX],gamma:usize,beta:usize)->([f64;MAX],f64,f64){
    let states=1<<n;let mut psi=[ZERO;MAX];
    // U_C(gamma)=diag(exp(-i gamma C(z))); |+>^n exact intended initial state.
    for x in 0..states{
        psi[x]=C{r:INIT[n],i:0.0}.mul(phase(gamma*c[x] as usize));
    }
    // exp(-i beta X) = cos(beta) I - i sin(beta) X; explicit pair updates.
    let diag=C{r:SIN[(beta+4)&15],i:0.0};let off=C{r:0.0,i:-SIN[beta&15]};
    for q in 0..n{let bit=1<<q;
        for x in 0..states{if x&bit==0{
            let y=x|bit;let a=psi[x];let b=psi[y];
            psi[x]=a.mul(diag).add(b.mul(off));psi[y]=a.mul(off).add(b.mul(diag));
        }}
    }
    let mut probabilities=[0.0;MAX];let mut norm=0.0;let mut expected=0.0;
    for x in 0..states{let p=psi[x].norm();probabilities[x]=p;norm+=p;expected+=p*f64::from(c[x]);}
    (probabilities,norm,expected)
}
/// Diagnostic grid point for independent basis-state probability checks. No
/// heap, no external numeric library. Returns probabilities in little-endian bit order.
pub fn qaoa_grid_point(args:&[u32],gamma:u32,beta:u32)->Result<([f64;MAX],usize),u32>{
    let(n,edge)=input(args)?;if gamma>=16||beta>=8{return Err(INVALID);}
    let(c,_)=costs(n,edge);let(p,mass,expected)=distribution(n,&c,gamma as usize,beta as usize);
    if abs(mass-1.0)>1e-10||expected< -EPS{return Err(INVARIANT);}
    Ok((p,1<<n))
}
/// args=[n_vertices, lexicographic-undirected-edge-mask].
/// Result fields documented in README; probability/expectation/ratio scaled 1e9,
/// counts and grid indices are unscaled. No physical device or general speed claim.
pub fn qaoa(args:&[u32])->Result<([i64;16],usize),u32>{
    let(n,edge)=input(args)?;let(c,m)=costs(n,edge);let states=1<<n;
    let(mut best,mut best_gamma,mut best_beta)=(-1.0,0,0);
    for gamma in 0..16{for beta in 0..8{
        let(_,norm,e)=distribution(n,&c,gamma,beta);
        if abs(norm-1.0)>1e-10||e< -EPS||e>m as f64+EPS{return Err(INVARIANT);}
        // Lexicographic first point within epsilon wins ties.
        if e>best+EPS{best=e;best_gamma=gamma;best_beta=beta;}
    }}
    let(p,norm,e)=distribution(n,&c,best_gamma,best_beta);
    let mut optimum=0;for &v in &c[..states]{if v>optimum{optimum=v;}}
    let mut success=0.0;let mut probable=0;
    for x in 0..states{
        if c[x]==optimum{success+=p[x];}
        if p[x]>p[probable]+EPS{probable=x;}
    }
    if best<(m as f64)*0.5-EPS||e>f64::from(optimum)+EPS||success>1.0+EPS{return Err(INVARIANT);}
    let mut out=[0i64;16];
    out[..12].copy_from_slice(&[
        n as i64,m as i64,best_gamma as i64,best_beta as i64,
        fixed(e),i64::from(optimum),fixed(success),fixed(e/f64::from(optimum)),
        fixed(m as f64*0.5),probable as i64,fixed(p[probable]),fixed(norm),
    ]);
    Ok((out,12))
}
