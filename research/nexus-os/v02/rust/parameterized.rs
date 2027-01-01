//! Bounded, pure parameterized scientific integer functions. No allocation,
//! external calls, mutation, I/O, floating-point, or implicit coercion.
#![cfg_attr(all(target_os="none",not(feature="kernel_service")),no_std)]
#[cfg(all(target_os="none",not(feature="kernel_service")))]
#[panic_handler]
fn panic(_: &core::panic::PanicInfo)->!{loop{core::hint::spin_loop();}}

const MAX_SOURCE:usize=4096;
const MAX_ARGS:usize=8;
const MAX_BINDINGS:usize=24;
const MAX_NODES:u32=256;
const MAX_DEPTH:u32=24;
#[repr(C)]
#[derive(Clone,Copy,Debug,Eq,PartialEq)]
pub struct Parameterized { pub version:u32,pub argc:u32,pub operations:u32,pub reserved:u32,pub value:i64 }
#[derive(Clone,Copy,Debug,Eq,PartialEq)]
enum Err { Syntax, Type, Bound, Arithmetic }
#[derive(Clone,Copy)]
struct Binding<'a>{name:&'a [u8],value:i64}
struct Parser<'a>{s:&'a [u8],i:usize,bindings:[Binding<'a>;MAX_BINDINGS],count:usize,nodes:u32,ops:u32}
type R<T>=Result<T,Err>;
fn ident_start(c:u8)->bool{c.is_ascii_alphabetic()||c==b'_'}
fn ident_next(c:u8)->bool{ident_start(c)||c.is_ascii_digit()}
fn reserved(s:&[u8])->bool{matches!(s,b"classical"|b"fn"|b"int"|b"rat"|b"bool"|b"mat"|b"vec"|b"let"|b"return"|b"quantum"|b"discover"|b"true"|b"false")}
impl<'a> Parser<'a>{
    fn new(s:&'a [u8])->Self{Self{s,i:0,bindings:[Binding{name:b"",value:0};MAX_BINDINGS],count:0,nodes:0,ops:0}}
    fn ws(&mut self){while self.i<self.s.len()&&matches!(self.s[self.i],b' '|b'\t'|b'\r'|b'\n'){self.i+=1}}
    fn token(&mut self,t:&[u8])->bool{
        self.ws();
        if self.s.get(self.i..).map_or(false,|r|r.starts_with(t)){
            if ident_next(t[t.len()-1])&&self.s.get(self.i+t.len()).map_or(false,|x|ident_next(*x)){return false;}
            self.i+=t.len();true
        }else{false}
    }
    fn require(&mut self,t:&[u8])->R<()>{if self.token(t){Ok(())}else{Err(Err::Syntax)}}
    fn name(&mut self)->R<&'a [u8]>{
        self.ws();let n=self.i;
        if !self.s.get(self.i).map_or(false,|c|ident_start(*c)){return Err(Err::Syntax)}
        self.i+=1;while self.s.get(self.i).map_or(false,|c|ident_next(*c)){self.i+=1}
        let b=&self.s[n..self.i];if b.len()>32||reserved(b){Err(Err::Syntax)}else{Ok(b)}
    }
    fn bind(&mut self,n:&'a [u8],v:i64)->R<()>{
        if self.count==MAX_BINDINGS{return Err(Err::Bound)}
        if self.bindings[..self.count].iter().any(|b|b.name==n){return Err(Err::Type)}
        self.bindings[self.count]=Binding{name:n,value:v};self.count+=1;Ok(())
    }
    fn node(&mut self,depth:u32)->R<()>{self.nodes+=1;if depth>MAX_DEPTH||self.nodes>MAX_NODES{Err(Err::Bound)}else{Ok(())}}
    fn op(&mut self,v:Option<i64>)->R<i64>{self.ops+=1;v.ok_or(Err::Arithmetic)}
    fn number(&mut self,negative:bool)->R<i64>{
        self.ws();let start=self.i;let mut v=0u64;let max=if negative{1u64<<63}else{i64::MAX as u64};
        while let Some(c)=self.s.get(self.i).copied(){if !c.is_ascii_digit(){break}
            v=v.checked_mul(10).and_then(|x|x.checked_add((c-b'0')as u64)).filter(|&x|x<=max).ok_or(Err::Arithmetic)?;self.i+=1;
        }
        if self.i==start{return Err(Err::Syntax)}
        if self.i-start>1&&self.s[start]==b'0'{return Err(Err::Syntax)}
        if negative&&v==1u64<<63{Ok(i64::MIN)}else if negative{Ok(-(v as i64))}else{Ok(v as i64)}
    }
    fn atom(&mut self,d:u32)->R<i64>{
        self.node(d)?;
        if self.token(b"("){let v=self.expr(d+1)?;self.require(b")")?;return Ok(v)}
        self.ws();
        if self.s.get(self.i).map_or(false,|c|c.is_ascii_digit()){return self.number(false)}
        let n=self.name()?;
        self.bindings[..self.count].iter().find(|b|b.name==n).map(|b|b.value).ok_or(Err::Type)
    }
    fn unary(&mut self,d:u32)->R<i64>{
        self.node(d)?;
        if self.token(b"-"){
            self.ws();if self.s.get(self.i).map_or(false,|c|c.is_ascii_digit()){let v=self.number(true)?;self.ops+=1;return Ok(v)}
            let a=self.unary(d+1)?;return self.op(a.checked_neg())
        }
        self.atom(d+1)
    }
    fn product(&mut self,d:u32)->R<i64>{
        self.node(d)?;let mut v=self.unary(d+1)?;
        loop{
            if self.token(b"*"){let b=self.unary(d+1)?;v=self.op(v.checked_mul(b))?;}
            else if self.token(b"/"){let b=self.unary(d+1)?;if v.checked_rem(b)!=Some(0){return Err(Err::Arithmetic)}v=self.op(v.checked_div(b))?;}
            else{break}
        }Ok(v)
    }
    fn expr(&mut self,d:u32)->R<i64>{
        self.node(d)?;let mut v=self.product(d+1)?;
        loop{
            if self.token(b"+"){let b=self.product(d+1)?;v=self.op(v.checked_add(b))?;}
            else if self.token(b"-"){let b=self.product(d+1)?;v=self.op(v.checked_sub(b))?;}
            else{break}
        }Ok(v)
    }
    fn program(mut self,args:&[i64])->R<Parameterized>{
        self.require(b"classical")?;self.require(b"fn")?;self.name()?;self.require(b"(")?;
        let mut argc=0usize;
        if !self.token(b")"){
            loop{
                if argc>=MAX_ARGS||argc>=args.len(){return Err(Err::Bound)}
                let n=self.name()?;self.require(b":")?;self.require(b"int")?;self.bind(n,args[argc])?;argc+=1;
                if self.token(b")"){break}self.require(b",")?;
            }
        }
        if argc!=args.len(){return Err(Err::Type)}
        self.require(b"->")?;self.require(b"int")?;self.require(b"{")?;
        while self.token(b"let"){
            let n=self.name()?;self.require(b":")?;self.require(b"int")?;self.require(b"=")?;
            let v=self.expr(1)?;self.require(b";")?;self.bind(n,v)?;
        }
        self.require(b"return")?;let value=self.expr(1)?;self.require(b";")?;self.require(b"}")?;
        self.ws();if self.i!=self.s.len(){return Err(Err::Syntax)}
        Ok(Parameterized{version:1,argc:argc as u32,operations:self.ops,reserved:0,value})
    }
}
pub fn evaluate(src:&[u8],args:&[i64])->Option<Parameterized>{
    if src.is_empty()||src.len()>MAX_SOURCE||args.len()>MAX_ARGS||!src.iter().all(|c|c.is_ascii_graphic()||matches!(c,b' '|b'\t'|b'\r'|b'\n')){return None}
    Parser::new(src).program(args).ok()
}
/// Trusted host/kernel buffers only: nonnull, aligned, valid extent. Output
/// untouched on any failure. No pointer retention or I/O.
#[no_mangle]
pub unsafe extern "C" fn nx_eval_parameterized(src:*const u8,len:u32,args:*const i64,argc:u32,out:*mut Parameterized)->i32{
    if src.is_null()||out.is_null()||len==0||len as usize>MAX_SOURCE||argc as usize>MAX_ARGS||
       (out as usize)%core::mem::align_of::<Parameterized>()!=0||
       (argc!=0&&(args.is_null()||(args as usize)%core::mem::align_of::<i64>()!=0)){return 1}
    let s=unsafe{core::slice::from_raw_parts(src,len as usize)};
    let a=if argc==0{&[]}else{unsafe{core::slice::from_raw_parts(args,argc as usize)}};
    match evaluate(s,a){Some(r)=>{unsafe{out.write(r)};0},None=>2}
}
#[cfg(test)]
mod tests{
    use super::*;
    #[test]fn pure_parameters(){
        let src=b"classical fn f(a:int,b:int)->int { let c:int=a*b; return c+1; }";
        assert_eq!(evaluate(src,&[7,-3]),Some(Parameterized{version:1,argc:2,operations:2,reserved:0,value:-20}));
        assert_eq!(evaluate(src,&[1]),None);
        assert!(evaluate(src,&[i64::MAX,2]).is_none());
    }
    #[test]fn exact_arithmetic(){
        for (src,want) in [(b"classical fn f()->int{return -9223372036854775808;}".as_slice(),Some(i64::MIN)),(b"classical fn f()->int{return -9/3;}",Some(-3)),(b"classical fn f()->int{return 3/2;}",None),(b"classical fn f()->int{return 1/0;}",None),(b"classical fn f()->int{return -9223372036854775808/-1;}",None),(b"classical fn f()->int{return 9223372036854775807+1;}",None)]{
            assert_eq!(evaluate(src,&[]).map(|r|r.value),want);
        }
    }
    #[test]fn malformed(){
        for src in [b"classical fn f(a:int,a:int)->int{return a;}".as_slice(),b"classical fn f(a:rat)->int{return a;}",b"classical fn f(a:int)->int{let a:int=1;return a;}",b"classical fn f(a:int)->int{return unknown;}",b"classical fn f(a:int)->int{return a;} extra",b"classical fn f(a:int)->int{return 01;}",b"classical fn f(a:int)->int{return a+1;\x00}"]{assert!(evaluate(src,&[0]).is_none());}
    }
}
