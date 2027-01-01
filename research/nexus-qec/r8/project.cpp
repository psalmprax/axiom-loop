// Exact sparse projection of the native flattened Stim circuit.
// No floating-point probabilities, no simulator sampling.
#include <algorithm>
#include <array>
#include <charconv>
#include <cstdint>
#include <fstream>
#include <iostream>
#include <limits>
#include <map>
#include <set>
#include <stdexcept>
#include <string>
#include <unordered_map>
#include <vector>
using U=uint32_t;using L=uint64_t;
const U B0=0xfffffffeU,B1=0xffffffffU;
void req(bool x,const char* s){if(!x)throw std::runtime_error(s);}
struct Sig{
    std::array<int32_t,8> a{};uint8_t n=0;
    void append(int32_t v){req(n<a.size(),"signature capacity");a[n++]=v;}
    bool empty()const{return n==0;}
};
Sig sx(const Sig& a,const Sig& b){
    Sig c;U i=0,j=0;
    while(i<a.n||j<b.n){
        if(i==a.n)c.append(b.a[j++]);
        else if(j==b.n)c.append(a.a[i++]);
        else if(a.a[i]==b.a[j]){++i;++j;}
        else if(a.a[i]<b.a[j])c.append(a.a[i++]);
        else c.append(b.a[j++]);
    }return c;
}
struct Point{int x,y,t;};
enum Kind{R,RX,H,CX,M,MX,MR,MRX,XE,ZE,D1,D2};
struct Op{Kind kind;U begin,end;};
L key(U a,U b){return (L(a)<<32)|b;}
int read_int(const char*& p,const char* end){
    while(p<end&&(*p==' '||*p==','))++p;
    int x;auto r=std::from_chars(p,end,x);
    req(r.ec==std::errc(),"integer parse");p=r.ptr;return x;
}
void put32(std::ofstream& f,U v){f.write((char*)&v,4);}
void put64(std::ofstream& f,L v){f.write((char*)&v,8);}
int main(int argc,char**argv){
try{
    req(argc==3,"usage project input.stim output.bin");
    std::ifstream in(argv[1]);req(bool(in),"input");
    std::vector<Op> ops;std::vector<U> targets;std::vector<Sig> rec;
    std::vector<Point> pts;std::set<std::pair<int,int>> xy;
    U maxq=0,active=0,all_det=0,meas=0,obs=0;std::string line;
    std::map<std::string,Kind> kinds={{"R",R},{"RX",RX},{"H",H},{"CX",CX},{"M",M},{"MX",MX},{"MR",MR},{"MRX",MRX},{"X_ERROR(0.001)",XE},{"Z_ERROR(0.001)",ZE},{"DEPOLARIZE1(0.001)",D1},{"DEPOLARIZE2(0.001)",D2}};
    while(std::getline(in,line)){
        const char* p=line.data(),*end=p+line.size();
        if(line.empty()||line=="TICK")continue;
        if(line.rfind("QUBIT_COORDS(",0)==0){
            auto pos=line.find(')');req(pos!=std::string::npos,"qubit coords");
            p+=pos+1;int q=read_int(p,end);req(q>=0,"qubit");maxq=std::max(maxq,U(q));++active;continue;
        }
        if(line.rfind("DETECTOR(",0)==0||line.rfind("OBSERVABLE_INCLUDE(",0)==0){
            bool det=line[0]=='D';int id=-1;bool keep=true;
            auto pos=line.find(')');req(pos!=std::string::npos,"record syntax");
            if(det){
                p+=9;int x=read_int(p,end),y=read_int(p,end),t=read_int(p,end);
                req(*p==')'&&t>=0,"detector coordinates");++all_det;
                if(t==0)xy.emplace(x,y);
                keep=xy.count({x,y})>0;
                if(keep){req(pts.size()<0x7ffffff0,"detector count");id=int(pts.size());pts.push_back({x,y,t});}
            }else{req(line.substr(0,pos+1)=="OBSERVABLE_INCLUDE(0)","only one observable");++obs;}
            p=line.data()+pos+1;
            while(p<end){
                while(p<end&&*p==' ')++p;
                if(p==end)break;
                req(end-p>=6&&std::string(p,p+4)=="rec[","record target");p+=4;
                int off=read_int(p,end);req(off<0&&-int64_t(off)<=meas&&*p==']',"record index");++p;
                if(keep)rec[meas+off].append(id);
            }continue;
        }
        auto pos=line.find(' ');req(pos!=std::string::npos,"gate syntax");
        auto it=kinds.find(line.substr(0,pos));req(it!=kinds.end(),"unsupported gate/noise");
        Kind kind=it->second;req(targets.size()<B0,"target count");
        U start=U(targets.size());p+=pos;
        while(p<end){int v=read_int(p,end);req(v>=0&&U(v)<=maxq,"qubit target");targets.push_back(U(v));}
        req(targets.size()<B0&&targets.size()>start,"target count");
        U n=U(targets.size())-start;
        if(kind==CX||kind==D2)req(n%2==0,"pair count");
        if(kind==M||kind==MX||kind==MR||kind==MRX){req(L(meas)+n<B0,"measure count");meas+=n;rec.resize(meas);}
        ops.push_back({kind,start,U(targets.size())});
    }
    req(obs==1&&pts.size()>0&&active>0,"circuit contract");
    for(auto& s:rec){
        std::sort(s.a.begin(),s.a.begin()+s.n);
        for(U j=1;j<s.n;j++)req(s.a[j-1]!=s.a[j],"duplicate record");
    }
    U n=U(pts.size());std::vector<Sig> xs(maxq+1),zs(maxq+1);std::unordered_map<L,U> q;
    q.reserve(size_t(n)*7);L counts[3]{},zeros=0,alts=0,weight=0;
    auto reg=[&](const Sig& s,U w){
        ++alts;if(s.empty()){++zeros;return;}
        bool l=s.a[0]==-1;U first=l?1:0;U len=s.n-first;
        req(len==1||(!l&&len==2),"nongraphlike projection");
        U a=U(s.a[first]),b=len==2?U(s.a[first+1]):(l?B1:B0);
        req(a<n&&(b>=B0||(a<b&&b<n)),"edge signature");
        U& v=q[key(a,b)];req(v+w<7500,"probability domain");v+=w;weight+=w;
    };
    for(auto oi=ops.rbegin();oi!=ops.rend();++oi){
        const auto o=*oi;U nn=o.end-o.begin;
        if(o.kind==M||o.kind==MX||o.kind==MR||o.kind==MRX){
            req(meas>=nn,"record replay");meas-=nn;
            for(U j=0;j<nn;j++){
                U v=targets[o.begin+j];if(o.kind==M||o.kind==MR){xs[v]=rec[meas+j];zs[v]={};}
                else{zs[v]=rec[meas+j];xs[v]={};}
            }
        }else if(o.kind==R||o.kind==RX){
            for(U j=o.begin;j<o.end;j++)xs[targets[j]]=zs[targets[j]]={};
        }else if(o.kind==H){
            for(U j=o.begin;j<o.end;j++)std::swap(xs[targets[j]],zs[targets[j]]);
        }else if(o.kind==CX){
            for(U j=o.begin;j<o.end;j+=2){U a=targets[j],b=targets[j+1];xs[a]=sx(xs[a],xs[b]);zs[b]=sx(zs[a],zs[b]);}
        }else if(o.kind==XE||o.kind==ZE){
            counts[0]+=nn;for(U j=o.begin;j<o.end;j++)reg(o.kind==XE?xs[targets[j]]:zs[targets[j]],15);
        }else if(o.kind==D1){
            counts[1]+=nn;for(U j=o.begin;j<o.end;j++){U a=targets[j];reg(xs[a],5);reg(zs[a],5);reg(sx(xs[a],zs[a]),5);}
        }else if(o.kind==D2){
            counts[2]+=nn/2;
            for(U j=o.begin;j<o.end;j+=2){
                U a=targets[j],b=targets[j+1];
                Sig aa[4]={{},xs[a],zs[a],sx(xs[a],zs[a])},bb[4]={{},xs[b],zs[b],sx(xs[b],zs[b])};
                for(U k=0;k<4;k++)for(U l=0;l<4;l++)if(k||l)reg(sx(aa[k],bb[l]),1);
            }
        }else req(false,"unknown operation");
    }
    req(meas==0,"measurement replay not exhausted");
    for(U i=0;i<xs.size();i++)req(xs[i].empty()&&zs[i].empty(),"nonzero initial signature");
    req(alts==counts[0]+3*counts[1]+15*counts[2]&&weight<=15*(counts[0]+counts[1]+counts[2]),"location census");
    std::vector<std::pair<L,U>> edges(q.begin(),q.end());q.clear();q.rehash(0);std::sort(edges.begin(),edges.end());
    std::ofstream out(argv[2],std::ios::binary);req(bool(out),"output");
    put32(out,n);put32(out,active);put32(out,all_det);put64(out,edges.size());
    for(L x:counts)put64(out,x);
    put64(out,alts);put64(out,zeros);put64(out,weight);
    for(auto p:pts){put32(out,p.x);put32(out,p.y);put32(out,p.t);}
    for(auto [k,v]:edges){put64(out,k);put32(out,v);}
    req(bool(out),"output write");
    std::cerr<<"projected detectors "<<n<<", "<<edges.size()<<" weighted signatures, "<<alts<<" alternatives\n";
}catch(const std::exception& e){std::cerr<<e.what()<<"\n";return 1;}
}
