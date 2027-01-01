//! Bounded exact sparse cyclotomic executor, also built into the ring-3 ELF.
//! No allocator, filesystem, network, floating point or hosted OS calls in guest.
#![cfg_attr(target_os = "none", no_std)]

#[cfg(target_os = "none")]
#[panic_handler]
fn panic(_: &core::panic::PanicInfo<'_>) -> ! {
    // Any unexpected internal invariant violation faults only the guest process.
    unsafe { core::arch::asm!("ud2", options(noreturn, nostack)); }
}

const MAX_SUPPORT: usize = 32;
const MAX_GATES: usize = 64;
const MAX_EXP: u32 = 20;
const H:u8=1; const X:u8=2; const Y:u8=3; const Z:u8=4; const S:u8=5;
const SDG:u8=6; const T:u8=7; const TDG:u8=8; const CX:u8=9; const CZ:u8=10;
const SWAP:u8=11; const CCX:u8=12; const CCZ:u8=13;

#[repr(C)]
#[derive(Clone, Copy)]
pub struct Gate { pub op:u8, pub a:u8, pub b:u8, pub c:u8 }
#[repr(C)]
#[derive(Clone, Copy, Debug, PartialEq, Eq)]
pub struct Prob { pub a:i64, pub b:i64 }
#[derive(Clone, Copy)]
struct Amp { a:i64,b:i64,c:i64,d:i64 }
impl Amp {
    const ZERO:Self=Self{a:0,b:0,c:0,d:0};
    const ONE:Self=Self{a:1,b:0,c:0,d:0};
    fn add(self,x:Self)->Self{Self{a:self.a+x.a,b:self.b+x.b,c:self.c+x.c,d:self.d+x.d}}
    fn neg(self)->Self{Self{a:-self.a,b:-self.b,c:-self.c,d:-self.d}}
    fn mul_i(self)->Self{Self{a:-self.c,b:-self.d,c:self.a,d:self.b}}
    fn mul_root(self)->Self{Self{a:2*self.b,b:self.a,c:2*self.d,d:self.c}}
    fn zero(self)->bool{self.a==0&&self.b==0&&self.c==0&&self.d==0}
    fn prob(self)->Prob{Prob{a:self.a*self.a+2*self.b*self.b+self.c*self.c+2*self.d*self.d,
                             b:2*self.a*self.b+2*self.c*self.d}}
}
#[derive(Clone, Copy)]
struct Entry { label:u64, amp:Amp }
impl Entry { const ZERO:Self=Self{label:0,amp:Amp::ZERO}; }
struct Distribution { entries:[Entry;MAX_SUPPORT], len:usize, exponent:u32 }

// Each H/T/TDG multiplies the denominator by sqrt(2). The absolute sum of
// integer coefficients over all entries can at most double at each such
// gate, and other gates preserve this bound. MAX_EXP=20 gives at most 2^20
// absolute coefficient sum, so all arithmetic and squared norms fit i64.
fn gate_valid(g:Gate,width:u32)->bool {
    (H..=CCZ).contains(&g.op) && u32::from(g.a)<width &&
    (g.op<CX || (u32::from(g.b)<width && g.a!=g.b)) &&
    (g.op<CCX || (u32::from(g.c)<width && g.c!=g.a && g.c!=g.b))
}
fn insert(out:&mut [Entry;2*MAX_SUPPORT],len:&mut usize,label:u64,amp:Amp)->Option<()> {
    for e in &mut out[..*len] {
        if e.label==label {e.amp=e.amp.add(amp);return Some(());}
    }
    if *len==out.len(){return None;}
    out[*len]=Entry{label,amp};*len+=1;Some(())
}
fn nonnegative(p:Prob)->bool {
    if p.a>=0 && p.b>=0{return true;}
    if p.a<0 && p.b<=0{return false;}
    let (a,b)=(i128::from(p.a),i128::from(p.b));
    if a>=0 {a*a>=2*b*b} else {2*b*b>=a*a}
}
fn distribution(width:u32,gates:&[Gate])->Option<Distribution> {
    if !(1..=64).contains(&width)||gates.len()>MAX_GATES{return None;}
    // Validate *all* gate indices before any shifts or gate arithmetic.
    if gates.iter().any(|&g|!gate_valid(g,width)){return None;}
    let mut result=Distribution{entries:[Entry::ZERO;MAX_SUPPORT],len:1,exponent:0};
    result.entries[0].amp=Amp::ONE;
    for &g in gates {
        if g.op==H||g.op==T||g.op==TDG {
            if result.exponent==MAX_EXP{return None;}
            result.exponent+=1;
        }
        let a=1u64<<g.a;
        let b=if g.op>=CX{1u64<<g.b}else{0};
        let c=if g.op>=CCX{1u64<<g.c}else{0};
        let mut next=[Entry::ZERO;2*MAX_SUPPORT];let mut len=0;
        for &e in &result.entries[..result.len] {
            let q=e.label;let v=e.amp;
            if g.op==H {
                // H|0>=(|0>+|1>)/sqrt2, H|1>=(|0>-|1>)/sqrt2.
                insert(&mut next,&mut len,q&!a,v)?;
                insert(&mut next,&mut len,q|a,if q&a!=0{v.neg()}else{v})?;
                continue;
            }
            let (label,amp)=match g.op {
                X=>(q^a,v),
                Y=>(q^a,if q&a!=0{v.mul_i().neg()}else{v.mul_i()}),
                Z=>(q,if q&a!=0{v.neg()}else{v}),
                S=>(q,if q&a!=0{v.mul_i()}else{v}),
                SDG=>(q,if q&a!=0{v.mul_i().neg()}else{v}),
                T|TDG=>(q,if q&a==0{v.mul_root()}else{v.add(if g.op==TDG{v.mul_i().neg()}else{v.mul_i()})}),
                CX=>(if q&a!=0{q^b}else{q},v),
                CZ=>(q,if q&a!=0&&q&b!=0{v.neg()}else{v}),
                SWAP=>(if (q&a!=0)!=(q&b!=0){q^a^b}else{q},v),
                CCX=>(if q&a!=0&&q&b!=0{q^c}else{q},v),
                CCZ=>(q,if q&a!=0&&q&b!=0&&q&c!=0{v.neg()}else{v}),
                _=>return None,
            };
            insert(&mut next,&mut len,label,amp)?;
        }
        // H branches may cancel. Charge actual post-gate nonzero support,
        // never truncate; collect exact nonzeros before checking the cap.
        let mut count=0;
        for e in &next[..len] {
            if e.amp.zero(){continue;}
            if count==MAX_SUPPORT{return None;}
            result.entries[count]=*e;count+=1;
        }
        if count==0{return None;}
        result.len=count;
    }
    // Explicit deterministic ascending 64-bit computational basis labels.
    // Avoid allocation and a general-purpose sort in the guest binary.
    for i in 1..result.len {
        let mut j=i;
        while j>0 && result.entries[j-1].label>result.entries[j].label {
            result.entries.swap(j-1,j);j-=1;
        }
    }
    let (mut a,mut b)=(0i64,0i64);
    for e in &result.entries[..result.len] {
        let p=e.amp.prob();if !nonnegative(p){return None;}a+=p.a;b+=p.b;
    }
    if a!=(1i64<<result.exponent)||b!=0{return None;}
    Some(result)
}

