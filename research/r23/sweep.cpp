// Fixed-layout graph elimination. Compile as a C++17 shared library.
#include <algorithm>
#include <array>
#include <cstdint>
#include <tuple>
#include <vector>
using namespace std;
using U=uint64_t;
using M=array<U,64>;
using G=vector<int>;
static U bit(int i){return U(1)<<i;}
static int first(U x){return __builtin_ctzll(x);}
static int flip(int op){return (op%64)*64+op/64;}
struct Tree {
    int q[64], parent[64], size=1;
    Tree(const M& adj,U live,int root,bool reverse){
        q[0]=root;
        live^=bit(root);
        for(int i=0;i<size;i++){
            U neighbors=adj[q[i]]&live;
            while(neighbors){
                int j=reverse?63-__builtin_clzll(neighbors):first(neighbors);
                q[size++]=j;
                parent[j]=q[i];
                neighbors^=bit(j);
                live^=bit(j);
            }
        }
    }
};
static void clear_axis(M& m,const Tree& t,bool col,bool sweep,G& out){
    int root=t.q[0];
    auto occupied=[&](int i){return col?(m[root]&bit(i)):(m[i]&bit(root));};
    auto add=[&](int a,int b){
        if(col){
            for(int j=0;j<t.size;j++){
                U& row=m[t.q[j]];
                if(row&bit(a))row^=bit(b);
            }
            out.push_back(64*b+a);
        }else{
            m[b]^=m[a];
            out.push_back(64*a+b);
        }
    };
    for(int k=t.size-1;k>0;k--){
        int v=t.q[k],p=t.parent[v];
        if(!occupied(v))continue;
        if(!occupied(p))add(v,p);
        if(sweep)add(p,v);
    }
    if(!sweep)for(int k=t.size-1;k>0;k--){
        int v=t.q[k];
        if(occupied(v))add(t.parent[v],v);
    }
}
static int depth(const G& g){
    int d[64]={},peak=0;
    for(int x:g){
        int a=x/64,b=x%64;
        d[a]=d[b]=max(d[a],d[b])+1;
        peak=max(peak,d[a]);
    }
    return peak;
}
static G solve(M m,const M& adj,U live,int mode){
    G left,right;
    while(live&(live-1)){
        tuple<int,int,int> best{100000,0,0};
        M chosen{};
        G l,r;
        for(U opts=live;opts;opts&=opts-1){
            int i=first(opts);
            U rest=live^bit(i);
            if(Tree(adj,rest,first(rest),false).size!=__builtin_popcountll(rest))continue;
            Tree normal(adj,live,i,false);
            for(int rev=0;rev<2;rev++){
                Tree tree(adj,live,i,rev);
                if(rev&&mode==0){
                    bool same=true;
                    for(int j=1;j<tree.size;j++){
                        int v=tree.q[j];
                        if(tree.parent[v]!=normal.parent[v])same=false;
                    }
                    if(same)continue;
                }
                M work=m;
                G a,b;
                clear_axis(work,tree,false,mode!=0,a);
                clear_axis(work,tree,true,mode!=0,b);
                int weight=0;
                for(int j=0;j<tree.size;j++)weight+=__builtin_popcountll(work[tree.q[j]]);
                int cost=int(a.size()+b.size());
                if(mode==2)cost=depth(a)+depth(b);
                if(mode==3)cost=i;
                if(mode==4)cost=64-i;
                auto score=make_tuple(cost,weight,i);
                if(score<best){best=score;chosen=work;l=move(a);r=move(b);}
                if(mode==3)break;
            }
            if(mode==3)break;
        }
        live^=bit(get<2>(best));
        m=chosen;
        left.insert(left.end(),l.begin(),l.end());
        right.insert(right.end(),r.begin(),r.end());
    }
    right.insert(right.end(),left.rbegin(),left.rend());
    return right;
}
// Caller supplies n adjacency masks, n matrix rows and capacity output slots.
extern "C" int route(int n,const U* links,const U* target,int* output,int capacity,int depth_first) try {
    if(n<2||n>64||!links||!target||!output||capacity<0)return -1;
    U live=~U(0)>>(64-n);
    M adj{},original{},inverse{},id{};
    for(int i=0;i<n;i++){
        adj[i]=links[i];
        if((adj[i]&(~live|bit(i)))||(target[i]&~live))return -1;
        original[i]=target[i];
        inverse[i]=id[i]=bit(i);
    }
    for(int i=0;i<n;i++)for(int j=0;j<n;j++)
        if(bool(adj[i]&bit(j))!=bool(adj[j]&bit(i)))return -1;
    if(Tree(adj,live,0,false).size!=n)return -1;
    M tmp=original;
    for(int i=0;i<n;i++){
        int j=i;
        while(j<n&&!(tmp[j]&bit(i)))j++;
        if(j==n)return -1;
        swap(tmp[i],tmp[j]);swap(inverse[i],inverse[j]);
        for(int k=0;k<n;k++)if(k!=i&&(tmp[k]&bit(i))){
            tmp[k]^=tmp[i];inverse[k]^=inverse[i];
        }
    }
    G best;
    pair<int,int> score{100000,100000};
    for(int form=0;form<4;form++){
        M m=(form&1)?inverse:original;
        if(form&2){
            M tr{};
            for(int i=0;i<n;i++)for(U bits=m[i];bits;bits&=bits-1)tr[first(bits)]|=bit(i);
            m=tr;
        }
        for(int mode=0;mode<5;mode++){
            G g=solve(m,adj,live,mode);
            if(form&2)for(int& x:g)x=flip(x);
            if(form==1||form==2)reverse(g.begin(),g.end());
            auto s=make_pair(int(g.size()),depth(g));
            if(depth_first)swap(s.first,s.second);
            if(s<score){score=s;best=move(g);}
        }
    }
    M check=id;
    for(int x:best){
        if(!(adj[x/64]&bit(x%64)))return -2;
        check[x%64]^=check[x/64];
    }
    if(check!=original||int(best.size())>capacity)return -2;
    copy(best.begin(),best.end(),output);
    return int(best.size());
}catch(...){return -3;}
