// Trained ranker for the list-program beam. Study code, outside every repository.
#include "base.hpp"
#include <atomic>
#include <chrono>
#include <cstring>
#include <fstream>
#include <map>
#include <memory>
#include <mutex>
#include <random>
#include <sstream>
#include <thread>
using Rng=std::mt19937_64;
constexpr int LEN=25, A=9, B=6;
constexpr int FE=3+10+10+A*3+B*3+4*9+22+5, FG=8, H=64;   // per-example inputs, whole-state inputs, hidden width
bool read(State&s){for(auto&r:s){if(!(std::cin>>r.n)||r.n<0||r.n>L)return false;for(int i=0;i<r.n;i++)if(!(std::cin>>r.x[i]))return false;}return true;}
double now(){return std::chrono::duration<double>(std::chrono::steady_clock::now().time_since_epoch()).count();}
float sl(double v){return float((v<0?-1:1)*std::log2(1+std::abs(v))/8);}

void example(const Row&a,const Row&b,float*f){
    float*p=f; std::fill(f,f+FE,0.f);
    *p++=a.n/9.f;*p++=b.n/9.f;*p++=(a.n-b.n)/9.f;
    p[std::min(a.n,9)]=1;p+=10;p[std::min(b.n,9)]=1;p+=10;
    for(int j=0;j<A;j++,p+=3)if(j<a.n){p[0]=sl(a.x[j]);p[1]=(a.x[j]&1)?1:-1;p[2]=a.x[j]>0?1:a.x[j]<0?-1:0;}
    for(int j=0;j<B;j++,p+=3)if(j<b.n){p[0]=sl(b.x[j]);p[1]=(b.x[j]&1)?1:-1;p[2]=b.x[j]>0?1:b.x[j]<0?-1:0;}
    for(int j=0;j<4;j++,p+=9)if(j<b.n){
        int y=b.x[j]; int at[3]={j,a.n-1-j,a.n-b.n+j};
        for(int k=0;k<3;k++)if(at[k]>=0&&at[k]<a.n){double x=a.x[at[k]];p[k]=x==y;p[3+k]=sl(std::abs(x-y));}
        for(int i=0;i<a.n;i++){if(a.x[i]==y)p[6]=1;if(std::abs((long)a.x[i])==std::abs((long)y))p[7]=1;if(a.x[i]&&y%a.x[i]==0)p[8]=1;}
    }
    for(const Row*r:{&a,&b}){
        int n=r->n;bool asc=1,desc=1,uniq=1,pos=1,neg=1,even=1,odd=1;long mx=-2e9,mn=2e9;double sum=0;
        for(int j=0;j<n;j++){long v=r->x[j];if(j){asc&=v>=r->x[j-1];desc&=v<=r->x[j-1];}
            for(int i=0;i<j;i++)uniq&=r->x[i]!=v;
            pos&=v>=0;neg&=v<=0;even&=v%2==0;odd&=v%2!=0;mx=std::max(mx,v);mn=std::min(mn,v);sum+=v;}
        if(n){p[0]=asc;p[1]=desc;p[2]=uniq;p[3]=pos;p[4]=neg;p[5]=even;p[6]=odd;p[7]=sl(mx);p[8]=sl(mn);p[9]=sl(sum);p[10]=1;}
        p+=11;
    }
    int m=0,all=1;for(int i=0;i<a.n&&m<b.n;i++)if(a.x[i]==b.x[m])m++;
    p[0]=m==b.n;p[1]=b.n?float(m)/b.n:1;
    p[2]=a.n>=b.n&&std::equal(b.x,b.x+b.n,a.x);p[3]=a.n>=b.n&&std::equal(b.x,b.x+b.n,a.x+a.n-b.n);
    for(int j=0;j<b.n;j++)all&=std::find(a.x,a.x+a.n,b.x[j])!=a.x+a.n;p[4]=all;p+=5;
    if(p-f!=FE)std::abort();
}
struct Input{float e[N][FE];float g[FG];};
void encode(const State&s,const State&goal,int d,Input&in){
    for(int i=0;i<N;i++)example(s[i],goal[i],in.e[i]);
    int hit=0;for(int i=0;i<N;i++)hit+=s[i].n==goal[i].n&&std::equal(s[i].x,s[i].x+s[i].n,goal[i].x);
    bool bad=false;
    for(int i=0;i<N;i++)for(int j=0;j<i;j++)
        if(s[i].n==s[j].n&&std::equal(s[i].x,s[i].x+s[i].n,s[j].x)&&!(goal[i].n==goal[j].n&&std::equal(goal[i].x,goal[i].x+goal[i].n,goal[j].x)))bad=true;
    float*g=in.g;g[0]=d/25.f;g[1]=std::min(4.,distance(s,goal,1,false));g[2]=std::min(4.,distance(s,goal,1,true));g[3]=hit/5.f;g[4]=bad;g[5]=1;g[6]=d<5;g[7]=d>18;
}
// example encoder (two layers) -> mean and max over the five examples -> two layers -> one number
struct Net{
    float a[FE][H],ab[H],b[H][H],bb[H],c[2*H+FG][H],cb[H],o[H];
    static constexpr int size(){return (FE*H+H+H*H+H+(2*H+FG)*H+H+H);}
    float*raw(){return &a[0][0];} const float*raw()const{return &a[0][0];}
};
static_assert(sizeof(Net)==Net::size()*sizeof(float));
struct Trace{float x[N][H],y[N][H];int arg[H];float m[2*H+FG],z[H];float out;};
void forward(const Net&w,const Input&in,Trace&t){
    float mean[H]={},mx[H];
    for(int i=0;i<N;i++){
        float*x=t.x[i],*y=t.y[i];std::memcpy(x,w.ab,sizeof(w.ab));std::memcpy(y,w.bb,sizeof(w.bb));
        for(int k=0;k<FE;k++){float v=in.e[i][k];if(v!=0)for(int h=0;h<H;h++)x[h]+=v*w.a[k][h];}
        for(int h=0;h<H;h++)x[h]=x[h]>0?x[h]:0;
        for(int k=0;k<H;k++){float v=x[k];if(v!=0)for(int h=0;h<H;h++)y[h]+=v*w.b[k][h];}
        for(int h=0;h<H;h++){y[h]=y[h]>0?y[h]:0;mean[h]+=y[h]/N;}
        if(!i){std::memcpy(mx,y,sizeof(mx));std::fill(t.arg,t.arg+H,0);}
        else for(int h=0;h<H;h++)if(y[h]>mx[h]){mx[h]=y[h];t.arg[h]=i;}
    }
    std::memcpy(t.m,mean,sizeof(mean));std::memcpy(t.m+H,mx,sizeof(mx));std::memcpy(t.m+2*H,in.g,sizeof(in.g));
    std::memcpy(t.z,w.cb,sizeof(w.cb));
    for(int k=0;k<2*H+FG;k++){float v=t.m[k];if(v!=0)for(int h=0;h<H;h++)t.z[h]+=v*w.c[k][h];}
    float s=0;for(int h=0;h<H;h++){t.z[h]=t.z[h]>0?t.z[h]:0;s+=t.z[h]*w.o[h];}
    t.out=s;
}
void backward(const Net&w,const Input&in,const Trace&t,float g,Net&G){
    float dz[H],dm[2*H],dy[H],dx[H];
    for(int h=0;h<H;h++){G.o[h]+=g*t.z[h];dz[h]=t.z[h]>0?g*w.o[h]:0;G.cb[h]+=dz[h];}
    for(int k=0;k<2*H+FG;k++){float v=t.m[k];if(v!=0)for(int h=0;h<H;h++)G.c[k][h]+=v*dz[h];}
    for(int k=0;k<2*H;k++){float s=0;for(int h=0;h<H;h++)s+=w.c[k][h]*dz[h];dm[k]=s;}
    for(int i=0;i<N;i++){
        for(int h=0;h<H;h++){float s=dm[h]/N+(t.arg[h]==i?dm[H+h]:0);dy[h]=t.y[i][h]>0?s:0;G.bb[h]+=dy[h];}
        for(int k=0;k<H;k++){float v=t.x[i][k];if(v!=0){float s=0;for(int h=0;h<H;h++){G.b[k][h]+=v*dy[h];s+=w.b[k][h]*dy[h];}dx[k]=s;}else dx[k]=0;}
        for(int h=0;h<H;h++)G.ab[h]+=dx[h];
        for(int k=0;k<FE;k++){float v=in.e[i][k];if(v!=0)for(int h=0;h<H;h++)G.a[k][h]+=v*dx[h];}
    }
}
struct Adam{
    std::vector<float>m,v;long t=0;std::mutex lock;
    Adam():m(Net::size()),v(Net::size()){}
    void step(Net&w,Net&g,float lr){
        std::lock_guard<std::mutex>l(lock);++t;float*W=w.raw(),*G=g.raw();
        double n=0;for(int i=0;i<Net::size();i++)n+=double(G[i])*G[i];n=std::sqrt(n);float c=n>1?1/n:1;
        float b1=1-std::pow(.9,t),b2=1-std::pow(.999,t);
        for(int i=0;i<Net::size();i++){float x=G[i]*c;m[i]=.9f*m[i]+.1f*x;v[i]=.999f*v[i]+.001f*x*x;W[i]-=lr*(m[i]/b1)/(std::sqrt(v[i]/b2)+1e-8f);G[i]=0;}
    }
};
struct Task{State in{},out{};std::vector<int>prog;std::vector<State>path;};
Row draw_row(Rng&r){Row a;a.n=6+r()%4;for(int i=0;i<a.n;i++)a.x[i]=int(r()%19)-9;return a;}
bool eq(const Row&a,const Row&b){return a.n==b.n&&std::equal(a.x,a.x+a.n,b.x);}
Task draw(Rng&r,int len){          // the project's own task distribution: uniform programs, same rejection rules
    for(;;){Task t;t.prog.resize(len);for(int&k:t.prog)k=r()%24;for(auto&a:t.in)a=draw_row(r);
        State s=t.in;bool ok=true;
        for(int k:t.prog){for(auto&a:s)ok=ok&&apply(a,k);if(!ok)break;t.path.push_back(s);}
        if(!ok)continue;int some=0,total=0,big=0,diff=0;
        for(int i=0;i<N;i++){some+=s[i].n>0;total+=s[i].n;for(int j=0;j<s[i].n;j++)big=std::max(big,std::abs(s[i].x[j]));bool nw=true;for(int j=0;j<i;j++)nw&=!eq(s[i],s[j]);diff+=nw;}
        if(some<4||total<6||diff<3||big>999||same(s,t.in))continue;
        t.out=s;return t;}
}
enum Score{HAND,HAND2,RANDOM,MODEL};
struct Cand{State s;int from;char op;float score;bool truth;};
struct Stat{int found=0;std::vector<std::string>all;long steps=0;int lost=0;double sec=0;};
struct Beam{
    State goal;std::map<std::pair<int,int>,std::string>affine;std::unordered_map<Key,std::pair<State,std::string>>inv;
    void setup(const State&g,int budget,bool tables,long&steps){
        goal=g;if(!tables)return;
        if(affine.empty()){affine[{1,0}]="";for(int d=0;d<9;d++){auto pr=affine;for(auto&it:pr){if(int(it.second.size())!=d)continue;auto[a,b]=it.first;for(int op:{2,3,4,5,7}){int m=op==4?2:op==5?3:op==7?-1:1;affine.emplace(std::make_pair(a*m,b*m+(op==2)-(op==3)),it.second+char('a'+op));}}}}
        inv.clear();Key k=fingerprint(goal);inv[k]={goal,""};std::vector<Key>layer{k};
        for(int i=0;i<6;i++){std::vector<Key>next;for(Key q:layer){auto base=inv.at(q);for(int op:{0,2,3,4,5,7,8,18,23}){if(steps>=budget)return;++steps;State p=base.first;if(!std::all_of(p.begin(),p.end(),[&](Row&r){return undo(r,op);}))continue;Key h=fingerprint(p);if(inv.emplace(h,std::make_pair(p,char('a'+op)+base.second)).second)next.push_back(h);}}layer.swap(next);}
    }
    const std::string*fit(const State&s)const{
        int64_t x0=0,y0=0,a=0,b=0;bool first=true;
        for(int i=0;i<N;i++){if(s[i].n!=goal[i].n)return nullptr;for(int j=0;j<s[i].n;j++){int64_t x=s[i].x[j],y=goal[i].x[j];if(first){first=false;x0=x;y0=y;continue;}
            if(!a){if(x==x0){if(y!=y0)return nullptr;continue;}if((y-y0)%(x-x0))return nullptr;a=(y-y0)/(x-x0);if(!a||std::abs(a)>19683)return nullptr;b=y-a*x;if(std::abs(b)>19683)return nullptr;}else if(a*x+b!=y)return nullptr;}}
        auto it=affine.find({int(a),int(b)});return it==affine.end()?nullptr:&it->second;
    }
};
// One beam. When `teach` is given, source states are always kept and each level is handed over for training.
template<class F>
Stat search(const Task&t,Beam&bm,const Net*w,Score kind,int width,long budget,int tablebudget,int cap,Rng&r,bool force,F teach){
    Stat st;double t0=now();bm.setup(t.out,tablebudget,cap>0,st.steps);
    struct Kept{State s;std::string path;};
    std::vector<Kept>beam{{t.in,""}};std::unordered_set<Key>seen{fingerprint(t.in)};
    Input in;Trace tr;std::unordered_set<Key>tk;for(auto&s:t.path)tk.insert(fingerprint(s));
    std::unordered_set<std::string> answers;
    for(int d=1;d<=LEN;d++){
        std::vector<Cand>next;next.reserve(beam.size()*24);std::unordered_set<Key>here;here.reserve(beam.size()*24);
        for(size_t i=0;i<beam.size();i++)for(int op=0;op<24;op++){
            if(st.steps>=budget)goto done;
            ++st.steps;State s=beam[i].s;bool ok=true;for(int k=0;k<N&&ok;k++)ok=apply(s[k],op)&&s[k].n>=bm.goal[k].n;if(!ok)continue;
            Key k=fingerprint(s);if(seen.count(k)||!here.insert(k).second)continue;
            if(cap>0){
                auto f=bm.inv.find(k);const std::string*tail=f!=bm.inv.end()&&same(f->second.first,s)?&f->second.second:bm.fit(s);
                if(tail&&d+int(tail->size())<=LEN){std::string p=beam[i].path+char('a'+op)+*tail;State q=t.in;bool good=true;for(char c:p)for(auto&a:q)good=good&&apply(a,c-'a');
                    if(good&&same(q,bm.goal)&&answers.insert(p).second){st.all.push_back(p);if(int(st.all.size())>=cap)goto done;}}
            }
            if(d==LEN)continue;
            next.push_back({s,int(i),char(op),0,tk.count(k)>0});
        }
        if(d==LEN||next.empty())break;
        for(auto&c:next){
            if(kind==HAND)c.score=-distance(c.s,bm.goal,d,false);else if(kind==HAND2)c.score=-distance(c.s,bm.goal,d,true);
            else if(kind==RANDOM)c.score=float(r()%(1<<24));
            else{encode(c.s,bm.goal,d,in);forward(*w,in,tr);c.score=tr.out;}
        }
        teach(d,next);
        std::vector<int>o(next.size());for(size_t i=0;i<o.size();i++)o[i]=int(i);
        size_t keep=std::min(o.size(),size_t(width));
        auto val=[&](int i){return next[i].score+(force&&next[i].truth?1e9f:0.f);};
        std::nth_element(o.begin(),o.begin()+(keep-1),o.end(),[&](int a,int b){float x=val(a),y=val(b);return x==y?a<b:x>y;});
        bool alive=false;std::vector<Kept>nb;nb.reserve(keep);
        for(size_t i=0;i<keep;i++){auto&c=next[o[i]];alive|=c.truth;seen.insert(fingerprint(c.s));nb.push_back({c.s,beam[c.from].path+char('a'+c.op)});}
        if(alive)st.lost=d;
        beam.swap(nb);
    }
    done:st.found=!st.all.empty();st.sec=now()-t0;return st;
}
Net load(const std::string&p){Net w;std::ifstream f(p,std::ios::binary);if(!f.read((char*)&w,sizeof(w))){std::cerr<<"bad weights\n";std::exit(2);}return w;}
void save(const Net&w,const std::string&p){std::ofstream(p,std::ios::binary).write((const char*)&w,sizeof(w));}
Net fresh(Rng&r){Net w;std::normal_distribution<float>g;float*p=w.raw();for(int i=0;i<Net::size();i++)p[i]=0;
    for(auto&q:w.a)for(float&x:q)x=g(r)*std::sqrt(2.f/50);for(auto&q:w.b)for(float&x:q)x=g(r)*std::sqrt(2.f/H);for(auto&q:w.c)for(float&x:q)x=g(r)*std::sqrt(2.f/(2*H));for(float&x:w.o)x=g(r)*.05f;return w;}