/// Stable C ABI; all pointed-to buffers are caller-owned, valid and disjoint.
/// Output arrays must have 32 entries. On failure, writes no output.
/// This is the exact distribution core, not a simulator for unrestricted width.
#[no_mangle]
pub unsafe extern "C" fn nx_sparse_distribution(width:u32,ngates:u32,gates:*const Gate,
        probs:*mut Prob,labels:*mut u64,exp:*mut u32,outcomes:*mut u32)->i32 {
    if ngates as usize>MAX_GATES || gates.is_null() || probs.is_null() || labels.is_null() || exp.is_null() || outcomes.is_null() {return 0;}
    let gs=unsafe{core::slice::from_raw_parts(gates,ngates as usize)};
    let Some(dist)=distribution(width,gs)else{return 0;};
    for (i,e) in dist.entries[..dist.len].iter().enumerate(){
        unsafe{probs.add(i).write(e.amp.prob());labels.add(i).write(e.label);}
    }
    unsafe{exp.write(dist.exponent);outcomes.write(dist.len as u32);}
    1
}

#[cfg(test)]
mod tests {
    use super::*;
    fn g(op:u8,a:u8,b:u8,c:u8)->Gate{Gate{op,a,b,c}}
    #[test]
    fn phase_and_sparse_labels(){
        let gates=[g(X,5,0,0),g(H,63,0,0),g(T,63,0,0),g(H,63,0,0),g(CX,63,0,0),g(H,11,0,0),g(CZ,11,63,0),g(H,11,0,0)];
        let d=distribution(64,&gates).unwrap();assert_eq!((d.len,d.exponent),(2,5));
        assert_eq!(d.entries[0].label,32);assert_eq!(d.entries[1].label,(1<<63)|(1<<11)|33);
        assert_eq!(d.entries[0].amp.prob(),Prob{a:16,b:8});assert_eq!(d.entries[1].amp.prob(),Prob{a:16,b:-8});
    }
    #[test]
    fn bounded_and_cancellation(){
        let gates=[g(H,4,0,0),g(H,4,0,0)];let d=distribution(64,&gates).unwrap();assert_eq!(d.len,1);assert_eq!(d.entries[0].label,0);
        assert!(distribution(64,&[g(H,0,0,0),g(H,1,0,0),g(H,2,0,0),g(H,3,0,0),g(H,4,0,0),g(H,5,0,0)]).is_none());
        assert!(distribution(1,&[g(H,0,0,0);21]).is_none());
        assert!(distribution(64,&[g(CX,0,0,0)]).is_none());assert!(distribution(64,&[g(X,64,0,0)]).is_none());
        assert!(distribution(65,&[]).is_none());assert!(distribution(0,&[]).is_none());
    }
}
