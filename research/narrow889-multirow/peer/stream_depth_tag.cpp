// Memory-bounded KMB v2 reaction-depth evaluator.
// Independently derived max-plus recurrences and differential tests against
// the pinned Kickmix binary. Evaluates its terminal dependency-depth metric;
// this does not execute the official submission CLI or simulate quantum states.
#include <algorithm>
#include <array>
#include <cerrno>
#include <cstdint>
#include <cstring>
#include <fcntl.h>
#include <iostream>
#include <limits>
#include <stdexcept>
#include <string>
#include <sys/stat.h>
#include <unistd.h>
#include <vector>

using U = uint64_t;
static constexpr size_t CHUNK = 65536;
static constexpr U LIMIT = 1u << 24; // fail closed on oversized metadata
static constexpr size_t GUARD_LIMIT = 65536;
static constexpr unsigned char MAGIC[16]={0xd7,0x50,0xc7,0xd5,0xc3,0x29,0xd3,0x26,0xe3,0xcc,0x9f,0x68,0x34,0xf2,0xb8,0xbf};

static void require(bool ok,const char* msg) { if(!ok) throw std::runtime_error(msg); }
static U le(const unsigned char* p, unsigned n) {
    U x=0; for(unsigned i=0;i<n;++i)x|=U(p[i])<<(8*i); return x;
}
static U times(U a,U b) {
    require(!b || a<=std::numeric_limits<U>::max()/b,"size overflow");
    return a*b;
}
static void read_exact(int fd, U off, unsigned char* out,size_t n) {
    while(n) {
        ssize_t got=pread(fd,out,n,static_cast<off_t>(off));
        if(got<0 && errno==EINTR)continue;
        require(got>0,"truncated or unreadable KMB");
        off+=got;out+=got;n-=got;
    }
}
struct File {
    int fd;
    U size;
    explicit File(const char* name):fd(open(name,O_RDONLY)) {
        require(fd>=0,"cannot open KMB");
        struct stat st{};
        require(fstat(fd,&st)==0 && S_ISREG(st.st_mode) && st.st_size>=104,"not a KMB file");
        size=st.st_size;
    }
    ~File(){close(fd);}
};

struct Col {
    int fd=-1;
    U offset=0,len=0,pos=0;
    size_t cursor=0,available=0;
    std::array<unsigned char,CHUNK> buf{};
    U take(unsigned n) {
        require(pos<=len && n<=len-pos,"column exhausted");
        // All reads use 1, 4 or 8 byte records; a column's call width is fixed.
        if(available-cursor<n){
            available=static_cast<size_t>(std::min<U>(CHUNK,len-pos));
            read_exact(fd,offset+pos,buf.data(),available);cursor=0;
        }
        U v=le(buf.data()+cursor,n);cursor+=n;pos+=n;return v;
    }
};