// Listwise loss: the source state against sampled rivals, half from all candidates and half from the current best.
void learn(const Net&w,Net&G,const std::vector<Cand>&next,const State&goal,int d,Rng&r,int nneg,double&loss,long&count,double&auc){
    std::vector<int>pos,neg;for(size_t i=0;i<next.size();i++)(next[i].truth?pos:neg).push_back(int(i));
    if(pos.empty()||neg.size()<8)return;
    std::vector<int>pick{pos[r()%pos.size()]};
    int hard=nneg/2;std::vector<int>top=neg;size_t k=std::min(top.size(),size_t(top.size()/8+hard));
    std::nth_element(top.begin(),top.begin()+(k-1),top.end(),[&](int a,int b){return next[a].score>next[b].score;});
    for(int i=0;i<hard;i++)pick.push_back(top[r()%k]);
    for(int i=hard;i<nneg;i++)pick.push_back(neg[r()%neg.size()]);
    static thread_local std::vector<Input>in;static thread_local std::vector<Trace>tr;in.resize(pick.size());tr.resize(pick.size());
    double mx=-1e30;for(size_t i=0;i<pick.size();i++){encode(next[pick[i]].s,goal,d,in[i]);forward(w,in[i],tr[i]);mx=std::max(mx,double(tr[i].out));}
    double z=0;for(auto&t:tr)z+=std::exp(t.out-mx);
    loss-=tr[0].out-mx-std::log(z);++count;int beat=0;for(size_t i=hard+1;i<tr.size();i++)beat+=tr[i].out>=tr[0].out;auc+=1-double(beat)/(nneg-hard);
    for(size_t i=0;i<pick.size();i++)backward(w,in[i],tr[i],float(std::exp(tr[i].out-mx)/z-(i==0))/20,G);
}

