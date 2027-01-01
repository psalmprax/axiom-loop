// Build a conservative max-profile quotient of the actual weighted directed
// nonbacktracking graph. Every row of every class is enumerated and retained.
#include <algorithm>
#include <array>
#include <cstdint>
#include <deque>
#include <fstream>
#include <iostream>
#include <map>
#include <set>
#include <stdexcept>
#include <vector>
#include <utility>
using U=uint32_t;using L=uint64_t;
const U B0=0xfffffffeU,B1=0xffffffffU,S=1000000000;
void req(bool x,const char* s){if(!x)throw std::runtime_error(s);}
U read32(std::ifstream& f){U x;req(bool(f.read((char*)&x,4)),"read32");return x;}
L read64(std::ifstream& f){L x;req(bool(f.read((char*)&x,8)),"read64");return x;}
struct Point{int x,y,t;};
struct Edge{U a,b,w,num;};
struct Arc{U to,reverse,w,cls;};
using Profile=std::vector<std::pair<U,L>>;
// The partition distinguishes oriented spatial/temporal steps, distance to
// each boundary, and edge weight. Distances are computed from the actual graph.
using Key=std::array<int,9>;
struct Class{bool terminal;std::set<Profile> profiles;L initial=0,count=0;};
int main(int argc,char**argv){
try{
    req(argc==5,"usage quotient projection.bin weights.txt quotient.txt distance");
    std::ifstream in(argv[1],std::ios::binary),weights(argv[2]);req(bool(in)&&bool(weights),"input");
    U d=std::stoul(argv[4]);req(d>=3&&d%2,"distance");
    U nd=read32(in),phys=read32(in),all=read32(in);L ne=read64(in);
    req(nd>0&&ne>0&&ne<B0/2&&phys==L(2)*d*d-1&&all>=nd,"projection header");
    L census[6];for(auto& x:census)x=read64(in);
    req(census[3]==census[0]+3*census[1]+15*census[2],"census");
    std::vector<Point> pts(nd);for(auto& p:pts)p={int(read32(in)),int(read32(in)),int(read32(in))};
    std::vector<U> top(7500),coeff(7500);U num,w,v;
    while(weights>>num>>w>>v){req(num>0&&num<7500&&w>0&&v>0&&v<S&&!top[num],"weights");top[num]=v;coeff[num]=w;}
    std::vector<U> flags(nd,0),deg(nd,0);std::vector<Edge> edges;edges.reserve(ne);
    L last=0,sum=0;
    for(L i=0;i<ne;i++){
        L k=read64(in);U a=k>>32,b=U(k),p=read32(in);
        req((i==0||k>last)&&a<nd&&((a<b&&b<nd)||b>=B0)&&p<7500&&p&&top[p],"projection signature");
        last=k;sum+=p;
        if(b>=B0){U flag=b==B1?1:2;b=U(pts.size());pts.push_back(pts[a]);flags.push_back(flag);deg.push_back(0);}
        edges.push_back({a,b,top[p],p});++deg[a];++deg[b];
    }
    req(in.peek()==EOF&&sum==census[5],"projection sum");
    U n=U(pts.size());std::vector<U> offsets(n+1);std::vector<L> norm(n);
    for(U i=0;i<n;i++){
        req(deg[i]>0&&(flags[i]==0||deg[i]==1),"vertex degree");
        req(L(offsets[i])+deg[i]<B0,"arc offsets");offsets[i+1]=offsets[i]+deg[i];deg[i]=offsets[i];
    }
    std::vector<Arc> arcs(offsets[n]);for(auto e:edges){
        U i=deg[e.a]++,j=deg[e.b]++;arcs[i]={e.b,j,e.w,0};arcs[j]={e.a,i,e.w,0};
        norm[e.a]+=e.w;norm[e.b]+=e.w;
    }
    edges.clear();edges.shrink_to_fit();deg.clear();deg.shrink_to_fit();
    auto bfs=[&](U flag){
        std::vector<U> dist(n,B1);std::vector<U> queue;queue.reserve(n);
        for(U i=0;i<n;i++)if(flags[i]==flag){dist[i]=0;queue.push_back(i);}
        req(!queue.empty(),"terminal set");
        for(size_t k=0;k<queue.size();k++){U u=queue[k];for(U i=offsets[u];i<offsets[u+1];i++){
            U v=arcs[i].to;if(dist[v]==B1){dist[v]=dist[u]+1;queue.push_back(v);}
        }}
        req(queue.size()==n,"disconnected graph");return dist;
    };
    auto da=bfs(1),dz=bfs(2);U shortest=B1;for(U i=0;i<n;i++)if(flags[i]==1)shortest=std::min(shortest,dz[i]);
    req(shortest>=d&&shortest<B1,"logical witness distance");
    L r=0,first=0;std::map<Key,U> ids;std::vector<Class> classes;
    for(U u=0;u<n;u++)for(U i=offsets[u];i<offsets[u+1];i++){
        auto& e=arcs[i];U v=e.to;r=std::max(r,norm[v]-e.w);
        Key k={int(da[u]),int(dz[v]),int(dz[u]),int(da[v]),int(flags[u]),int(flags[v]),
            pts[v].x-pts[u].x,pts[v].y-pts[u].y,pts[v].t-pts[u].t};
        auto it=ids.find(k);U c;
        if(it==ids.end()){c=U(classes.size());ids.emplace(k,c);classes.push_back({flags[v]==2,{},0,0});}
        else c=it->second;
        e.cls=c;++classes[c].count;
        if(flags[u]==1){classes[c].initial+=e.w;first+=e.w;}
    }
    req(r>0&&r<S&&first>0,"row contraction");
    Profile tmp;L profiles=0;
    for(U u=0;u<n;u++)for(U i=offsets[u];i<offsets[u+1];i++){
        auto e=arcs[i];tmp.clear();L row=0;
        for(U j=offsets[e.to];j<offsets[e.to+1];j++)if(j!=e.reverse){tmp.push_back({arcs[j].cls,arcs[j].w});row+=arcs[j].w;}
        req(row<=r,"row weight");std::sort(tmp.begin(),tmp.end());
        Profile p;for(auto a:tmp){if(!p.empty()&&p.back().first==a.first)p.back().second+=a.second;else p.push_back(a);}
        if(classes[e.cls].profiles.insert(std::move(p)).second)++profiles;
    }
    std::ofstream out(argv[3]);req(bool(out),"output");
    out<<n<<" "<<ne<<" "<<nd<<" "<<phys<<" "<<shortest<<" "<<r<<" "<<first<<" "<<classes.size()<<" "<<profiles<<"\n";
    for(auto& c:classes){
        out<<c.terminal<<" "<<c.initial<<" "<<c.count<<" "<<c.profiles.size()<<"\n";
        for(auto& p:c.profiles){out<<p.size();for(auto [k,w]:p)out<<" "<<k<<" "<<w;out<<"\n";}
    }
    req(bool(out),"write quotient");
    std::cerr<<"actual graph: "<<n<<" vertices, "<<ne<<" edges; "<<classes.size()<<" classes, "<<profiles<<" distinct exact row profiles\n";
}catch(const std::exception&e){std::cerr<<e.what()<<"\n";return 1;}
}