struct Depth {
    std::vector<U> x,z,b,guard{0};
    std::array<U,256> histogram{};
    size_t max_guards=0;
    explicit Depth(size_t nq,size_t nb):x(nq),z(nq),b(nb){}
    static U max3(U a,U b,U c){return std::max({a,b,c});}
    void apply(unsigned op, const std::array<U,3>& q, U bit, U cond,bool half_turn) {
        ++histogram[op];
        bool guarded=(op&128)!=0 || guard.size()>1;
        U g=guard.back();
        if(op&128){require(cond<b.size(),"invalid condition bit");g=std::max(g,b[cond]);}
        U p=q[0],r=q[1],s=q[2];
        switch(op&127){
        case 0:case 6:case 7:case 23:case 71:break; // no effect/diagnostic operations
        case 1:
            require(op==1 && guard.size()>1,"unbalanced pop");guard.pop_back();break;
        case 16:z[p]=std::max(z[p],g);break;
        case 17:x[p]=std::max(x[p],g);break;
        case 18: // unconditional reset discards X/Z histories; conditional reset retains Z
            if(!guarded)x[p]=z[p]=0;
            else x[p]=std::max(x[p],g);
            break;
        case 19:
            if(half_turn)z[p]=std::max(z[p],g);
            else z[p]=max3(z[p],g+1,x[p]+1);
            break;
        case 32: // CZ
            z[r]=max3(z[r],g,x[p]);
            z[p]=max3(z[p],g,x[r]);
            break;
        case 33: // CX
            x[r]=max3(x[r],g,x[p]);
            z[p]=max3(z[p],g,z[r]);
            break;
        case 34: // SWAP
            if(!guarded){std::swap(x[p],x[r]);std::swap(z[p],z[r]);}
            else {
                x[p]=x[r]=max3(x[p],x[r],g);
                z[p]=z[r]=max3(z[p],z[r],g);
            }
            break;
        case 48: // CCZ: all other X histories +1
            ++g;
            z[p]=std::max({z[p],g,x[r]+1,x[s]+1});
            z[r]=std::max({z[r],g,x[p]+1,x[s]+1});
            z[s]=std::max({z[s],g,x[p]+1,x[r]+1});
            break;
        case 49: // CCX
            ++g;
            x[s]=std::max({x[s],g,x[p]+1,x[r]+1});
            z[p]=std::max({z[p],g,x[r]+1,z[s]+1});
            z[r]=std::max({z[r],g,x[p]+1,z[s]+1});
            break;
        case 50: // CSWAP
            ++g;{
                U mx=std::max(x[r],x[s])+1,mz=std::max(z[r],z[s])+1;
                x[r]=x[s]=max3(mx,g,x[p]+1);
                z[r]=z[s]=max3(mz,g,x[p]+1);
                z[p]=std::max({z[p],g,mx,mz});
            }break;
        case 64:case 65: // classical constant stores
            b[bit]=guarded?std::max(b[bit],g):0;break;
        case 66:b[bit]=std::max(b[bit],g);break;
        case 80: // HMR: measurement uses Z history, and unconditional reset discards both
            if(!guarded){b[bit]=z[p]+1;x[p]=z[p]=0;}
            else {b[bit]=max3(b[bit],g,z[p]+1);x[p]=std::max(x[p],g);z[p]=std::max(z[p],g);}
            break;
        default:throw std::runtime_error("unsupported reaction opcode");
        }
    }
    void push(U cond){
        require(cond<b.size() && guard.size()<GUARD_LIMIT,"invalid or excessive guard stack");
        guard.push_back(std::max(guard.back(),b[cond]));++histogram[129];
        max_guards=std::max(max_guards,guard.size()-1);
    }
    U result() const {
        U result=0;
        for(const auto*v:{&x,&z,&b})for(U t:*v)result=std::max(result,t);
        return result;
    }
};

