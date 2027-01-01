//! Bounded HHL, exact-representable eigenphases, actual 4-wire state evolution.
//! No allocator, dependencies or physical speed claim. See REPORT.md for ABI.
#[derive(Copy,Clone,Debug)]
struct C{r:f64,i:f64}
const Z:C=C{r:0.,i:0.}; const O:C=C{r:1.,i:0.}; const S:f64=0.7071067811865475244008443621048490;
impl C{
    const fn new(r:f64,i:f64)->Self{Self{r,i}}
    fn add(self,b:Self)->Self{Self::new(self.r+b.r,self.i+b.i)}
    fn sub(self,b:Self)->Self{Self::new(self.r-b.r,self.i-b.i)}
    fn mul(self,b:Self)->Self{Self::new(self.r*b.r-self.i*b.i,self.r*b.i+self.i*b.r)}
    fn scale(self,v:f64)->Self{Self::new(self.r*v,self.i*v)}
    fn conj(self)->Self{Self::new(self.r,-self.i)}
    fn prob(self)->f64{self.r*self.r+self.i*self.i}
    fn div(self,b:Self)->Self{self.mul(b.conj()).scale(1./b.prob())}
}
fn sq(x:f64)->f64{if x<=0.{return 0.}let mut y=if x>=1.{x}else{1.};for _ in 0..64{y=(y+x/y)*0.5;}y}
fn phase(k:i32)->C{match k.rem_euclid(4){0=>O,1=>C::new(0.,1.),2=>C::new(-1.,0.),_=>C::new(0.,-1.)}}
fn chart(b:u32)->[[C;2];2]{match b{0=>[[O,Z],[Z,O]],1=>[[C::new(S,0.),C::new(S,0.)],[C::new(S,0.),C::new(-S,0.)]],_=>[[C::new(S,0.),C::new(S,0.)],[C::new(0.,S),C::new(0.,-S)]]}}
fn input(b:u32)->[C;2]{match b{0=>[O,Z],1=>[Z,O],2=>[C::new(S,0.),C::new(S,0.)],3=>[C::new(S,0.),C::new(-S,0.)],4=>[C::new(S,0.),C::new(0.,S)],_=>[C::new(S,0.),C::new(0.,-S)]}}
fn spectral(v:[[C;2];2],d:[C;2])->[[C;2];2]{let mut m=[[Z;2];2];for a in 0..2{for b in 0..2{for k in 0..2{m[a][b]=m[a][b].add(v[a][k].mul(d[k]).mul(v[b][k].conj()));}}}m}
fn matvec(m:[[C;2];2],x:[C;2])->[C;2]{[m[0][0].mul(x[0]).add(m[0][1].mul(x[1])),m[1][0].mul(x[0]).add(m[1][1].mul(x[1]))]}
// state indexing: ancilla, 2-bit phase register, system qubit (16 amplitudes).
fn controlled(st:&mut[C;16],mask:usize,m:[[C;2];2]){for a in 0..2{for c in 0..4{if c&mask==0{continue}let i=8*a+2*c;let y=matvec(m,[st[i],st[i+1]]);st[i]=y[0];st[i+1]=y[1];}}}
// Two-clock-qubit QFT or inverse, directly applying all 16 matrix entries.
fn qft(st:&mut[C;16],inverse:bool){let mut tmp=[Z;16];let sign=if inverse{-1}else{1};for a in 0..2{for q in 0..2{for y in 0..4{for x in 0..4{let i=a*8+2*y+q;tmp[i]=tmp[i].add(st[a*8+2*x+q].mul(phase(sign*(x*y) as i32)).scale(0.5));}}}}*st=tmp;}
fn clock_h(st:&mut[C;16]){let mut tmp=[Z;16];for a in 0..2{for q in 0..2{for y in 0..4usize{for x in 0..4usize{let sign=if ((x&y).count_ones()&1)==0{0.5}else{-0.5};let i=a*8+2*y+q;tmp[i]=tmp[i].add(st[a*8+2*x+q].scale(sign));}}}}*st=tmp;}
fn controlled_reciprocal(st:&mut[C;16]){for y in 1..4{let s=1./y as f64;let c=sq(1.-s*s);for q in 0..2{let i=2*y+q;let a=st[i];let b=st[i+8];st[i]=a.scale(c).sub(b.scale(s));st[i+8]=a.scale(s).add(b.scale(c));}}}
fn fix(x:f64)->i64{let v=x*1_000_000_000.;if v>=0.{(v+0.5) as i64}else{(v-0.5) as i64}}
// Independent within-module comparison: direct 2x2 determinant solve, not the QPE basis projection.
fn classical(a:[[C;2];2],b:[C;2])->Result<([C;2],f64),u32>{let d=a[0][0].mul(a[1][1]).sub(a[0][1].mul(a[1][0]));if d.prob()<1e-20{return Err(3)}let mut x=[a[1][1].mul(b[0]).sub(a[0][1].mul(b[1])).div(d),a[0][0].mul(b[1]).sub(a[1][0].mul(b[0])).div(d)];let p=x[0].prob()+x[1].prob();if p<=0.||p>1.0000000001{return Err(4)}let s=1./sq(p);x[0]=x[0].scale(s);x[1]=x[1].scale(s);Ok((x,p))}
/// Args [basis, λ0, λ1, input]; output fixed ABI, 0..3 metadata and 4..15 signed 1e9.
pub fn hhl(args:&[u32])->Result<([i64;16],usize),u32>{
 if args.len()!=4{return Err(1)}let basis=args[0];let l0=args[1];let l1=args[2];let inp=args[3];
 if basis>2||!(1..=3).contains(&l0)||!(1..=3).contains(&l1)||inp>5{return Err(2)}
 let v=chart(basis);let b=input(inp);let mut st=[Z;16];st[0]=b[0];st[1]=b[1];
 // QPE: H⊗H, controlled powers e^(iπA/2), inverse QFT.
 clock_h(&mut st);for j in 0..2{let k=1i32<<j;let u=spectral(v,[phase(k*l0 as i32),phase(k*l1 as i32)]);controlled(&mut st,1<<j,u);}qft(&mut st,true);
 // Ancilla sin(θ)=C/λ, C=1, on each nonzero recorded eigenphase.
 controlled_reciprocal(&mut st);
 // Uncompute phase register: QFT, inverse controlled powers, H⊗H.
 qft(&mut st,false);for j in (0..2).rev(){let k=-(1i32<<j);let u=spectral(v,[phase(k*l0 as i32),phase(k*l1 as i32)]);controlled(&mut st,1<<j,u);}clock_h(&mut st);
 let mut norm=0.;let mut leak=0.;let mut success=0.;for a in 0..2{for c in 0..4{for q in 0..2{let p=st[a*8+2*c+q].prob();norm+=p;if c!=0{leak+=p;}if a==1{success+=p;}}}}
 if success<=1e-14||leak>1e-10||(norm-1.).abs()>1e-10{return Err(4)}
 let state=[st[8].scale(1./sq(success)),st[9].scale(1./sq(success))];
 let a=spectral(v,[C::new(l0 as f64,0.),C::new(l1 as f64,0.)]);let (reference,p)=classical(a,b)?;
 let mut err=0.;for q in 0..2{let e=sq(state[q].sub(reference[q]).prob());if e>err{err=e;}}
 if (success-p).abs()>1e-10||err>1e-10{return Err(4)}
 Ok(([basis as i64,l0 as i64,l1 as i64,inp as i64,fix(success),fix(state[0].r),fix(state[0].i),fix(state[1].r),fix(state[1].i),fix(reference[0].r),fix(reference[0].i),fix(reference[1].r),fix(reference[1].i),fix(leak),fix(err),fix((norm-1.).abs())],16))
}
#[cfg(test)]mod tests{use super::*;
 #[test]fn all(){let mut n=0;for basis in 0..3{for a in 1..=3{for b in 1..=3{for input in 0..6{let(x,z)=hhl(&[basis,a,b,input]).unwrap();assert_eq!(z,16);assert_eq!(&x[5..9],&x[9..13]);assert_eq!(&x[13..16],&[0,0,0]);n+=1}}}}assert_eq!(n,162)}
 #[test]fn wrong(){for args in [&[][..],&[3,1,2,0],&[0,0,2,0],&[0,1,4,0],&[1,1,2,6],&[0,1,2,0,0]]{assert!(hhl(args).is_err());}}
 #[test]fn diagonal(){let (x,_)=hhl(&[0,1,2,2]).unwrap();assert_eq!(x[4],625000000);assert_eq!(&x[5..9],&[894427191,0,447213595,0]);}
}
