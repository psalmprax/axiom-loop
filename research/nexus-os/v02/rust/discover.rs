//! Typed bounded NEXUS-Q objective policy frontend. Guest parser and verified
//! native rewrite proposals only; APEDP certification and admission are host-side.
use crate::compiler::{self,Compiled};
const MAX_POLICY:usize=4096;
const MAX_CIRCUIT:usize=4096;
pub const MAX_BUDGET:u32=128;
pub const TOFFOLI_COUNT:u32=1;
pub const PEAK_WORKSPACE:u32=2;
pub const EXECUTION_COST:u32=3;
pub const ALL_CONSTRAINTS:u32=7;
pub const APEDP:u32=1;

#[repr(C)]
#[derive(Clone,Copy,Debug,PartialEq,Eq)]
pub struct DiscoveryPlan {
    pub version:u32,
    pub budget:u32,
    pub objective_count:u32,
    pub objectives:[u32;3],
    pub constraints:u32,
    pub verifier:u32,
}
const _: [();32]=[();core::mem::size_of::<DiscoveryPlan>()];
#[repr(C)]
#[derive(Clone,Copy)]
pub struct DiscoveryCompiled {
    pub plan:DiscoveryPlan,
    pub baseline:Compiled,
    pub native_candidate:Compiled,
}
const _: [();592]=[();core::mem::size_of::<DiscoveryCompiled>()];

