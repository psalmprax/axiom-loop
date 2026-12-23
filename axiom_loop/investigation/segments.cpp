// Iterative deepening for bounded list-program segments. Intermediate
// observations are supplied by the caller. No source word enters here.
#include "frontier_impl.hpp"
namespace {
constexpr int MAX_ROWS=64;
struct Part {
    Row before[MAX_ROWS], after[MAX_ROWS], stack[5][MAX_ROWS];
    int n,depth,steps=0,limit;
    std::string answer;
    bool solve(int layer,int left,std::string& path){
        if(!left){
            for(int i=0;i<n;++i){
                Row &a=stack[layer][i],&b=after[i];
                if(a.n!=b.n||!std::equal(a.x,a.x+a.n,b.x))return false;
            }
            answer=path;
            return true;
        }
        for(int op=0;op<24;op++){
            if(steps>=limit)return false;
            ++steps;
            bool ok=true;
            for(int i=0;i<n;i++){
                Row &v=stack[layer+1][i];
                v=stack[layer][i];
                if(!apply(v,op)||v.n<after[i].n){ok=false;break;}
                if(left==1 && (v.n!=after[i].n||
                    !std::equal(v.x,v.x+v.n,after[i].x))){ok=false;break;}
            }
            if(!ok)continue;
            path+=char('a'+op);
            if(solve(layer+1,left-1,path))return true;
            path.pop_back();
        }
        return false;
    }
    bool run(){
        std::copy_n(before,n,stack[0]);
        std::string path;
        for(int d=0;d<=depth;++d)if(solve(0,d,path))return true;
        return false;
    }
};
}
int main(){
    int count;
    if(!(std::cin>>count)||count<1||count>10000)return 2;
    while(count--){
        Part p{};
        if(!(std::cin>>p.n>>p.depth>>p.limit)||p.n<1||p.n>MAX_ROWS||
           p.depth<1||p.depth>4||p.limit<1||p.limit>500000)return 2;
        for(Row *rows:{p.before,p.after})for(int i=0;i<p.n;++i){
            Row &row=rows[i];
            if(!(std::cin>>row.n)||row.n<0||row.n>9)return 2;
            for(int j=0;j<row.n;j++)
                if(!(std::cin>>row.x[j])||row.x[j]<-CAP||row.x[j]>CAP)return 2;
        }
        bool known=p.run();
        std::cout<<p.steps<<' '<<(known?(p.answer.empty()?"_":p.answer):"?")<<'\n';
    }
}
