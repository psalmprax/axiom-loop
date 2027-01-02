// Build with g++ -O3 -std=c++17 -fPIC -shared native.cpp -o libcx.so
#include <algorithm>
#include <array>
#include <cstdint>
#include <vector>
using Row=uint64_t;
using Matrix=std::array<Row,64>;
using Gates=std::vector<uint16_t>;
static Row bit(int i){return Row(1)<<i;}
static void append(Gates& g,int a,int b){
    int op=a*64+b;
    for(size_t j=g.size();j;--j){
        int prev=g[j-1];
        if(prev==op){g.erase(g.begin()+j-1);return;}
        if(prev/64==b || prev%64==a)break;
    }
    g.push_back(op);
}
static Gates eliminate(Matrix m,int n,const uint8_t* order){
    Row done=0;
    Gates out;
    auto add=[&](int a,int b){m[b]^=m[a];out.push_back(a*64+b);};
    for(int p=0;p<n;p++){
        int i=order[p], count=0, others[64], src=-1, cost=65;
        for(int k=0;k<n;k++){
            int j=order[k];
            if(j==i || !(m[j]&bit(i)))continue;
            others[count++]=j;
            if(k>=p){
                int w=__builtin_popcountll(m[i]^m[j]);
                if(w<cost || (w==cost && j<src)){cost=w;src=j;}
            }
        }
        if(!(m[i]&bit(i))){
            if(src<0)return {};
            add(src,i);
        }
        while(count){
            int j=others[--count], s=i, w=__builtin_popcountll(m[j]^m[i]);
            for(int k=0;k<count;k++){
                int a=others[k];
                if(done&bit(a))continue;
                int v=__builtin_popcountll(m[j]^m[a]);
                if(v<w){w=v;s=a;}
            }
            add(s,j);
        }
        done|=bit(i);
    }
    return out;
}
// Input and output encode control*64+target. Caller owns buffers.
extern "C" int synth(int n,const uint16_t* in,int len,const uint8_t* orders,
                     int trials,uint16_t* result) try {
    if(n<2 || n>64 || len<0 || trials<1 || trials>64 || !orders ||
       (len && (!in || !result)))return -1;
    for(int t=0;t<2*trials;t++){
        Row seen=0;
        for(int i=0;i<n;i++){
            int j=orders[t*n+i];
            if(j>=n || (seen&bit(j)))return -1;
            seen|=bit(j);
        }
    }
    Matrix id{};
    for(int i=0;i<n;i++)id[i]=bit(i);
    Matrix target=id,inv=id;
    Gates best;
    for(int k=0;k<len;k++){
        int a=in[k]/64,b=in[k]%64;
        if(a>=n || b>=n || a==b)return -1;
        target[b]^=target[a];
        append(best,a,b);
    }
    for(int k=len;k>0;){
        int op=in[--k];
        inv[op%64]^=inv[op/64];
    }
    for(int mode=0;mode<4;mode++){
        Matrix m=mode>=2?inv:target;
        if(mode&1){
            Matrix tr{};
            for(int i=0;i<n;i++)for(int j=0;j<n;j++)
                if(m[i]&bit(j))tr[j]|=bit(i);
            m=tr;
        }
        for(int t=0;t<trials;t++){
            auto g=eliminate(m,n,orders+((mode%2)*trials+t)*n);
            if(g.empty() && target!=id)return -2;
            if(mode==0 || mode==3)std::reverse(g.begin(),g.end());
            Gates candidate;
            for(int op:g){
                int a=op/64,b=op%64;
                if(mode&1)std::swap(a,b);
                append(candidate,a,b);
            }
            if(candidate.size()<best.size())best.swap(candidate);
        }
    }
    Matrix check=id;
    for(int op:best)check[op%64]^=check[op/64];
    if(check!=target)return -2;
    std::copy(best.begin(),best.end(),result);
    return int(best.size());
}catch(...){return -3;}