fn alpha(c:u8)->bool{c.is_ascii_alphabetic()||c==b'_'}
fn reserved(t:&[u8])->bool{
    matches!(t,b"discover"|b"fn"|b"Circuit"|b"objective"|b"minimize"|b"constraints"|b"preserve"|
        b"toffoli_count"|b"peak_workspace"|b"execution_cost"|b"mathematical_equivalence"|b"quantum_phase"|
        b"output_contract"|b"search"|b"budget"|b"verify"|b"using"|b"APEDP"|b"return"|b"best_verified_candidate")
}
struct Parser<'a>{src:&'a[u8],pos:usize}
impl<'a> Parser<'a>{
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
        if alpha(b){
            while self.pos<self.src.len()&&(alpha(self.src[self.pos])||self.src[self.pos].is_ascii_digit()){self.pos+=1;}
        }else if b.is_ascii_digit(){
            while self.pos<self.src.len()&&(self.src[self.pos].is_ascii_digit()||self.src[self.pos]==b'_'){self.pos+=1;}
        }else if (b==b'-'&&self.src.get(self.pos)==Some(&b'>'))||(b==b'='&&self.src.get(self.pos)==Some(&b'=')){self.pos+=1;}
        else if !b"{}():;=<>,*".contains(&b){return None;}
        Some(&self.src[start..self.pos])
    }
    fn take(&mut self,t:&[u8])->Option<()> {if self.token()?==t{Some(())}else{None}}
    fn peek(&mut self)->Option<&'a[u8]>{let at=self.pos;let t=self.token();self.pos=at;t}
    fn name(&mut self)->Option<&'a[u8]>{
        let t=self.token()?;
        if t.is_empty()||t.len()>64||!alpha(t[0])||reserved(t){return None;}
        Some(t)
    }
    fn budget(&mut self)->Option<u32>{
        let t=self.token()?;
        if t.is_empty()||t.len()>16||!t[0].is_ascii_digit(){return None;}
        let mut v=0u32;let mut digit=false;
        for &c in t{
            if c==b'_'&&digit{digit=false;continue;}
            if !c.is_ascii_digit(){return None;}
            v=v.checked_mul(10)?.checked_add(u32::from(c-b'0'))?;
            if v>MAX_BUDGET{return None;}
            digit=true;
        }
        if digit&&v>0{Some(v)}else{None}
    }
    fn parse(&mut self)->Option<DiscoveryPlan>{
        self.take(b"discover")?;self.take(b"fn")?;let name=self.name()?;
        self.take(b"(")?;let arg=self.name()?;if name==arg{return None;}self.take(b":")?;self.take(b"Circuit")?;
        self.take(b")")?;self.take(b"{")?;self.take(b"objective")?;self.take(b"{")?;
        let mut objectives=[0;3];let mut len=0;
        while self.peek()?!=b"}"{
            if len==3{return None;}
            self.take(b"minimize")?;
            let v=match self.token()?{b"toffoli_count"=>TOFFOLI_COUNT,b"peak_workspace"=>PEAK_WORKSPACE,
                b"execution_cost"=>EXECUTION_COST,_=>return None};
            if objectives[..len].contains(&v){return None;}
            objectives[len]=v;len+=1;self.take(b";")?;
        }
        if len==0{return None;}
        self.take(b"}")?;self.take(b"constraints")?;self.take(b"{")?;
        let mut constraints=0u32;
        while self.peek()?!=b"}"{
            self.take(b"preserve")?;
            let bit=match self.token()?{b"mathematical_equivalence"=>1,b"quantum_phase"=>2,b"output_contract"=>4,_=>return None};
            if constraints&bit!=0{return None;}
            constraints|=bit;self.take(b";")?;
        }
        if constraints!=ALL_CONSTRAINTS{return None;}
        self.take(b"}")?;self.take(b"search")?;self.take(b"budget")?;self.take(b"=")?;
        let budget=self.budget()?;self.take(b";")?;
        self.take(b"verify")?;self.take(b"using")?;self.take(b"APEDP")?;self.take(b";")?;
        self.take(b"return")?;self.take(b"best_verified_candidate")?;self.take(b";")?;self.take(b"}")?;
        if !self.token()?.is_empty(){return None;}
        Some(DiscoveryPlan{version:1,budget,objective_count:len as u32,objectives,constraints,verifier:APEDP})
    }
}
/// Only the fixed user-supplied field objective, not arbitrary synthesis.
#[repr(C)]
#[derive(Clone,Copy,Debug,PartialEq,Eq)]
pub struct FieldPlan {
    pub version:u32,pub field_size:u32,pub modulus:u32,pub input_count:u32,
    pub objective_mask:u32,pub certify:u32,pub pure_zero_target:u32,
}
const _: [();28]=[();core::mem::size_of::<FieldPlan>()];
pub fn parse_field(source:&[u8])->Option<FieldPlan>{
    if source.is_empty()||source.len()>MAX_POLICY||!source.is_ascii()||
        source.iter().any(|b|!b.is_ascii_graphic()&&!matches!(*b,b' '|b'\n'|b'\r'|b'\t')){return None;}
    let mut p=Parser{src:source,pos:0};
    for t in [b"discover".as_slice(),b"fn",b"field_multiply",b"(",b"a",b":",b"GF",b"<",b"4096",b">",b",",
              b"b",b":",b"GF",b"<",b"4096",b">",b")",b"->",b"GF",b"<",b"4096",b">",b"{",
              b"ensure",b"result",b"==",b"a",b"*",b"b",b";",b"minimize",b"{",b"quantum_gates",b",",
              b"ancilla_qubits",b",",b"computational_cost",b"}",b"certify",b"exact",b";",b"}"]{
        p.take(t)?;
    }
    if !p.token()?.is_empty(){return None;}
    Some(FieldPlan{version:1,field_size:4096,modulus:0x1053,input_count:2,objective_mask:7,certify:1,pure_zero_target:1})
}
#[no_mangle]
pub unsafe extern "C" fn nx_discover_field_plan(src:*const u8,len:u32,out:*mut FieldPlan)->i32{
    if src.is_null()||out.is_null()||len==0||len as usize>MAX_POLICY||
        (out as usize)%core::mem::align_of::<FieldPlan>()!=0{return 1;}
    let bytes=unsafe{core::slice::from_raw_parts(src,len as usize)};
    match parse_field(bytes){Some(p)=>{unsafe{out.write(p);}0},None=>2}
}