// Group-relative policy gradient. The policy picks one of the next states by softmax of the same score the beam uses.
// Reward 1 only if the finished program matches the five visible AND sixteen fresh hidden examples.
// Curriculum: start part of the way along a 25-step program, further back as the success rate allows.
struct RL{std::atomic<int>left{3};std::mutex mu;double wins=0,tries=0;long groups=0,used=0,hack=0,fits=0;};
void reinforce(const Net&w,Net&G,Beam&bm,Rng&r,RL&rl,int K,float temp){
    Task t=draw(r,LEN);int left=1+r()%std::max(1,int(rl.left));if(r()%2)left=rl.left;int at=LEN-left;
    State start=at?t.path[at-1]:t.in;long dummy=0;bm.setup(t.out,1500,true,dummy);
    if(same(start,t.out))return;
    std::vector<Row>hx,hy;while(hx.size()<16){Row a=draw_row(r);Row b=a;bool ok=true;for(int k=0;k<at&&ok;k++)ok=apply(b,t.prog[k]);Row q=b;for(int k=at;k<LEN&&ok;k++)ok=apply(q,t.prog[k]);if(ok){hx.push_back(b);hy.push_back(q);}else if(r()%50==0)return;}
    struct Step{std::vector<Input>in;std::vector<Trace>tr;std::vector<float>p;int pick;};
    std::vector<std::vector<Step>>roll(K);std::vector<float>R(K,0.f);int fits=0,hack=0;
    std::unordered_map<Key,std::shared_ptr<Step>>memo;
    for(int k=0;k<K;k++){State s=start;std::string p;
        for(int d=at+1;d<=LEN;d++){
            std::vector<State>ch;std::vector<int>op;std::unordered_set<Key>u{fingerprint(s)};bool won=false;std::string tail;
            for(int o=0;o<24;o++){State q=s;bool ok=true;for(int i=0;i<N&&ok;i++)ok=apply(q[i],o)&&q[i].n>=t.out[i].n;if(!ok||!u.insert(fingerprint(q)).second)continue;ch.push_back(q);op.push_back(o);}
            if(ch.empty())break;
            Key id=fingerprint(s)^(std::uint64_t(d)*0x9E3779B97F4A7C15ull);auto&m=memo[id];
            if(!m){m=std::make_shared<Step>();m->in.resize(ch.size());m->tr.resize(ch.size());m->p.resize(ch.size());float mx=-1e30f,z=0;
                for(size_t i=0;i<ch.size();i++){encode(ch[i],t.out,d,m->in[i]);forward(w,m->in[i],m->tr[i]);mx=std::max(mx,m->tr[i].out);}
                for(size_t i=0;i<ch.size();i++)z+=m->p[i]=std::exp((m->tr[i].out-mx)/temp);for(float&x:m->p)x/=z;}
            float u01=float(r()%(1<<24))/(1<<24);int pick=0;while(pick+1<int(ch.size())&&(u01-=m->p[pick])>0)++pick;
            Step st=*m;st.pick=pick;roll[k].push_back(std::move(st));
            s=ch[pick];p+=char('a'+op[pick]);
            auto f=bm.inv.find(fingerprint(s));const std::string*e=f!=bm.inv.end()&&same(f->second.first,s)?&f->second.second:bm.fit(s);
            if(e&&d+int(e->size())<=LEN){tail=p+*e;State q=start;bool ok=true;for(char c:tail)for(auto&a:q)ok=ok&&apply(a,c-'a');won=ok&&same(q,t.out);}
            if(won){++fits;bool ok=true;for(size_t i=0;i<hx.size()&&ok;i++){Row a=hx[i];for(char c:tail)ok=ok&&apply(a,c-'a');ok=ok&&eq(a,hy[i]);}R[k]=ok;hack+=!ok;break;}
        }
    }
    double mean=0;for(float x:R)mean+=x/K;double sd=std::sqrt(std::max(0.,mean*(1-mean)));
    {std::lock_guard<std::mutex>l(rl.mu);++rl.groups;rl.fits+=fits;rl.hack+=hack;if(left==rl.left){rl.wins+=mean>0;rl.tries++;if(rl.tries>=200){if(rl.wins/rl.tries>.6&&rl.left<LEN)++rl.left;rl.wins=rl.tries=0;}}if(sd>0)++rl.used;}
    if(sd<=0)return;
    for(int k=0;k<K;k++){float adv=float((R[k]-mean)/(sd+1e-3))/K;for(auto&st:roll[k])for(size_t i=0;i<st.p.size();i++){float g=adv*(st.p[i]-(int(i)==st.pick))/temp;if(std::abs(g)>1e-5f)backward(w,st.in[i],st.tr[i],g,G);}}
}
int main(int c,char**v){
    std::string mode=c>1?v[1]:"";
    std::map<std::string,std::string>o;for(int i=2;i+1<c;i+=2)o[v[i]]=v[i+1];
    auto num=[&](const char*k,double d){return o.count(k)?std::stod(o[k]):d;};
    int threads=int(num("threads",2));
    if(mode=="check"){                 // analytic against numerical gradients
        Rng r(3);Net w=fresh(r);Task t=draw(r,LEN);Input in;encode(t.path[4],t.out,5,in);Trace tr;forward(w,in,tr);auto G=std::make_unique<Net>();std::fill(G->raw(),G->raw()+Net::size(),0.f);backward(w,in,tr,1,*G);
        double worst=0,big=0;for(int q=0;q<3000;q++){int i=r()%Net::size();float old=w.raw()[i],e=2e-3f;w.raw()[i]=old+e;forward(w,in,tr);double a=tr.out;w.raw()[i]=old-e;forward(w,in,tr);double b=tr.out;w.raw()[i]=old;double g=(a-b)/(2*e);worst=std::max(worst,std::abs(g-G->raw()[i]));big=std::max(big,std::abs(g));}
        std::printf("largest gap %.2g, largest gradient %.2g\n",worst,big);
    }else if(mode=="train"){
        // pre: rivals come from hand-scored and random beams.  post: rivals come from the model's own beams.
        Rng r0(long(num("seed",1)));Net w=o.count("init")?load(o["init"]):fresh(r0);Adam opt;
        double secs=num("seconds",60),lr=num("lr",1e-3),t0=now();bool post=o["stage"]!="pre",dorl=o["stage"]=="rl";RL rl;rl.left=int(num("left",3));
        std::atomic<long>tasks{0},cnt{0};std::mutex mu;double L=0,U=0;long C=0;double last=t0;
        auto work=[&](int id){Rng r(long(num("seed",1))*7919+id+1);Beam bm;auto G=std::make_unique<Net>();std::fill(G->raw(),G->raw()+Net::size(),0.f);
            while(now()-t0<secs){double loss=0,auc=0;long n=0;
                if(dorl){Net view=w;for(int q=0;q<2;q++)reinforce(view,*G,bm,r,rl,32,float(num("temp",1)));float*q=G->raw();double n=0;for(int i=0;i<Net::size();i++)n+=double(q[i])*q[i];n=std::sqrt(n);float cap=float(num("rlnorm",.3));if(n>cap)for(int i=0;i<Net::size();i++)q[i]*=cap/n;}
                auto keepG=std::make_unique<Net>(*G);if(dorl)std::fill(G->raw(),G->raw()+Net::size(),0.f);
                Task t=draw(r,LEN);int width=24<<(r()%4);
                Score k=post?(r()%8?MODEL:HAND):(r()%2?RANDOM:r()%2?HAND:HAND2);
                Net view=w;
                search(t,bm,&view,k,width,1e9,0,0,r,true,[&](int d,const std::vector<Cand>&next){for(int q=0;q<3;q++)learn(view,*G,next,bm.goal,d,r,48,loss,n,auc);});
                if(dorl){float*q=G->raw();double n=0;for(int i=0;i<Net::size();i++)n+=double(q[i])*q[i];n=std::sqrt(n);float c=n>.7?.7f/n:1;for(int i=0;i<Net::size();i++)q[i]=q[i]*c+keepG->raw()[i];}
                double p=(now()-t0)/secs;opt.step(w,*G,float(lr*(p<.02?p/.02:.5*(1+std::cos(3.14159*p))+.02)));
                ++tasks;std::lock_guard<std::mutex>l(mu);L+=loss;U+=auc;C+=n;
                if(now()-last>secs/12){last=now();std::printf("%5.0fs tasks %ld loss %.3f better than random rivals %.3f\n",last-t0,long(tasks),L/C,U/C);if(dorl)std::printf("      RL: groups %ld, with a mix of success and failure %ld, steps left in the curriculum %d, fits the examples %ld of which wrong on hidden %ld\n",rl.groups,rl.used,int(rl.left),rl.fits,rl.hack);std::fflush(stdout);L=U=0;C=0;}
            }};
        std::vector<std::thread>th;for(int i=0;i<threads;i++)th.emplace_back(work,i);for(auto&t:th)t.join();
        save(w,o["out"]);std::printf("saved after %ld tasks, %d numbers in the model\n",long(tasks),Net::size());
    }else if(mode=="solve"){
        // tasks on standard input: five inputs, five outputs, then the source program (only used to report where it was lost)
        std::vector<Task>ts;int n;std::cin>>n;for(int i=0;i<n;i++){Task t;if(!read(t.in)||!read(t.out))return 2;int k;std::cin>>k;t.prog.resize(k);State s=t.in;for(int&q:t.prog){std::cin>>q;for(auto&a:s)apply(a,q);t.path.push_back(s);}if(!same(s,t.out))return 3;ts.push_back(t);}
        std::string kd=o["score"];Score k=kd=="hand"?HAND:kd=="hand2"?HAND2:kd=="random"?RANDOM:MODEL;Net w{};if(k==MODEL)w=load(o["net"]);
        std::vector<Stat>out(n);std::atomic<int>at{0};
        auto work=[&](){Beam bm;for(int i;(i=at++)<n;){Rng r(1000+i);out[i]=search(ts[i],bm,&w,k,int(num("width",512)),long(num("budget",600000)),int(num("tables",120000)),int(num("cap",1)),r,num("force",0)>0,[](int,const std::vector<Cand>&){});}};
        std::vector<std::thread>th;for(int i=0;i<threads;i++)th.emplace_back(work);for(auto&t:th)t.join();
        for(auto&s:out){std::cout<<s.steps<<' '<<s.sec<<' '<<s.lost<<' '<<s.all.size();for(auto&p:s.all)std::cout<<' '<<p;std::cout<<'\n';}
    }else return 2;
}
