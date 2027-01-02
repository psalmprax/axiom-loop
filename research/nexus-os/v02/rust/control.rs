//! Bounded typed integer control-flow interpreter, pure and no_std.
//! All syntactic branches type-checked; arithmetic only in active paths.
#![cfg_attr(all(target_os="none",not(feature="kernel_service")),no_std)]
#[cfg(all(target_os="none",not(feature="kernel_service")))]
#[panic_handler]
fn panic(_: &core::panic::PanicInfo)->!{loop{core::hint::spin_loop();}}
const MAX_SRC:usize=4096;const MAX_ARGS:usize=8;const MAX_BIND:usize=32;
const MAX_VISITS:u32=4096;const MAX_ITER:u32=256;const MAX_RANGE:i64=64;const MAX_EXPR:u32=24;const MAX_BLOCK:u32=8;
#[repr(C)]
#[derive(Clone,Copy,Debug,Eq,PartialEq)]
pub struct ControlResult{pub version:u32,pub argc:u32,pub operations:u32,pub iterations:u32,pub value:i64}
#[repr(i32)]
#[derive(Clone,Copy,Debug,Eq,PartialEq)]
pub enum Error{Syntax=2,Type=3,Bound=4,Arithmetic=5}
type R<T>=Result<T,Error>;
#[derive(Clone,Copy)]
struct Binding<'a>{name:&'a[u8],value:i64,mutable:bool}
struct P<'a>{s:&'a[u8],i:usize,b:[Binding<'a>;MAX_BIND],n:usize,visits:u32,ops:u32,iters:u32}
fn start(c:u8)->bool{c.is_ascii_alphabetic()||c==b'_'}
fn cont(c:u8)->bool{start(c)||c.is_ascii_digit()}
fn reserved(s:&[u8])->bool{matches!(s,b"control"|b"fn"|b"int"|b"var"|b"let"|b"set"|b"if"|b"else"|b"for"|b"in"|b"return"|b"true"|b"false"|b"quantum"|b"classical"|b"discover"|b"rat"|b"bool"|b"mat"|b"vec")}
impl<'a>P<'a>{
    fn new(s:&'a[u8])->Self{Self{s,i:0,b:[Binding{name:b"",value:0,mutable:false};MAX_BIND],n:0,visits:0,ops:0,iters:0}}
    fn ws(&mut self){while self.i<self.s.len()&&matches!(self.s[self.i],b' '|b'\t'|b'\r'|b'\n'){self.i+=1}}
    fn token(&mut self,t:&[u8])->bool{self.ws();if self.s.get(self.i..).map_or(false,|r|r.starts_with(t)){
        if cont(t[t.len()-1])&&self.s.get(self.i+t.len()).map_or(false,|x|cont(*x)){return false}self.i+=t.len();true}else{false}}
    fn req(&mut self,t:&[u8])->R<()>{if self.token(t){Ok(())}else{Err(Error::Syntax)}}
    fn tick(&mut self)->R<()>{self.visits+=1;if self.visits>MAX_VISITS{Err(Error::Bound)}else{Ok(())}}
    fn name(&mut self)->R<&'a[u8]>{self.ws();let n=self.i;if !self.s.get(self.i).map_or(false,|c|start(*c)){return Err(Error::Syntax)}self.i+=1;while self.s.get(self.i).map_or(false,|c|cont(*c)){self.i+=1}let z=&self.s[n..self.i];if z.len()>32||reserved(z){Err(Error::Syntax)}else{Ok(z)}}
    fn find(&self,n:&[u8])->R<usize>{self.b[..self.n].iter().position(|v|v.name==n).ok_or(Error::Type)}
    fn bind(&mut self,n:&'a[u8],v:i64,m:bool)->R<()>{if self.n==MAX_BIND{return Err(Error::Bound)}if self.find(n).is_ok(){return Err(Error::Type)}self.b[self.n]=Binding{name:n,value:v,mutable:m};self.n+=1;Ok(())}
    fn number(&mut self,neg:bool)->R<i64>{self.ws();let n=self.i;let mut v=0u64;let max=if neg{1u64<<63}else{i64::MAX as u64};
        while let Some(c)=self.s.get(self.i).copied(){if !c.is_ascii_digit(){break}v=v.checked_mul(10).and_then(|x|x.checked_add((c-b'0')as u64)).filter(|&x|x<=max).ok_or(Error::Arithmetic)?;self.i+=1}
        if self.i==n||self.i-n>1&&self.s[n]==b'0'{return Err(Error::Syntax)}
        Ok(if neg&&v==1u64<<63{i64::MIN}else if neg{-(v as i64)}else{v as i64})}
    fn atom(&mut self,active:bool,d:u32)->R<i64>{self.tick()?;if d>MAX_EXPR{return Err(Error::Bound)}if self.token(b"("){let v=self.expr(active,d+1)?;self.req(b")")?;return Ok(v)}
        self.ws();if self.s.get(self.i).map_or(false,|c|c.is_ascii_digit()){return self.number(false)}let n=self.name()?;Ok(self.b[self.find(n)?].value)}
    fn unary(&mut self,a:bool,d:u32)->R<i64>{self.tick()?;if d>MAX_EXPR{return Err(Error::Bound)}if self.token(b"-"){self.ws();if self.s.get(self.i).map_or(false,|c|c.is_ascii_digit()){let v=self.number(true)?;if a{self.ops+=1}return Ok(v)}let v=self.unary(a,d+1)?;if a{self.ops+=1;return v.checked_neg().ok_or(Error::Arithmetic)}return Ok(0)}self.atom(a,d+1)}
    fn product(&mut self,a:bool,d:u32)->R<i64>{self.tick()?;let mut v=self.unary(a,d+1)?;loop{
        if self.token(b"*"){let b=self.unary(a,d+1)?;self.tick()?;if a{self.ops+=1;v=v.checked_mul(b).ok_or(Error::Arithmetic)?}}
        else if self.token(b"/"){let b=self.unary(a,d+1)?;self.tick()?;if a{self.ops+=1;if v.checked_rem(b)!=Some(0){return Err(Error::Arithmetic)}v=v.checked_div(b).ok_or(Error::Arithmetic)?}}
        else{break}
    }Ok(v)}
    fn expr(&mut self,a:bool,d:u32)->R<i64>{self.tick()?;let mut v=self.product(a,d+1)?;loop{
        if self.token(b"+"){let b=self.product(a,d+1)?;self.tick()?;if a{self.ops+=1;v=v.checked_add(b).ok_or(Error::Arithmetic)?}}
        else if self.token(b"-"){let b=self.product(a,d+1)?;self.tick()?;if a{self.ops+=1;v=v.checked_sub(b).ok_or(Error::Arithmetic)?}}
        else{break}
    }Ok(v)}
    fn cond(&mut self,a:bool)->R<bool>{let x=self.expr(a,1)?;let op=if self.token(b"=="){0}else if self.token(b"!="){1}else if self.token(b"<="){2}else if self.token(b">="){3}else if self.token(b"<"){4}else if self.token(b">"){5}else{return Err(Error::Syntax)};
        let y=self.expr(a,1)?;if a{self.ops+=1}Ok(a&&match op{0=>x==y,1=>x!=y,2=>x<=y,3=>x>=y,4=>x<y,_=>x>y})}
    fn block(&mut self,active:bool,d:u32)->R<()>{
        if d>MAX_BLOCK{return Err(Error::Bound)}self.req(b"{")?;let n=self.n;while !self.token(b"}"){self.statement(active,d)?}self.n=n;Ok(())
    }
    fn statement(&mut self,a:bool,d:u32)->R<()>{self.tick()?;
        let mutable=if self.token(b"var"){Some(true)}else if self.token(b"let"){Some(false)}else{None};
        if let Some(m)=mutable{let n=self.name()?;self.req(b":")?;self.req(b"int")?;self.req(b"=")?;let v=self.expr(a,1)?;self.req(b";")?;return self.bind(n,if a{v}else{0},m)}
        if self.token(b"set"){let n=self.name()?;let i=self.find(n)?;if !self.b[i].mutable{return Err(Error::Type)}self.req(b"=")?;let v=self.expr(a,1)?;self.req(b";")?;if a{self.b[i].value=v}return Ok(())}
        if self.token(b"if"){let c=self.cond(a)?;self.block(a&&c,d+1)?;self.req(b"else")?;self.block(a&&!c,d+1)?;return Ok(())}
        if self.token(b"for"){
            let name=self.name()?;self.req(b":")?;self.req(b"int")?;self.req(b"in")?;let lo=self.expr(a,1)?;self.req(b"..")?;let hi=self.expr(a,1)?;
            let pos=self.i;let n=self.n;
            // Dry parse body before executing: even zero-length ranges and
            // skipped outer blocks must be well typed and syntactically valid.
            self.bind(name,0,false)?;self.block(false,d+1)?;self.n=n;let end=self.i;
            if a{
                let count=hi.checked_sub(lo).ok_or(Error::Bound)?;if !(0..=MAX_RANGE).contains(&count){return Err(Error::Bound)}
                for j in 0..count{self.iters+=1;if self.iters>MAX_ITER{return Err(Error::Bound)}
                    self.i=pos;self.bind(name,lo.checked_add(j).ok_or(Error::Arithmetic)?,false)?;
                    self.block(true,d+1)?;self.n=n;
                    if self.i!=end{return Err(Error::Syntax)}
                }
            }
            self.i=end;return Ok(())
        }
        Err(Error::Syntax)
    }
    fn program(mut self,args:&[i64])->R<ControlResult>{
        self.req(b"control")?;self.req(b"fn")?;self.name()?;self.req(b"(")?;let mut argc=0;
        if !self.token(b")"){loop{if argc>=MAX_ARGS||argc>=args.len(){return Err(Error::Type)}let n=self.name()?;self.req(b":")?;self.req(b"int")?;self.bind(n,args[argc],false)?;argc+=1;if self.token(b")"){break}self.req(b",")?}}
        if argc!=args.len(){return Err(Error::Type)}self.req(b"->")?;self.req(b"int")?;self.req(b"{")?;
        while !self.token(b"return"){self.statement(true,1)?}
        let value=self.expr(true,1)?;self.req(b";")?;self.req(b"}")?;self.ws();if self.i!=self.s.len(){return Err(Error::Syntax)}
        Ok(ControlResult{version:1,argc:argc as u32,operations:self.ops,iterations:self.iters,value})
    }
}
pub fn evaluate(src:&[u8],args:&[i64])->R<ControlResult>{
    if src.is_empty()||src.len()>MAX_SRC||args.len()>MAX_ARGS{return Err(Error::Bound)}
    if !src.iter().all(|c|c.is_ascii_graphic()||matches!(c,b' '|b'\t'|b'\r'|b'\n')){return Err(Error::Syntax)}
    P::new(src).program(args)
}
/// Trusted valid aligned foreign buffers; output untouched on refusal.
#[no_mangle]
pub unsafe extern "C" fn nx_eval_control(src:*const u8,len:u32,args:*const i64,argc:u32,out:*mut ControlResult)->i32{
    if src.is_null()||out.is_null()||(out as usize)%core::mem::align_of::<ControlResult>()!=0||
      (argc!=0&&(args.is_null()||(args as usize)%core::mem::align_of::<i64>()!=0)){return 1}
    if len==0||len as usize>MAX_SRC||argc as usize>MAX_ARGS{return Error::Bound as i32}
    let s=unsafe{core::slice::from_raw_parts(src,len as usize)};
    let a=if argc==0{&[]}else{unsafe{core::slice::from_raw_parts(args,argc as usize)}};
    match evaluate(s,a){Ok(r)=>{unsafe{out.write(r)};0},Err(e)=>e as i32}
}
#[cfg(test)]
mod tests{
    use super::*;
    #[test]fn sum(){let s=b"control fn f(n:int)->int{var s:int=0;for i:int in 0..n{set s=s+i;}if s>10{set s=s-1;}else{set s=s+1;}return s;}";
        assert_eq!(evaluate(s,&[6]).unwrap().value,14);assert_eq!(evaluate(s,&[3]).unwrap().value,4);assert_eq!(evaluate(s,&[65]),Err(Error::Bound));}
    #[test]fn skipped_types_checked(){let s=b"control fn f(a:int)->int{var b:int=1;if a>0{set b=2;}else{set b=q;}return b;}";
        assert_eq!(evaluate(s,&[1]),Err(Error::Type));let s=b"control fn f(a:int)->int{for i:int in 0..0{set i=2;}return a;}";assert_eq!(evaluate(s,&[1]),Err(Error::Type));}
    #[test]fn inactive_arithmetic(){let s=b"control fn f(a:int)->int{var b:int=2;if a>0{set b=9;}else{set b=3/0;}return b;}";
        assert_eq!(evaluate(s,&[1]).unwrap().value,9);assert_eq!(evaluate(s,&[0]),Err(Error::Arithmetic));}
    #[test]fn lexical(){let s=b"control fn f(a:int)->int{if a>0{let b:int=1;}else{let b:int=2;}return b;}";assert_eq!(evaluate(s,&[1]),Err(Error::Type));}
}
