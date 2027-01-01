//! Native bounded, exact classical/scientific NQL subset.
//! Separate parser, typed AST and evaluator; no allocator, OS services or quantum coercion.
const MAX_SOURCE:usize=4096;
const MAX_NODES:usize=128;
const MAX_STMTS:usize=64;
const MAX_BINDINGS:usize=16;
const MAX_DEPTH:usize=8;
const MAX_WORK:u32=4096;
const NONE:u8=255;
const INT:u8=1;const RAT:u8=2;const BOOL:u8=3;const VEC:u8=4;const MAT:u8=5;
#[derive(Clone,Copy,PartialEq,Eq)]
struct Ty{tag:u8,rows:u8,cols:u8}
impl Ty{
    const EMPTY:Self=Self{tag:0,rows:0,cols:0};
    fn scalar(tag:u8)->Self{Self{tag,rows:1,cols:1}}
    fn len(self)->usize{self.rows as usize*self.cols as usize}
    fn numeric(self)->bool{matches!(self.tag,INT|RAT)}
    fn tensor(self)->bool{matches!(self.tag,VEC|MAT)}
}
#[derive(Clone,Copy,Debug,PartialEq,Eq)]
struct Rat{n:i64,d:u64}
impl Rat{
    const ZERO:Self=Self{n:0,d:1};
    const fn integer(n:i64)->Self{Self{n,d:1}}
    fn normalized(mut n:i128,mut d:i128)->Option<Self>{
        if d==0{return None}
        if d<0{n=n.checked_neg()?;d=d.checked_neg()?}
        let mut a=n.unsigned_abs();let mut b=d as u128;
        while b!=0{let r=a%b;a=b;b=r;}
        let g=i128::try_from(a).ok()?;
        let n=n/g;let d=d/g;
        if d<1||d>i64::MAX as i128{return None}
        Some(Self{n:i64::try_from(n).ok()?,d:d as u64})
    }
    fn add(self,x:Self,subtract:bool)->Option<Self>{
        let a=i128::from(self.n)*i128::from(x.d);let b=i128::from(x.n)*i128::from(self.d);
        Self::normalized(if subtract{a.checked_sub(b)?}else{a.checked_add(b)?},i128::from(self.d)*i128::from(x.d))
    }
    fn mul(self,x:Self)->Option<Self>{Self::normalized(i128::from(self.n)*i128::from(x.n),i128::from(self.d)*i128::from(x.d))}
    fn div(self,x:Self)->Option<Self>{Self::normalized(i128::from(self.n)*i128::from(x.d),i128::from(self.d)*i128::from(x.n))}
    fn neg(self)->Option<Self>{Some(Self{n:self.n.checked_neg()?,d:self.d})}
    fn cmp(self,x:Self)->core::cmp::Ordering{(i128::from(self.n)*i128::from(x.d)).cmp(&(i128::from(x.n)*i128::from(self.d)))}
}
#[derive(Clone,Copy)]
struct Value{ty:Ty,data:[Rat;16]}
impl Value{
    const EMPTY:Self=Self{ty:Ty::EMPTY,data:[Rat::ZERO;16]};
    fn new(ty:Ty)->Self{Self{ty,data:[Rat::ZERO;16]}}
    fn scalar(ty:Ty,x:Rat)->Self{let mut v=Self::new(ty);v.data[0]=x;v}
    fn boolean(b:bool)->Self{Self::scalar(Ty::scalar(BOOL),Rat::integer(b as i64))}
}
#[repr(C)]
#[derive(Clone,Copy)]
pub struct Classical{pub tag:u32,pub rows:u32,pub cols:u32,pub len:u32,pub num:[i64;16],pub den:[u64;16]}
const _:[();272]=[();core::mem::size_of::<Classical>()];
const LIT:u8=1;const VAR:u8=2;const NEG:u8=3;const NOT:u8=4;
const ADD:u8=5;const SUB:u8=6;const MUL:u8=7;const DIV:u8=8;const EQ:u8=9;const NE:u8=10;
const LT:u8=11;const LE:u8=12;const GT:u8=13;const GE:u8=14;const AND:u8=15;const OR:u8=16;
const MAKE_RAT:u8=17;const MAKE_VEC:u8=18;const MAKE_MAT:u8=19;const DOT:u8=20;const MATMUL:u8=21;
const TRANSPOSE:u8=22;const SCALE:u8=23;
const BIND:u8=1;const ASSIGN:u8=2;const IF:u8=3;const FOR:u8=4;
#[derive(Clone,Copy)]
struct Expr{kind:u8,ty:Ty,args:[u8;16],argc:u8,lit:i64}
impl Expr{const EMPTY:Self=Self{kind:0,ty:Ty::EMPTY,args:[NONE;16],argc:0,lit:0};}
#[derive(Clone,Copy)]
struct Stmt{kind:u8,slot:u8,expr:u8,body:u8,other:u8,start:u8,end:u8,next:u8}
impl Stmt{const EMPTY:Self=Self{kind:0,slot:NONE,expr:NONE,body:NONE,other:NONE,start:0,end:0,next:NONE};}
struct Program{exprs:[Expr;MAX_NODES],stmts:[Stmt;MAX_STMTS],body:u8,result:u8,returns:Ty}
#[derive(Clone,Copy)]
struct Binding<'a>{name:&'a[u8],ty:Ty,mutable:bool}
impl<'a> Binding<'a>{const EMPTY:Self=Self{name:b"",ty:Ty::EMPTY,mutable:false};}
struct Parser<'a>{src:&'a[u8],pos:usize,exprs:[Expr;MAX_NODES],stmts:[Stmt;MAX_STMTS],
    ne:usize,ns:usize,bindings:[Binding<'a>;MAX_BINDINGS],nb:usize}
fn alpha(b:u8)->bool{b.is_ascii_alphabetic()||b==b'_'}
fn reserved(s:&[u8])->bool{matches!(s,b"classical"|b"quantum"|b"fn"|b"let"|b"return"|b"if"|b"else"|b"for"|b"in"|
 b"int"|b"rat"|b"bool"|b"vec"|b"mat"|b"true"|b"false"|b"dot"|b"matmul"|b"transpose"|b"scale")}
impl<'a> Parser<'a>{
 fn new(src:&'a[u8])->Self{Self{src,pos:0,exprs:[Expr::EMPTY;MAX_NODES],stmts:[Stmt::EMPTY;MAX_STMTS],ne:0,ns:0,bindings:[Binding::EMPTY;MAX_BINDINGS],nb:0}}
 fn token(&mut self)->Option<&'a[u8]>{
    loop{
      while self.pos<self.src.len()&&self.src[self.pos].is_ascii_whitespace(){self.pos+=1}
      if self.src.get(self.pos..self.pos+2)==Some(b"//"){while self.pos<self.src.len()&&self.src[self.pos]!=b'\n'{self.pos+=1}}
      else{break}
    }
    let start=self.pos;if start==self.src.len(){return Some(b"")}
    let b=self.src[start];self.pos+=1;
    if alpha(b){while self.pos<self.src.len()&&(alpha(self.src[self.pos])||self.src[self.pos].is_ascii_digit()){self.pos+=1}}
    else if b.is_ascii_digit(){while self.pos<self.src.len()&&(self.src[self.pos].is_ascii_digit()||self.src[self.pos]==b'_'){self.pos+=1}}
    else if let Some(&c)=self.src.get(self.pos){
        if matches!((b,c),(b'-',b'>')|(b'.',b'.')|(b'=',b'=')|(b'!',b'=')|(b'<',b'=')|(b'>',b'=')|(b'&',b'&')|(b'|',b'|')){self.pos+=1;}
        else if !b"{}[]();=,:+-*/!<>".contains(&b){return None}
    }else if !b"{}[]();=,:+-*/!<>".contains(&b){return None}
    Some(&self.src[start..self.pos])
 }
 fn peek(&mut self)->Option<&'a[u8]>{let at=self.pos;let t=self.token();self.pos=at;t}
 fn take(&mut self,t:&[u8])->Option<()>{if self.token()?==t{Some(())}else{None}}
 fn accept(&mut self,t:&[u8])->Option<bool>{if self.peek()?==t{self.take(t)?;Some(true)}else{Some(false)}}
 fn name(&mut self)->Option<&'a[u8]>{let t=self.token()?;if t.is_empty()||t.len()>64||!alpha(t[0])||reserved(t){None}else{Some(t)}}
 fn number(t:&[u8])->Option<i64>{
    if t.is_empty()||t.len()>24||!t[0].is_ascii_digit(){return None}
    let mut x=0i64;let mut digit=false;
    for &b in t{if b==b'_'&&digit{digit=false}else if b.is_ascii_digit(){x=x.checked_mul(10)?.checked_add(i64::from(b-b'0'))?;digit=true}else{return None}}
    if digit{Some(x)}else{None}
 }
 fn integer(&mut self)->Option<i64>{Self::number(self.token()?)}
 fn dim(&mut self)->Option<u8>{let x=self.integer()?;if (1..=4).contains(&x){Some(x as u8)}else{None}}
 fn ty(&mut self)->Option<Ty>{Some(match self.token()?{
    b"int"=>Ty::scalar(INT),b"rat"=>Ty::scalar(RAT),b"bool"=>Ty::scalar(BOOL),
    b"vec"=>{self.take(b"[")?;let n=self.dim()?;self.take(b"]")?;Ty{tag:VEC,rows:1,cols:n}},
    b"mat"=>{self.take(b"[")?;let r=self.dim()?;self.take(b",")?;let c=self.dim()?;self.take(b"]")?;Ty{tag:MAT,rows:r,cols:c}},
    _=>return None})}
 fn bind(&mut self,name:&'a[u8],ty:Ty,mutable:bool)->Option<u8>{if self.nb>=MAX_BINDINGS||self.lookup(name).is_some(){return None}
    let i=self.nb;self.nb+=1;self.bindings[i]=Binding{name,ty,mutable};Some(i as u8)}
 fn lookup(&self,name:&[u8])->Option<u8>{self.bindings[..self.nb].iter().position(|b|b.name==name).map(|p|p as u8)}
 fn expr(&mut self,kind:u8,ty:Ty,args:&[u8],lit:i64)->Option<u8>{
    if self.ne==MAX_NODES||args.len()>16{return None}
    let i=self.ne;self.ne+=1;let mut e=Expr{kind,ty,argc:args.len() as u8,lit,args:[NONE;16]};e.args[..args.len()].copy_from_slice(args);self.exprs[i]=e;Some(i as u8)
 }
 fn node_type(&self,i:u8)->Ty{self.exprs[i as usize].ty}
 fn stmt(&mut self,s:Stmt)->Option<u8>{if self.ns==MAX_STMTS{return None}let i=self.ns;self.ns+=1;self.stmts[i]=s;Some(i as u8)}
 fn binary_type(&self,o:u8,a:Ty,b:Ty)->Option<Ty>{
    if matches!(o,AND|OR){return if a==Ty::scalar(BOOL)&&a==b{Some(a)}else{None}}
    if matches!(o,EQ|NE){return if a==b&&(a.numeric()||a.tag==BOOL){Some(Ty::scalar(BOOL))}else{None}}
    if matches!(o,LT|LE|GT|GE){return if a==b&&a.numeric(){Some(Ty::scalar(BOOL))}else{None}}
    if a!=b{return None}
    if a.numeric(){return Some(if o==DIV{Ty::scalar(RAT)}else{a})}
    if a.tensor()&&matches!(o,ADD|SUB){return Some(a)}
    None
 }
 fn bp(op:&[u8])->Option<(u8,u8)>{Some(match op{b"||"=>(OR,1),b"&&"=>(AND,2),b"=="=>(EQ,3),b"!="=>(NE,3),b"<"=>(LT,4),b"<="=>(LE,4),b">"=>(GT,4),b">="=>(GE,4),b"+"=>(ADD,5),b"-"=>(SUB,5),b"*"=>(MUL,6),b"/"=>(DIV,6),_=>return None})}
 fn parse_expr(&mut self,min:u8,depth:usize)->Option<u8>{
    if depth>MAX_DEPTH{return None}
    let mut a=self.primary(depth+1)?;
    loop{let Some((o,p))=Self::bp(self.peek()?)else{break};if p<min{break}
      self.token()?;let b=self.parse_expr(p+1,depth+1)?;let t=self.binary_type(o,self.node_type(a),self.node_type(b))?;a=self.expr(o,t,&[a,b],0)?;
    }Some(a)
 }
 fn args(&mut self,depth:usize,initial:&mut[u8;16])->Option<usize>{
    let mut n=0;if self.accept(b")")?{return Some(n)}
    loop{if n==16{return None}initial[n]=self.parse_expr(1,depth+1)?;n+=1;if self.accept(b")")?{break}self.take(b",")?;}
    Some(n)
 }
 fn call(&mut self,t:&[u8],depth:usize)->Option<u8>{
    self.take(b"(")?;let mut args=[NONE;16];let mut dims=(0,0);
    if t==b"mat"{dims=(self.dim()?,{self.take(b",")?;self.dim()?});self.take(b",")?;}
    let n=self.args(depth,&mut args)?;let a=&args[..n];
    let (kind,ty)=match t{
      b"rat" if n==2&&a.iter().all(|&x|self.node_type(x).tag==INT)=>(MAKE_RAT,Ty::scalar(RAT)),
      b"vec" if (1..=4).contains(&n)&&a.iter().all(|&x|self.node_type(x).numeric())=>(MAKE_VEC,Ty{tag:VEC,rows:1,cols:n as u8}),
      b"mat" if n==dims.0 as usize*dims.1 as usize&&a.iter().all(|&x|self.node_type(x).numeric())=>(MAKE_MAT,Ty{tag:MAT,rows:dims.0,cols:dims.1}),
      b"dot" if n==2=>{let x=self.node_type(a[0]);let y=self.node_type(a[1]);if x.tag!=VEC||x!=y{return None}(DOT,Ty::scalar(RAT))},
      b"matmul" if n==2=>{let x=self.node_type(a[0]);let y=self.node_type(a[1]);if x.tag!=MAT||y.tag!=MAT||x.cols!=y.rows{return None}(MATMUL,Ty{tag:MAT,rows:x.rows,cols:y.cols})},
      b"transpose" if n==1=>{let x=self.node_type(a[0]);if x.tag!=MAT{return None}(TRANSPOSE,Ty{tag:MAT,rows:x.cols,cols:x.rows})},
      b"scale" if n==2=>{let x=self.node_type(a[0]);let y=self.node_type(a[1]);if !x.numeric()||!y.tensor(){return None}(SCALE,y)},
      _=>return None,
    };
    self.expr(kind,ty,a,0)
 }
 fn primary(&mut self,depth:usize)->Option<u8>{
    if depth>MAX_DEPTH{return None}
    let t=self.token()?;
    match t{
       b"("=>{let x=self.parse_expr(1,depth+1)?;self.take(b")")?;Some(x)}
       b"-"|b"!"=>{let x=self.primary(depth+1)?;let ty=self.node_type(x);if t==b"-"&&!ty.numeric()||t==b"!"&&ty.tag!=BOOL{return None}self.expr(if t==b"-"{NEG}else{NOT},ty,&[x],0)}
       b"true"|b"false"=>self.expr(LIT,Ty::scalar(BOOL),&[],(t==b"true") as i64),
       b"rat"|b"vec"|b"mat"|b"dot"|b"matmul"|b"transpose"|b"scale"=>self.call(t,depth+1),
       _=>{if let Some(v)=Self::number(t){self.expr(LIT,Ty::scalar(INT),&[],v)}else{let slot=self.lookup(t)?;self.expr(VAR,self.bindings[slot as usize].ty,&[],i64::from(slot))}}
    }
 }
 fn block(&mut self,depth:usize)->Option<u8>{
    if depth>MAX_DEPTH{return None}
    let saved=self.nb;let mut first=NONE;let mut last=NONE;
    loop{
      let token=self.peek()?;if token==b"}"||token==b"return"||token.is_empty(){break}
      let mut s=Stmt::EMPTY;
      match token{
        b"let"=>{self.token()?;let name=self.name()?;self.take(b":")?;let ty=self.ty()?;self.take(b"=")?;let x=self.parse_expr(1,0)?;if self.node_type(x)!=ty{return None}self.take(b";")?;s.kind=BIND;s.slot=self.bind(name,ty,true)?;s.expr=x;}
        b"if"=>{self.token()?;let x=self.parse_expr(1,0)?;if self.node_type(x).tag!=BOOL{return None}self.take(b"{")?;let a=self.block(depth+1)?;self.take(b"}")?;let b=if self.accept(b"else")?{self.take(b"{")?;let y=self.block(depth+1)?;self.take(b"}")?;y}else{NONE};s.kind=IF;s.expr=x;s.body=a;s.other=b;}
        b"for"=>{self.token()?;let name=self.name()?;self.take(b"in")?;let lo=self.integer()?;self.take(b"..")?;let hi=self.integer()?;if lo<0||lo>=hi||hi>64{return None}self.take(b"{")?;let v=self.bind(name,Ty::scalar(INT),false)?;let a=self.block(depth+1)?;self.take(b"}")?;self.nb-=1;if a==NONE{return None}s.kind=FOR;s.slot=v;s.start=lo as u8;s.end=hi as u8;s.body=a;}
        _=>{let n=self.name()?;let slot=self.lookup(n)?;let b=self.bindings[slot as usize];if !b.mutable{return None}self.take(b"=")?;let x=self.parse_expr(1,0)?;if self.node_type(x)!=b.ty{return None}self.take(b";")?;s.kind=ASSIGN;s.slot=slot;s.expr=x;}
      }
      let i=self.stmt(s)?;if first==NONE{first=i}else{self.stmts[last as usize].next=i}last=i;
    }
    if depth!=0{self.nb=saved}Some(first)
 }
 fn parse(mut self)->Option<Program>{
    self.take(b"classical")?;self.take(b"fn")?;self.name()?;self.take(b"(")?;self.take(b")")?;self.take(b"->")?;let returns=self.ty()?;self.take(b"{")?;
    let body=self.block(0)?;self.take(b"return")?;let result=self.parse_expr(1,0)?;if self.node_type(result)!=returns{return None}
    self.take(b";")?;self.take(b"}")?;if !self.token()?.is_empty(){return None}
    Some(Program{exprs:self.exprs,stmts:self.stmts,body,result,returns})
 }
}
struct Eval<'a>{p:&'a Program,vars:[Value;MAX_BINDINGS],work:u32}
impl<'a> Eval<'a>{
 fn visit(&mut self)->Option<()>{self.work+=1;if self.work>MAX_WORK{None}else{Some(())}}
 fn expr(&mut self,idx:u8,depth:usize)->Option<Value>{
    if depth>MAX_DEPTH*2{return None}self.visit()?;let e=self.p.exprs[idx as usize];let args=&e.args[..e.argc as usize];
    match e.kind{
      LIT=>Some(Value::scalar(e.ty,Rat::integer(e.lit))),
      VAR=>{let v=self.vars[e.lit as usize];if v.ty!=e.ty{None}else{Some(v)}},
      NEG|NOT=>{let a=self.expr(args[0],depth+1)?;if e.kind==NEG{Some(Value::scalar(e.ty,a.data[0].neg()?))}else{Some(Value::boolean(a.data[0].n==0))}},
      MAKE_VEC|MAKE_MAT=>{let mut out=Value::new(e.ty);for(i,&k)in args.iter().enumerate(){out.data[i]=self.expr(k,depth+1)?.data[0]}Some(out)},
      TRANSPOSE=>{let a=self.expr(args[0],depth+1)?;let mut out=Value::new(e.ty);for i in 0..a.ty.rows as usize{for j in 0..a.ty.cols as usize{out.data[j*a.ty.rows as usize+i]=a.data[i*a.ty.cols as usize+j]}}Some(out)},
      _=>{
        let a=self.expr(args[0],depth+1)?;
        if e.kind==AND&&a.data[0].n==0{return Some(Value::boolean(false))}
        if e.kind==OR&&a.data[0].n!=0{return Some(Value::boolean(true))}
        let b=self.expr(args[1],depth+1)?;
        let x=a.data[0];let y=b.data[0];
        let mut out=Value::new(e.ty);
        match e.kind{
          MAKE_RAT=>out.data[0]=Rat::normalized(i128::from(x.n),i128::from(y.n))?,
          ADD|SUB=>for i in 0..e.ty.len(){
              out.data[i]=if e.ty.tag==INT{Rat::integer(if e.kind==ADD{a.data[i].n.checked_add(b.data[i].n)?}else{a.data[i].n.checked_sub(b.data[i].n)?})}
              else{a.data[i].add(b.data[i],e.kind==SUB)?}
          },
          MUL=>out.data[0]=if e.ty.tag==INT{Rat::integer(x.n.checked_mul(y.n)?)}else{x.mul(y)?},
          DIV=>out.data[0]=x.div(y)?,
          EQ|NE|LT|LE|GT|GE=>{let o=x.cmp(y);let yes=match e.kind{EQ=>o.is_eq(),NE=>!o.is_eq(),LT=>o.is_lt(),LE=>!o.is_gt(),GT=>o.is_gt(),GE=>!o.is_lt(),_=>false};out.data[0]=Rat::integer(yes as i64)},
          AND|OR=>out.data[0]=Rat::integer((y.n!=0) as i64),
          DOT=>{let mut sum=Rat::ZERO;for i in 0..a.ty.len(){sum=sum.add(a.data[i].mul(b.data[i])?,false)?}out.data[0]=sum},
          MATMUL=>{for i in 0..a.ty.rows as usize{for j in 0..b.ty.cols as usize{let mut sum=Rat::ZERO;for k in 0..a.ty.cols as usize{sum=sum.add(a.data[i*a.ty.cols as usize+k].mul(b.data[k*b.ty.cols as usize+j])?,false)?}out.data[i*b.ty.cols as usize+j]=sum}}},
          SCALE=>for i in 0..b.ty.len(){out.data[i]=x.mul(b.data[i])?},
          _=>return None,
        }Some(out)
      }
    }
 }
 fn block(&mut self,mut idx:u8,depth:usize)->Option<()>{
    if depth>MAX_DEPTH{return None}
    while idx!=NONE{self.visit()?;let s=self.p.stmts[idx as usize];
      match s.kind{
        BIND|ASSIGN=>{let v=self.expr(s.expr,0)?;self.vars[s.slot as usize]=v;}
        IF=>{let yes=self.expr(s.expr,0)?.data[0].n!=0;self.block(if yes{s.body}else{s.other},depth+1)?;}
        FOR=>for i in s.start..s.end{self.visit()?;self.vars[s.slot as usize]=Value::scalar(Ty::scalar(INT),Rat::integer(i64::from(i)));self.block(s.body,depth+1)?;},
        _=>return None,
      }idx=s.next;
    }Some(())
 }
}
pub fn evaluate(src:&[u8])->Option<Classical>{
    if src.is_empty()||src.len()>MAX_SOURCE||!src.is_ascii(){return None}
    let p=Parser::new(src).parse()?;let mut ev=Eval{p:&p,vars:[Value::EMPTY;MAX_BINDINGS],work:0};
    ev.block(p.body,0)?;let v=ev.expr(p.result,0)?;if v.ty!=p.returns{return None}
    let mut result=Classical{tag:u32::from(v.ty.tag),rows:u32::from(v.ty.rows),cols:u32::from(v.ty.cols),len:v.ty.len() as u32,num:[0;16],den:[0;16]};
    for i in 0..v.ty.len(){result.num[i]=v.data[i].n;result.den[i]=v.data[i].d}Some(result)
}
/// Kernel-owned readable source buffer and aligned writable output. No partial
/// writes on failure. Pointer validity belongs to the calling kernel wrapper.
#[no_mangle]
pub unsafe extern "C" fn nx_eval_classical(src:*const u8,len:u32,out:*mut Classical)->i32{
    if src.is_null()||out.is_null()||len==0||len as usize>MAX_SOURCE||(out as usize)%core::mem::align_of::<Classical>()!=0{return 1}
    let src=unsafe{core::slice::from_raw_parts(src,len as usize)};
    match evaluate(src){Some(result)=>{unsafe{core::ptr::write(out,result)}0},None=>2}
}
#[cfg(test)]
mod tests{
    use super::*;
    #[test]fn rational_loop(){let p=b"classical fn f()->rat { let a:rat=rat(0,1); for i in 0..4 { a=a+rat(i,2); } if a>rat(2,1) {a=a/rat(3,1);} return a; }";let v=evaluate(p).unwrap();assert_eq!((v.tag,v.num[0],v.den[0]),(2,1,1));}
    #[test]fn matrix(){let p=b"classical fn f()->mat[2,2]{let a:mat[2,2]=mat(2,2,1,2,3,4);return matmul(a,transpose(a));}";let v=evaluate(p).unwrap();assert_eq!(&v.num[..4],&[5,11,11,25]);}
    #[test]fn refusal_and_static_branch(){for p in [b"classical fn f()->int{return 9223372036854775807+1;}".as_slice(),b"classical fn f()->int{if false {let a:int=true;}return 1;}",b"classical fn f()->rat{return rat(1,0);}",b"classical fn f()->int{for i in 0..4{i=1;}return 1;}"]{assert!(evaluate(p).is_none());}assert!(evaluate(b"classical fn f()->bool{return false&&rat(1,0)==rat(0,1);}").is_some());}
}
