// Population search over the same bounded primitive interpreter as frontier.cpp.
#include <random>
#include <set>
namespace {
struct Genome {
    std::string code;
    std::array<double,N> loss;
    double score;
};
struct Population {
    State input{}, goal{};
    std::vector<std::string> units;
    std::mt19937 gen;
    int evaluations=0, work=0;
    int pick(int n) {return int(gen()%n);}
    std::string unit() {
        if (units.empty() || pick(4)) return std::string(1,char('a'+pick(24)));
        return units[pick(int(units.size()))];
    }
    std::string edit(std::string p,const std::string &other) {
        int count=1+int(pick(4)==0)+int(pick(8)==0);
        for (int j=0;j<count;j++) {
            int n=int(p.size());
            if (!n) {p=unit();continue;}
            int i=pick(n), k=1+pick(std::min(n-i,3));
            switch(pick(10)) {
                case 0: p=p.substr(0,i)+other.substr(pick(int(other.size()))); break;
                case 1: case 2: p.erase(i,k); break;
                case 3: std::swap(p[i],p[pick(n)]); break;
                case 4: p.insert(pick(n+1),p.substr(i,k)); break;
                case 5: case 6: p.insert(pick(n+1),unit()); break;
                default: p.replace(i,1,unit()); break;
            }
        }
        if (p.empty()) p=unit();
        if (p.size()>25) p.resize(25);
        return p;
    }
    bool evaluate(Genome &child,int mode,Key &key) {
        State v=input;
        ++evaluations;
        child.score=0;
        for (int r=0;r<N;r++) {
            auto &a=v[r];
            const auto &b=goal[r];
            for (char c:child.code) {
                ++work;
                if (!apply(a,c-'a') || a.n<b.n || (!a.n && b.n)) return false;
            }
            double loss=0;
            for (int k=0;k<b.n;k++) {
                double err=std::abs(double(a.x[k])-b.x[k]);
                if (!err) continue;
                if (mode==0) loss+=0.1+std::log1p(err);
                if (mode==1) loss+=0.4+std::min(2.,err/(std::abs(b.x[k])+1.));
                if (mode==2) loss+=std::sqrt(err);
            }
            loss/=std::max(1,b.n);
            loss+=(mode==0 ? 0.6 : 1.6)*(a.n-b.n);
            child.loss[r]=loss;
            child.score+=loss;
        }
        key=fingerprint(v);
        return true;
    }
    std::string solve(int rounds) {
        for (int mode=0;mode<3;mode++) {
            std::vector<Genome> pool;
            for (int g=0;g<rounds;g++) {
                std::vector<Genome> next=pool;
                std::unordered_set<Key> seen;
                for (int i=0;i<1200;i++) {
                    Genome child{};
                    if (pool.empty() || pick(32)==0) {
                        int n=1+pick(10);
                        for (int j=0;j<n;j++) child.code+=unit();
                        if (child.code.size()>25) child.code.resize(25);
                    } else {
                        int n=int(pool.size());
                        int parent=pick(n);
                        int example=pick(N);
                        for (int j=0;j<4;j++) {
                            int other=pick(n);
                            double w=pick(3)==0 ? 6. : 0.;
                            if (pool[other].score+w*pool[other].loss[example] <
                                pool[parent].score+w*pool[parent].loss[example]) parent=other;
                        }
                        child.code=edit(pool[parent].code,pool[pick(n)].code);
                    }
                    Key k=0;
                    if (!evaluate(child,mode,k)) continue;
                    if (child.score==0) return child.code;
                    if (seen.insert(k).second) next.push_back(std::move(child));
                }
                std::sort(next.begin(),next.end(),[](const Genome &a,const Genome &b){
                    double x=a.score+0.001*a.code.size(), y=b.score+0.001*b.code.size();
                    return x==y ? a.code<b.code : x<y;
                });
                pool.clear();
                std::set<std::string> distinct;
                for (const auto &p:next) {
                    if (distinct.insert(p.code).second) pool.push_back(p);
                    if (pool.size()==72) break;
                }
            }
        }
        return "";
    }
};
}
int main() {
    Population p{};
    int n,rounds;
    std::uint32_t seed;
    if (!(std::cin>>seed>>rounds>>n) || n<0 || n>256 || rounds<1 || rounds>160) return 2;
    p.gen.seed(seed);
    for (int i=0;i<n;i++) {
        std::string s;
        if (!(std::cin>>s) || s.size()>5 || s.find_first_not_of("abcdefghijklmnopqrstuvwx")!=std::string::npos) return 2;
        p.units.push_back(s);
    }
    if (!read(p.input) || !read(p.goal)) return 2;
    auto answer=p.solve(rounds);
    std::cout << p.evaluations << ' ' << p.work;
    for (auto c:answer) std::cout << ' ' << c-'a';
    std::cout << '\n';
}