int main(int argc,char**argv){
    try{
        require(argc==2,"usage: reaction_depth_kmb FILE.kmb");
        File f(argv[1]);std::array<unsigned char,104> h{};
        read_exact(f.fd,0,h.data(),h.size());
        require(std::memcmp(h.data(),MAGIC,16)==0 && le(h.data()+16,4)==2,"KMB v2 magic/version");
        U nq=le(h.data()+20,4),nb=le(h.data()+24,4),nr=le(h.data()+28,4);
        require(nq<=LIMIT&&nb<=LIMIT&&nr<=LIMIT,"metadata exceeds evaluator limit");
        std::array<U,9> counts{};for(size_t i=0;i<counts.size();++i)counts[i]=le(h.data()+32+8*i,8);
        require(counts[0]<std::numeric_limits<U>::max()/4,"too many instructions");
        std::array<unsigned char,16> sh{};
        U pos=104;
        for(U i=0;i<nr;++i){
            require(pos<=f.size && f.size-pos>=16,"truncated register header");
            read_exact(f.fd,pos,sh.data(),16);pos+=16;
            U kind=le(sh.data(),8),len=le(sh.data()+8,8);
            require(kind==0&&len>=8&&len<=f.size-pos,"invalid register extent");
            std::array<unsigned char,8> r{};read_exact(f.fd,pos,r.data(),8);
            U name=le(r.data(),4),n=le(r.data()+4,4);
            require(len==8+name+4*n,"invalid register payload");
            pos+=len;
        }
        std::array<Col,12> col{};std::array<bool,12> seen{};
        while(pos<f.size){
            require(f.size-pos>=16,"truncated section header");
            read_exact(f.fd,pos,sh.data(),16);pos+=16;
            U kind=le(sh.data(),8),len=le(sh.data()+8,8);
            require(kind>=1&&kind<=11&&!seen[kind]&&len<=f.size-pos,"invalid column extent");
            seen[kind]=true;col[kind].fd=f.fd;col[kind].offset=pos;col[kind].len=len;pos+=len;
        }
        for(unsigned i=1;i<=11;++i)require(seen[i],"missing column");
        const std::array<U,10> expected={counts[0],times(4,counts[1]),times(4,counts[1]),times(4,counts[1]),
            times(4,counts[2]),times(4,counts[2]),times(4,counts[3]),times(4,counts[4]),
            times(4,counts[5]),times(16,counts[6])};
        for(unsigned i=1;i<=10;++i)require(col[i].len==expected[i-1],"column count mismatch");
        // Metadata is a count, cumulative string end offsets, then raw UTF-8 bytes.
        require(col[11].len==8+times(8,counts[7])+counts[8]&&col[11].take(8)==counts[7],"invalid annotation extent/count");
        U prev=0;for(U i=0;i<counts[7];++i){U end=col[11].take(8);require(end>=prev&&end<=counts[8],"bad annotation offset");prev=end;}
        require(prev==counts[8],"annotation final extent mismatch");
        for(U i=0;i<counts[8];++i)col[11].take(1);
        Depth d(nq,nb);
        for(U i=0;i<counts[0];++i){
            unsigned op=static_cast<unsigned>(col[1].take(1));
            if(op==129){d.push(col[9].take(4));continue;}
            unsigned base=op&127;
            // Accept only documented/tested opcode families; fail closed for extensions.
            bool valid=base==0||base==1||op==6||base==7||base==16||base==17||base==18||base==19||
                base==23||base==32||base==33||base==34||base==48||base==49||base==50||
                base==64||base==65||base==66||base==71||base==80;
            require(valid && !(base==1&&op!=1),"unsupported opcode");
            U cond=0,bit=0;
            if(op&128)cond=col[9].take(4);
            std::array<U,3> q{};
            unsigned arity=(base>>4)&3;
            if(arity==3){for(unsigned j=0;j<3;++j)q[j]=col[2+j].take(4);}
            else if(arity==2){q[0]=col[5].take(4);q[1]=col[6].take(4);}
            else if(arity==1)q[0]=col[7].take(4);
            for(unsigned j=0;j<arity;++j){
                require(q[j]<nq,"invalid qubit operand");
                for(unsigned k=0;k<j;++k)require(q[j]!=q[k],"aliased gate operands");
            }
            if(base&64){bit=col[8].take(4);require(bit<nb,"invalid classical operand");}
            bool half_turn=false;
            if(base==19){U lo=col[10].take(8),hi=col[10].take(8);half_turn=lo==0&&(hi&0x7fffffffffffffffULL)==0;}
            d.apply(op,q,bit,cond,half_turn);
        }
        require(d.guard.size()==1,"unbalanced condition stack");
        require(d.histogram[6]==counts[7],"annotation opcode count mismatch");
        for(unsigned i=1;i<=11;++i)require(col[i].pos==col[i].len,"unconsumed column data");
        std::cout<<"{\"status\":\"SCOPED_STREAMING_REACTION_DEPTH\",\"reaction_depth\":"<<d.result()
            <<",\"instructions\":"<<counts[0]<<",\"qubits\":"<<nq<<",\"bits\":"<<nb
            <<",\"max_guard_depth\":"<<d.max_guards<<",\"buffer_bytes\":"<<CHUNK*12
            <<",\"opcodes\":{";
        bool first=true;
        for(unsigned i=0;i<256;++i)if(d.histogram[i]){
            if(!first)std::cout<<",";first=false;
            std::cout<<"\""<<i<<"\":"<<d.histogram[i];
        }
        std::cout<<"}}\n";
        return 0;
    } catch(const std::exception&e){std::cerr<<e.what()<<"\n";return 2;}
}

