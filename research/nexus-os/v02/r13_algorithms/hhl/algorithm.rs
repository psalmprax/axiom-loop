//! R13 bounded HHL coherent known-eigenphase XOR challenger, four-wire state evolution.
//! QPE agreement is restricted to clock-zero input and reachable correlated subspace.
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
fn chart(b:u32)->[[C;2];2]{match b{0=>[[O,Z],[Z,O]],1=>[[C::new(S,0.),C::new(S,0.)],[C::new(S,0.),C::new(-S,0.)]],_=>[[C::new(S,0.),C::new(S,0.)],[C::new(0.,S),C::new(0.,-S)]]}}
fn input(b:u32)->[C;2]{match b{0=>[O,Z],1=>[Z,O],2=>[C::new(S,0.),C::new(S,0.)],3=>[C::new(S,0.),C::new(-S,0.)],4=>[C::new(S,0.),C::new(0.,S)],_=>[C::new(S,0.),C::new(0.,-S)]}}
fn spectral(v:[[C;2];2],d:[C;2])->[[C;2];2]{let mut m=[[Z;2];2];for a in 0..2{for b in 0..2{for k in 0..2{m[a][b]=m[a][b].add(v[a][k].mul(d[k]).mul(v[b][k].conj()));}}}m}
// Four-wire register layout unchanged: ancillary success, two clock bits, system.
// Apply actual single-qubit basis operations V† and V, not a classical inverse.
fn sys_h(st:&mut[C;16]){for k in (0..16).step_by(2){let a=st[k];let b=st[k+1];st[k]=a.add(b).scale(S);st[k+1]=a.sub(b).scale(S);}}
fn sys_s(st:&mut[C;16],inverse:bool){let phase=C::new(0.,if inverse{-1.}else{1.});for k in (1..16).step_by(2){st[k]=st[k].mul(phase);}}
fn basis_in(st:&mut[C;16],basis:u32){if basis==2{sys_s(st,true)}if basis!=0{sys_h(st)}}
fn basis_out(st:&mut[C;16],basis:u32){if basis!=0{sys_h(st)}if basis==2{sys_s(st,false)}}
// A known eigenphase label is coherently XOR-encoded, not measured. Each
// clock mask bit is either a constant X or system-controlled CNOT (or both).
fn toggle_clock(st:&mut[C;16],bit:usize,controlled:bool){let mask=1usize<<(bit+1);for i in 0..16{if i&mask==0&&(!controlled||i&1!=0){st.swap(i,i|mask)}}}
fn encode(st:&mut[C;16],l0:u32,l1:u32,inverse:bool){let diff=l0^l1;if inverse{for j in (0..2).rev(){if diff&(1<<j)!=0{toggle_clock(st,j,true)}if l0&(1<<j)!=0{toggle_clock(st,j,false)}}}else{for j in 0..2{if l0&(1<<j)!=0{toggle_clock(st,j,false)}if diff&(1<<j)!=0{toggle_clock(st,j,true)}}}}
// Rotations on unused labels may be omitted only because clock-zero, exact
// coherent eigenphase encoding and its inverse delimit the reachable subspace.
fn reciprocal(st:&mut[C;16],l0:u32,l1:u32){for y in 1..4{if y as u32!=l0&&y as u32!=l1{continue}let s=1./y as f64;let c=sq(1.-s*s);for q in 0..2{let i=2*y+q;let a=st[i];let b=st[i+8];st[i]=a.scale(c).sub(b.scale(s));st[i+8]=a.scale(s).add(b.scale(c));}}}
fn evolve(st:&mut[C;16],basis:u32,l0:u32,l1:u32){basis_in(st,basis);encode(st,l0,l1,false);reciprocal(st,l0,l1);encode(st,l0,l1,true);basis_out(st,basis);}
fn fix(x:f64)->i64{let v=x*1_000_000_000.;if v>=0.{(v+0.5) as i64}else{(v-0.5) as i64}}
// Independent within-module comparison: direct 2x2 determinant solve, not the QPE basis projection.
fn classical(a:[[C;2];2],b:[C;2])->Result<([C;2],f64),u32>{let d=a[0][0].mul(a[1][1]).sub(a[0][1].mul(a[1][0]));if d.prob()<1e-20{return Err(3)}let mut x=[a[1][1].mul(b[0]).sub(a[0][1].mul(b[1])).div(d),a[0][0].mul(b[1]).sub(a[1][0].mul(b[0])).div(d)];let p=x[0].prob()+x[1].prob();if p<=0.||p>1.0000000001{return Err(4)}let s=1./sq(p);x[0]=x[0].scale(s);x[1]=x[1].scale(s);Ok((x,p))}
/// Args [basis, λ0, λ1, input]; output fixed ABI, 0..3 metadata and 4..15 signed 1e9.
pub fn hhl_opt(args:&[u32])->Result<([i64;16],usize),u32>{
 if args.len()!=4{return Err(1)}let basis=args[0];let l0=args[1];let l1=args[2];let inp=args[3];
 if basis>2||!(1..=3).contains(&l0)||!(1..=3).contains(&l1)||inp>5{return Err(2)}
 let v=chart(basis);let b=input(inp);let mut st=[Z;16];st[0]=b[0];st[1]=b[1];
 // The standard QPE basis restoration V and its adjacent inverse V†
 // commute through the clock/ancilla-only rotation and cancel exactly.
 evolve(&mut st,basis,l0,l1);
 let mut norm=0.;let mut leak=0.;let mut success=0.;for a in 0..2{for c in 0..4{for q in 0..2{let p=st[a*8+2*c+q].prob();norm+=p;if c!=0{leak+=p;}if a==1{success+=p;}}}}
 if success<=1e-14||leak>1e-10||(norm-1.).abs()>1e-10{return Err(4)}
 let state=[st[8].scale(1./sq(success)),st[9].scale(1./sq(success))];
 let a=spectral(v,[C::new(l0 as f64,0.),C::new(l1 as f64,0.)]);let (reference,p)=classical(a,b)?;
 let mut err=0.;for q in 0..2{let e=sq(state[q].sub(reference[q]).prob());if e>err{err=e;}}
 if (success-p).abs()>1e-10||err>1e-10{return Err(4)}
 Ok(([basis as i64,l0 as i64,l1 as i64,inp as i64,fix(success),fix(state[0].r),fix(state[0].i),fix(state[1].r),fix(state[1].i),fix(reference[0].r),fix(reference[0].i),fix(reference[1].r),fix(reference[1].i),fix(leak),fix(err),fix((norm-1.).abs())],16))
}
#[cfg(test)]mod tests{use super::*;
 // Independent spectral projection of the native coherent label encoder on
 // every column of the arbitrary system+ancilla/clock-zero input subspace.
 // Linearity establishes equality on every complex superposition therein.
 #[test]fn coherent_columns(){let mut n=0;for basis in 0..3{let v=chart(basis);for l0 in 1..=3{for l1 in 1..=3{let labs=[l0,l1];for anc in 0..2{for input in 0..2{let mut x=[Z;16];x[anc*8+input]=O;let mut expect=[Z;16];for eig in 0..2{let i=anc*8+2*labs[eig] as usize;for q in 0..2{expect[i+q]=expect[i+q].add(v[q][eig].mul(v[input][eig].conj()));}}basis_in(&mut x,basis);encode(&mut x,l0,l1,false);basis_out(&mut x,basis);for k in 0..16{assert!(x[k].sub(expect[k]).prob()<1e-25);}n+=1}}}}}assert_eq!(n,108);}
 // The XOR encoder is its inverse on all 16 basis states, not solely the
 // reachable QPE subspace; no discarded workspace or lost information.
 #[test]fn exact_permutation_inverse(){for l0 in 1..=3{for l1 in 1..=3{for i in 0..16{let mut x=[Z;16];x[i]=O;encode(&mut x,l0,l1,false);encode(&mut x,l0,l1,true);for k in 0..16{assert_eq!(x[k].prob(),if i==k{1.}else{0.});}}}}}
 // Independent full state oracle for arbitrary joint system/ancilla input on
 // clock zero. Apply controlled reciprocal in eigenprojector representation;
 // compare all 16 outputs without postselecting or ignoring phase.
 #[test]fn full_reachable_columns(){for basis in 0..3{let v=chart(basis);for l0 in 1..=3{for l1 in 1..=3{let labs=[l0,l1];for anc in 0..2{for input in 0..2{let mut x=[Z;16];x[anc*8+input]=O;let mut expect=[Z;16];for k in 0..2{let s=1./labs[k] as f64;let c=sq(1.-s*s);for out_anc in 0..2{let amp=if out_anc==anc{c}else if anc==0{s}else{-s};for q in 0..2{let i=8*out_anc+q;expect[i]=expect[i].add(v[q][k].mul(v[input][k].conj()).scale(amp));}}}evolve(&mut x,basis,l0,l1);for k in 0..16{assert!(x[k].sub(expect[k]).prob()<1e-25);}}}}}}}

 #[test]fn all(){let mut n=0;for basis in 0..3{for a in 1..=3{for b in 1..=3{for input in 0..6{let(x,z)=hhl_opt(&[basis,a,b,input]).unwrap();assert_eq!(z,16);assert_eq!(&x[5..9],&x[9..13]);assert_eq!(&x[13..16],&[0,0,0]);n+=1}}}}assert_eq!(n,162)}
 #[test]fn wrong(){for args in [&[][..],&[3,1,2,0],&[0,0,2,0],&[0,1,4,0],&[1,1,2,6],&[0,1,2,0,0]]{assert!(hhl_opt(args).is_err());}}
 #[test]fn diagonal(){let (x,_)=hhl_opt(&[0,1,2,2]).unwrap();assert_eq!(x[4],625000000);assert_eq!(&x[5..9],&[894427191,0,447213595,0]);}
}
