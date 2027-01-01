//! Closed, bounded NEXUS-Q subset. No allocator, OS services or implicit cloning.
//! Exact recursive rewrites use proof replay before emitting a shorter descriptor.
use crate::Gate;

const MAX_SOURCE:usize=4096;
const MAX_GATES:usize=64;
const MAX_STEPS:u32=16384;
const MAX_SLOTS:u64=1_000_000_000;
const EMPTY:Gate=Gate{op:0,a:0,b:0,c:0};

#[repr(C)]
#[derive(Clone,Copy)]
pub struct Compiled {
    pub width:u32,pub ngates:u32,pub original_ngates:u32,pub rewrites:u32,
    pub copies:u64,pub gates:[Gate;MAX_GATES],
}
const _: [();280]=[();core::mem::size_of::<Compiled>()];

fn op(t:&[u8])->Option<u8>{
    Some(match t {b"H"=>1,b"X"=>2,b"Y"=>3,b"Z"=>4,b"S"=>5,b"SDG"=>6,b"T"=>7,b"TDG"=>8,
        b"CX"=>9,b"CZ"=>10,b"SWAP"=>11,b"CCX"=>12,b"CCZ"=>13,_=>return None})
}
fn arity(o:u8)->usize { if o>=12 {3} else if o>=9 {2} else {1} }
fn alpha(b:u8)->bool{ b.is_ascii_alphabetic()||b==b'_' }
fn reserved(t:&[u8])->bool{
    op(t).is_some()||matches!(t,b"quantum"|b"fn"|b"bits"|b"qubits"|b"for"|b"in"|b"return"|b"measure"|b"repeat_independent"|b"copies"|b"execute_stream")
}
struct Parser<'a>{src:&'a[u8],pos:usize,reg:&'a[u8],width:u32,
    env:[(&'a[u8],u8);4],steps:u32,gates:[Gate;MAX_GATES],ngates:usize}
impl<'a> Parser<'a>{
    fn new(src:&'a[u8])->Self { Self{src,pos:0,reg:b"",width:0,env:[(b"",0);4],
        steps:0,gates:[EMPTY;MAX_GATES],ngates:0} }
    fn token(&mut self)->Option<&'a[u8]>{
        loop{
            while self.pos<self.src.len()&&self.src[self.pos].is_ascii_whitespace(){self.pos+=1;}
            if self.src.get(self.pos..self.pos+2)==Some(b"//"){
                while self.pos<self.src.len()&&self.src[self.pos]!=b'\n'{self.pos+=1;}
            }else{break;}
        }
        let start=self.pos;
        if start==self.src.len(){return Some(b"");}
        let b=self.src[start];self.pos+=1;
        if alpha(b) {
            while self.pos<self.src.len()&&(alpha(self.src[self.pos])||self.src[self.pos].is_ascii_digit()){self.pos+=1;}
        } else if b.is_ascii_digit(){
            while self.pos<self.src.len()&&(self.src[self.pos].is_ascii_digit()||self.src[self.pos]==b'_'){self.pos+=1;}
        } else if (b==b'-'&&self.src.get(self.pos)==Some(&b'>'))||(b==b'.'&&self.src.get(self.pos)==Some(&b'.')){self.pos+=1;}
        else if !b"{}[]();=,".contains(&b){return None;}
        Some(&self.src[start..self.pos])
    }
    fn peek(&mut self)->Option<&'a[u8]>{let at=self.pos;let t=self.token();self.pos=at;t}
    fn take(&mut self,t:&[u8])->Option<()>{if self.token()?==t{Some(())}else{None}}
    fn accept(&mut self,t:&[u8])->Option<bool>{if self.peek()?==t{self.take(t)?;Some(true)}else{Some(false)}}
    fn name(&mut self)->Option<&'a[u8]>{
        let t=self.token()?;if t.is_empty()||t.len()>64||!alpha(t[0])||reserved(t){return None;}
        Some(t)
    }
    fn number(t:&[u8])->Option<u64>{
        if t.is_empty()||t.len()>24||!t[0].is_ascii_digit(){return None;}
        let mut v=0u64;let mut digit=false;
        for &c in t{
            if c==b'_' {if !digit{return None;}digit=false;}
            else if c.is_ascii_digit(){v=v.checked_mul(10)?.checked_add(u64::from(c-b'0'))?;digit=true;}
            else{return None;}
        }
        if digit{Some(v)}else{None}
    }
    fn integer(&mut self)->Option<u64>{Self::number(self.token()?)}
    fn step(&mut self)->Option<()>{self.steps+=1;if self.steps>MAX_STEPS{None}else{Some(())}}
    fn read_gate(&mut self,o:u8,depth:usize)->Option<()>{
        if self.ngates==MAX_GATES{return None;}
        self.take(b"(")?;let mut q=[0u8;3];
        for i in 0..arity(o){
            if i>0{self.take(b",")?;}
            self.take(self.reg)?;self.take(b"[")?;let t=self.token()?;
            let v=self.env[..depth].iter().find(|(k,_)|*k==t).map(|(_,x)|u64::from(*x));
            let x=match v {Some(a)=>a,None=>Self::number(t)?};
            if x>=u64::from(self.width)||q[..i].contains(&(x as u8)){return None;}
            q[i]=x as u8;self.take(b"]")?;
        }
        self.take(b")")?;self.take(b";")?;
        self.gates[self.ngates]=Gate{op:o,a:q[0],b:q[1],c:q[2]};self.ngates+=1;Some(())
    }
    fn body(&mut self,depth:usize)->Option<u32>{
        let mut stmts=0u32;
        loop {
            let t=self.peek()?;
            if let Some(o)=op(t){self.token()?;self.step()?;self.read_gate(o,depth)?;}
            else if t==b"for"{
                if depth>=4{return None;}
                self.token()?;self.step()?;let var=self.name()?;
                if var==self.reg||self.env[..depth].iter().any(|(k,_)|*k==var){return None;}
                self.take(b"in")?;let start=self.integer()?;self.take(b"..")?;let end=self.integer()?;
                if start>=end||end>u64::from(self.width){return None;}
                self.take(b"{")?;let body_start=self.pos;
                for i in start..end{
                    self.pos=body_start;self.env[depth]=(var,i as u8);
                    if self.body(depth+1)?==0{return None;}
                    self.take(b"}")?;
                }
                self.env[depth]=(b"",0);
            } else {break;}
            stmts+=1;
        }
        Some(stmts)
    }
    fn parse(mut self)->Option<Compiled>{
        self.take(b"quantum")?;self.take(b"fn")?;self.name()?;self.take(b"(")?;self.take(b")")?;
        let bits=if self.accept(b"->")?{self.take(b"bits")?;self.take(b"[")?;let x=self.integer()?;self.take(b"]")?;Some(x)}else{None};
        self.take(b"{")?;self.reg=self.name()?;self.take(b"=")?;self.take(b"qubits")?;self.take(b"[")?;
        let width=self.integer()?;if !(1..=64).contains(&width){return None;}self.width=width as u32;
        self.take(b"]")?;self.take(b"(")?;self.take(b")")?;self.take(b";")?;
        self.body(0)?;
        let copies=if self.accept(b"return")?{
            self.take(b"measure")?;self.take(b"(")?;self.take(self.reg)?;self.take(b")")?;self.take(b";")?;
            if bits!=Some(width){return None;}0
        }else{
            let ensemble=self.name()?;if bits.is_some()||ensemble==self.reg{return None;}
            self.take(b"=")?;self.take(b"repeat_independent")?;self.take(b"(")?;self.take(self.reg)?;
            self.take(b",")?;self.take(b"copies")?;self.take(b"=")?;let copies=self.integer()?;
            if copies==0||copies>MAX_SLOTS/width{return None;}
            self.take(b")")?;self.take(b";")?;self.take(b"execute_stream")?;self.take(b"(")?;
            self.take(ensemble)?;self.take(b")")?;self.take(b";")?;copies
        };
        self.take(b"}")?;if !self.token()?.is_empty(){return None;}
        Some(Compiled{width:self.width,ngates:self.ngates as u32,original_ngates:self.ngates as u32,
            rewrites:0,copies,gates:self.gates})
    }
}
fn same(a:Gate,b:Gate)->bool{a.op==b.op&&a.a==b.a&&a.b==b.b&&a.c==b.c}
fn support(g:Gate)->u64{(1u64<<g.a)|if g.op>=9 {1u64<<g.b}else{0}|if g.op>=12 {1u64<<g.c}else{0}}
fn phase(g:Gate)->Option<u8>{Some(match g.op{4=>4,5=>2,6=>6,7=>1,8=>7,_=>return None})}
fn phase_gate(q:u8,k:u8)->Option<Gate>{
    let op=match k%8{0=>0,1=>7,2=>5,4=>4,6=>6,7=>8,_=>return None};
    Some(if op==0{EMPTY}else{Gate{op,a:q,b:0,c:0}})
}
// Full-unitary identities including global phase: diagonal powers of T, and
// exact involutions. The symmetric-wire cases denote the same operator.
fn merge(a:Gate,b:Gate)->Option<Gate>{
    if a.a==b.a {if let (Some(x),Some(y))=(phase(a),phase(b)){return phase_gate(a.a,x+y);}}
    if a.op!=b.op{return None;}
    match a.op {
        1|2|3|9 if same(a,b)=>Some(EMPTY),
        10|11|13 if support(a)==support(b)=>Some(EMPTY),
        12 if a.c==b.c&&support(a)==support(b)=>Some(EMPTY),
        _=>None,
    }
}
#[derive(Clone,Copy)]
struct Edit {i:u8,j:u8,out:Gate}
const NO_EDIT:Edit=Edit{i:0,j:0,out:EMPTY};
fn edit(list:&mut[Gate;MAX_GATES],len:&mut usize,i:usize,j:usize,out:Gate){
    // Retained operator occupies left index, and original between-list order
    // remains intact. Every removed element is shifted, then tail zeroed.
    if out.op!=0{
        list[i]=out;
        for k in j..*len-1 {list[k]=list[k+1];}
        *len-=1;
    }else{
        for k in j..*len-1 {list[k]=list[k+1];}
        *len-=1;
        for k in i..*len-1 {list[k]=list[k+1];}
        *len-=1;
    }
    for g in &mut list[*len..]{*g=EMPTY;}
}
// Independent proof replay does not call discovery or merge(). Establish
// exact involutions/diagonal roots by matching basis action rules explicitly.
fn valid_pair(a:Gate,b:Gate,c:Gate)->bool {
    let exponent=|g:Gate|match g.op {4=>Some(4u8),5=>Some(2),6=>Some(6),7=>Some(1),8=>Some(7),_=>None};
    if a.a==b.a {
        if let (Some(x),Some(y))=(exponent(a),exponent(b)){
            let p=(x+y)%8;
            return if p==0{same(c,EMPTY)}else{c.a==a.a&&c.b==0&&c.c==0&&exponent(c)==Some(p)};
        }
    }
    if !same(c,EMPTY)||a.op!=b.op{return false;}
    match a.op {
        1|2|3=>a.a==b.a,
        9=>a.a==b.a&&a.b==b.b,
        10|11=>(a.a==b.a&&a.b==b.b)||(a.a==b.b&&a.b==b.a),
        12=>a.c==b.c&&((a.a==b.a&&a.b==b.b)||(a.a==b.b&&a.b==b.a)),
        13=>[a.a,a.b,a.c].iter().all(|x|[b.a,b.b,b.c].contains(x)),
        _=>false,
    }
}
fn verify(before:&Compiled,after:&Compiled,proof:&[Edit])->bool{
    if before.width!=after.width||before.copies!=after.copies||
        before.ngates!=after.original_ngates||after.ngates>before.ngates||
        after.rewrites as usize!=proof.len(){return false;}
    let mut list=before.gates;let mut len=before.ngates as usize;
    for e in proof{
        let (i,j)=(e.i as usize,e.j as usize);
        if i>=j||j>=len||!valid_pair(list[i],list[j],e.out){return false;}
        if list[i+1..j].iter().any(|g|support(*g)&support(list[i])!=0){return false;}
        edit(&mut list,&mut len,i,j,e.out);
    }
    len==after.ngates as usize&&list.iter().zip(after.gates.iter()).all(|(&x,&y)|same(x,y))
}
fn adjacent_inverse(a:Gate,b:Gate)->bool {
    a.a==b.a&&a.b==b.b&&a.c==b.c&&
        ((a.op==b.op&&matches!(a.op,1|2|3|4|9|10|11|12|13))||
         matches!((a.op,b.op),(5,6)|(6,5)|(7,8)|(8,7)))
}
fn optimize_strategy(before:Compiled,extended:bool)->Option<Compiled>{
    let mut after=before;let mut len=before.ngates as usize;
    let mut proof=[NO_EDIT;MAX_GATES];let mut count=0usize;
    loop{
        let mut found=None;
        'search: for i in 0..len{
            let mask=support(after.gates[i]);
            for j in i+1..len{
                let b=after.gates[j];
                let rewrite=if extended{merge(after.gates[i],b)}else if adjacent_inverse(after.gates[i],b){Some(EMPTY)}else{None};
                if let Some(out)=rewrite{found=Some((i,j,out));break 'search;}
                if !extended||support(b)&mask!=0 {break;}
            }
        }
        if let Some((i,j,out))=found{
            proof[count]=Edit{i:i as u8,j:j as u8,out};count+=1;
            edit(&mut after.gates,&mut len,i,j,out);
        }else{break;}
    }
    after.ngates=len as u32;after.rewrites=count as u32;
    if verify(&before,&after,&proof[..count])&&
        ((count==0&&after.ngates==before.ngates)||(count>0&&after.ngates<before.ngates)){
        Some(after)
    }else{None}
}
fn cost(c:&Compiled)->[u32;3]{
    let gates=&c.gates[..c.ngates as usize];
    [c.ngates,gates.iter().filter(|g|g.op>=12).count() as u32,
      gates.iter().filter(|g|matches!(g.op,1|7|8)).count() as u32]
}
fn optimize(before:Compiled)->Option<Compiled>{
    // Preserve the established adjacent-inverse result unless the extended
    // proof-replayed candidate strictly Pareto improves gate count, scarce
    // CCX/CCZ count and native H/T/TDG denominator-growth budget.
    let incumbent=optimize_strategy(before,false)?;
    let candidate=optimize_strategy(before,true)?;
    let a=cost(&candidate);let b=cost(&incumbent);
    if a.iter().zip(b).all(|(&x,y)|x<=y)&&a!=b{Some(candidate)}else{Some(incumbent)}
}
pub fn compile(src:&[u8],optimize_flag:bool)->Option<Compiled>{
    if src.is_empty()||src.len()>MAX_SOURCE||!src.is_ascii(){return None;}
    let parsed=Parser::new(src).parse()?;
    if optimize_flag{optimize(parsed)}else{Some(parsed)}
}
/// Trusted buffer ABI. Caller owns readable src[len] and aligned writable out.
/// No output write on refusal; source and result may alias since parsing and
/// proof replay complete before ptr::write.
#[no_mangle]
pub unsafe extern "C" fn nx_compile_nq(src:*const u8,len:u32,out:*mut Compiled,optimize_flag:u32)->i32{
    if src.is_null()||out.is_null()||len==0||len as usize>MAX_SOURCE||optimize_flag>1||
        (out as usize)%core::mem::align_of::<Compiled>()!=0{return 1;}
    // SAFETY: pointer ranges are owned and validated by the kernel caller.
    let bytes=unsafe{core::slice::from_raw_parts(src,len as usize)};
    match compile(bytes,optimize_flag==1){
        Some(result)=>{unsafe{core::ptr::write(out,result);}0}
        None=>2,
    }
}

#[cfg(test)]
mod tests{
    use super::*;
    #[test] fn exact_rewrites_and_loops(){
        let src=b"quantum fn example()->bits[4]{ q=qubits[4](); for i in 0..4 {X(q[i]);} H(q[0]); Z(q[3]); H(q[0]); T(q[1]); T(q[1]); return measure(q);}";
        let b=compile(src,false).unwrap();let a=compile(src,true).unwrap();
        assert_eq!((b.width,b.ngates,a.ngates,a.rewrites),(4,9,6,2));
        let bad=b"quantum fn e()->bits[2]{ q=qubits[2](); CX(q[0],q[0]);return measure(q);}";
        assert!(compile(bad,true).is_none());
    }
    #[test] fn certificate_refuses_overlap(){
        let b=compile(b"quantum fn e()->bits[2]{q=qubits[2]();H(q[0]);Z(q[0]);H(q[0]);return measure(q);}",false).unwrap();
        let mut a=b;a.ngates=1;a.rewrites=1;a.gates=[EMPTY;MAX_GATES];a.gates[0]=b.gates[1];
        assert!(!verify(&b,&a,&[Edit{i:0,j:2,out:EMPTY}]));
        assert_eq!(optimize(b).unwrap().ngates,3);
    }
}