pub fn parse(source:&[u8])->Option<DiscoveryPlan>{
    if source.is_empty()||source.len()>MAX_POLICY||!source.is_ascii()||
        source.iter().any(|b|!b.is_ascii_graphic()&&!matches!(*b,b' '|b'\n'|b'\r'|b'\t')){return None;}
    Parser{src:source,pos:0}.parse()
}
/// Trusted buffer API; return 0 success, 1 invalid buffers, 2 invalid policy.
/// No output write on refusal. Source and output may alias after parse completes.
#[no_mangle]
pub unsafe extern "C" fn nx_discovery_plan(src:*const u8,len:u32,out:*mut DiscoveryPlan)->i32{
    if src.is_null()||out.is_null()||len==0||len as usize>MAX_POLICY||
        (out as usize)%core::mem::align_of::<DiscoveryPlan>()!=0{return 1;}
    let bytes=unsafe{core::slice::from_raw_parts(src,len as usize)};
    match parse(bytes){Some(p)=>{unsafe{out.write(p);}0},None=>2}
}
/// Parse policy and compile a separately bound Circuit with existing exact
/// native compiler. No APEDP verdict is implied. A budget of one yields only
/// the baseline descriptor and does not invoke optimization.
#[no_mangle]
pub unsafe extern "C" fn nx_discover_compile(policy:*const u8,policy_len:u32,circuit:*const u8,circuit_len:u32,out:*mut DiscoveryCompiled)->i32{
    if policy.is_null()||circuit.is_null()||out.is_null()||policy_len==0||circuit_len==0||
        policy_len as usize>MAX_POLICY||circuit_len as usize>MAX_CIRCUIT||
        (out as usize)%core::mem::align_of::<DiscoveryCompiled>()!=0{return 1;}
    let spec=unsafe{core::slice::from_raw_parts(policy,policy_len as usize)};
    let src=unsafe{core::slice::from_raw_parts(circuit,circuit_len as usize)};
    let Some(plan)=parse(spec)else{return 2;};
    let Some(baseline)=compiler::compile(src,false)else{return 3;};
    let native_candidate=if plan.budget>1{
        let Some(c)=compiler::compile(src,true)else{return 3;};c
    }else{baseline};
    unsafe{out.write(DiscoveryCompiled{plan,baseline,native_candidate});}
    0
}

#[cfg(test)]
mod tests{
    use super::*;
    const POLICY:&[u8]=b"discover fn optimize_circuit(circuit: Circuit) { objective { minimize toffoli_count; minimize peak_workspace; minimize execution_cost; } constraints { preserve mathematical_equivalence; preserve quantum_phase; preserve output_contract; } search budget = 32; verify using APEDP; return best_verified_candidate; }";
    #[test]fn exact_policy(){
        let p=parse(POLICY).unwrap();assert_eq!(p.objectives,[1,2,3]);assert_eq!(p.budget,32);assert_eq!(p.constraints,7);
        let s=core::str::from_utf8(POLICY).unwrap();
        for (old,new) in [("minimize toffoli_count","maximize toffoli_count"),("peak_workspace","toffoli_count"),
          ("preserve quantum_phase;",""),("preserve output_contract;","preserve unknown;"),
          ("32","0"),("32","129"),("32","1__2"),("APEDP","none"),("best_verified_candidate","best_unverified_candidate"),
          ("Circuit","String"),("circuit:","optimize_circuit:"),("}","};")]{
            assert!(parse(s.replace(old,new).as_bytes()).is_none(),"{old}");
        }
    }
    #[test]fn field_signature(){
        let text=b"discover fn field_multiply(a: GF<4096>, b: GF<4096>) -> GF<4096> { ensure result == a * b; minimize { quantum_gates, ancilla_qubits, computational_cost } certify exact; }";
        let plan=parse_field(text).unwrap();
        assert_eq!((plan.field_size,plan.modulus,plan.pure_zero_target),(4096,0x1053,1));
        let s=core::str::from_utf8(text).unwrap();
        for (old,new) in [("4096","256"),("==","="),("a * b","a + b"),("certify exact","certify approximate"),("ancilla_qubits","arbitrary")]{assert!(parse_field(s.replace(old,new).as_bytes()).is_none());}
    }
    #[test]fn candidate_binding(){
        let src=b"quantum fn sample()->bits[3]{ q=qubits[3](); CCX(q[0],q[1],q[2]); Z(q[0]); CCX(q[0],q[1],q[2]); X(q[1]); X(q[1]); return measure(q);}";
        let mut out=core::mem::MaybeUninit::uninit();
        assert_eq!(unsafe{nx_discover_compile(POLICY.as_ptr(),POLICY.len() as u32,src.as_ptr(),src.len() as u32,out.as_mut_ptr())},0);
        let v=unsafe{out.assume_init()};assert_eq!((v.baseline.ngates,v.native_candidate.ngates),(5,3));
        let bad=b"not a circuit";
        assert_eq!(unsafe{nx_discover_compile(POLICY.as_ptr(),POLICY.len() as u32,bad.as_ptr(),bad.len() as u32,out.as_mut_ptr())},3);
    }
}
