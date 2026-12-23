// Use the same bounded primitives, not a second hand-coded list language.
#include "frontier_impl.hpp"
#include <map>
#include <numeric>
#include <queue>

namespace {
using Word = std::string;
using Affine = std::pair<int,int>;
struct Signature {
    Key key;
    int origin, unit;
};

// Translation and integer rescaling leave the primitive vector invariant.
// Hashes only propose joins. Successful programs always replay in full.
Signature signature(const State &s) {
    int first=0, g=0, sign=1;
    bool started=false;
    for (auto &row:s) for(int j=0;j<row.n;j++) {
        if (!started) {first=row.x[j];started=true;}
        const int d=row.x[j]-first;
        if(!g && d) sign=d<0 ? -1 : 1;
        g=std::gcd(g,d);
    }
    const int unit=g ? sign*g : 1;
    Key h=14695981039346656037ULL;
    for(auto &row:s) {
        h=(h^row.n)*1099511628211ULL;
        for(int j=0;j<row.n;j++) h=(h^std::uint32_t((row.x[j]-first)/unit))*1099511628211ULL;
    }
    return {h,first,unit};
}

std::map<Affine,Word> dictionary() {
    std::map<Affine,Word> words{{{1,0},""}};
    std::queue<Affine> q;
    q.emplace(1,0);
    while(!q.empty()) {
        auto [a,b]=q.front(); q.pop();
        auto word=words.at({a,b});
        if(word.size()==10) continue;
        for(int op:{2,3,4,5,7}) {
            int m=op==4 ? 2 : op==5 ? 3 : op==7 ? -1 : 1;
            Affine next{a*m,b*m+(op==2)-(op==3)};
            if(words.emplace(next,word+char(97+op)).second) q.push(next);
        }
    }
    return words;
}

struct Ending { Signature sig; Word path; };
struct Trial {
    State start{},goal{};
    int width=0, limit=0, budget=0, use_bridge=0, mode=0;
    int steps=0, attempts=0, meetings=0;
    std::unordered_map<Key,std::vector<Ending>> index;
    std::vector<Word> answers;
    std::vector<std::pair<State,Word>> anchors;
    std::unordered_set<Word> known;
    // Fixed unlabeled inputs only. Distinguish functions which agree on the
    // public five rows, and do not spend the answer cap on syntax aliases.
    std::unordered_map<Key,size_t> behavioral;
    void retain(const Word &p) {
        State probes{};
        const int rows[N][9]={{-9,-6,-3,-1,0,1,2,5,8},{2,-6,2,7,-4,0,8,2,1},
            {4,4,0,9,-2,-1,-5,6,0},{-1,2,3,-4,-1,2,0,0,0},{6,5,-3,8,-2,7,9,0,0}};
        for(int i=0;i<N;i++){
            auto &r=probes[i];
            r.n=i<3?9:6+i-3;
            std::copy_n(rows[i],r.n,r.x);
            for(char c:p)if(!apply(r,c-'a')){
                // Overflow is distinct from any legal ordinary list.
                r.n=1;r.x[0]=CAP+1;break;
            }
        }
        Key id=fingerprint(probes);
        auto it=behavioral.find(id);
        if(it==behavioral.end()){
            behavioral.emplace(id,answers.size());
            answers.push_back(p);
        }else{
            Word &prev=answers[it->second];
            if(p.size()<prev.size() || (p.size()==prev.size() && p<prev))prev=p;
        }
    }
    bool lengths(const State &s) const {
        for(int i=0;i<N;i++) if(s[i].n!=goal[i].n) return false;
        return true;
    }
    void backwards() {
        std::vector<std::pair<State,Word>> frontier{{goal,""}};
        std::unordered_set<Key> seen{fingerprint(goal)};
        for(int d=0;d<=std::min(5,limit);d++) {
            std::vector<std::pair<State,Word>> next;
            for(auto &item:frontier) {
                auto k=signature(item.first);
                index[use_bridge ? k.key : fingerprint(item.first)].push_back({k,item.second});
                if(mode>=3 && d<=2 && anchors.size()<14 &&
                    std::none_of(anchors.begin(),anchors.end(),[&](const auto &a){
                        return signature(a.first).key==k.key;
                    })) anchors.push_back(item);
                if(d==5 || d==limit) continue;
                for(int op:{0,2,3,4,5,7,8,18,23}) {
                    if(steps>=budget/5) break;
                    ++steps;
                    State prev=item.first;
                    if(!std::all_of(prev.begin(),prev.end(),[&](Row &r){return undo(r,op);})) continue;
                    if(seen.insert(fingerprint(prev)).second)
                        next.emplace_back(prev,char(97+op)+item.second);
                }
            }
            frontier.swap(next);
        }
    }
    void join(const State &s,const Word &prefix,const std::map<Affine,Word> &words) {
        if(!lengths(s)) return;
        auto k=signature(s);
        auto it=index.find(use_bridge ? k.key : fingerprint(s));
        if(it==index.end()) return;
        for(const Ending &end:it->second) {
            if(prefix.size()+end.path.size()>size_t(limit)) continue;
            if(attempts==budget) return;
            ++attempts;
            if(end.sig.unit%k.unit) continue;
            int m=end.sig.unit/k.unit;
            auto b=std::int64_t(end.sig.origin)-std::int64_t(m)*k.origin;
            if(std::abs(b)>60000 || (!use_bridge && (m!=1 || b))) continue;
            auto word=words.find({m,int(b)});
            if(word==words.end()) continue;
            auto candidate=prefix+word->second+end.path;
            if(candidate.empty() || candidate.size()>size_t(limit) || !known.insert(candidate).second) continue;
            State check=start;
            bool ok=true;
            for(char ch:candidate) {
                for(auto &r:check) if(!apply(r,ch-'a')) {ok=false;break;}
                if(!ok) break;
            }
            if(ok && same(check,goal)) {
                if(!word->second.empty()) ++meetings;
                if(mode==4)retain(candidate);
                else answers.push_back(candidate);
                if(answers.size()>=64) return;
            }
        }
    }
    bool conflict(const State &s) {
        for(int i=0;i<N;++i) for(int j=0;j<i;++j)
            if(s[i].n==s[j].n && std::equal(s[i].x,s[i].x+s[i].n,s[j].x) &&
               (goal[i].n!=goal[j].n || !std::equal(goal[i].x,goal[i].x+goal[i].n,goal[j].x)))
                return true;
        return false;
    }
    void run(const std::map<Affine,Word> &words) {
        backwards();
        std::unordered_set<Key> seen;
        std::vector<Node> beam{{start,"",0,fingerprint(start)}};
        for(int depth=1;depth<=limit && !beam.empty();depth++) {
            std::vector<Node> next;
            std::unordered_set<Key> generated;
            next.reserve(beam.size()*12);
            for(const Node &prev:beam) for(int op=0;op<24;op++) {
                if(steps>=budget || attempts>=budget || answers.size()>=64) return;
                ++steps;
                auto state=prev.state;
                bool ok=true;
                for(int i=0;i<N;i++) if(!apply(state[i],op) || state[i].n<goal[i].n) {ok=false;break;}
                if(!ok || (mode>=2 && conflict(state))) continue;
                Key k=fingerprint(state);
                if(mode>=2) {
                    if(seen.count(k) || !generated.insert(k).second) continue;
                } else if(!seen.insert(k).second) continue;
                auto path=prev.path+char(97+op);
                join(state,path,words);
                if(depth==limit) continue;
                double score=distance(state,goal,depth,mode==1);
                next.push_back({state,path,score,k});
            }
            auto order=[](const Node&a,const Node&b){
                return a.score==b.score ? a.path<b.path : a.score<b.score;
            };
            if(mode>=2) {
                // Three competing distance functions retain different partial
                // explanations; dropped states can be encountered again.
                const size_t count=std::min(size_t(width),next.size());
                std::vector<Node> chosen;
                std::unordered_set<Key> selected;
                for(int family=0;family<3;++family) {
                    for(auto &node:next) {
                        if(family==1) node.score=distance(node.state,goal,depth,true);
                        if(family==2 && mode>=3) {
                            double best=1e9;
                            for(const auto &a:anchors) {
                                if(node.path.size()+a.second.size()>size_t(limit)) continue;
                                best=std::min(best,distance(node.state,a.first,depth,true)+0.02*a.second.size());
                            }
                            node.score=best;
                        }
                        if(family==2 && mode==2) {
                            double match=0, gap=0;
                            for(int i=0;i<N;++i) {
                                gap+=node.state[i].n-goal[i].n;
                                if(node.state[i].n==goal[i].n &&
                                    std::equal(node.state[i].x,node.state[i].x+node.state[i].n,goal[i].x)) ++match;
                            }
                            node.score=distance(node.state,goal,depth,false)-.4*match+.1*gap;
                        }
                    }
                    size_t take=(family+1)*count/(mode==4?4:3);
                    std::sort(next.begin(),next.end(),order);
                    for(auto &node:next) {
                        if(chosen.size()>=take) break;
                        if(selected.insert(node.key).second) chosen.push_back(node);
                    }
                }
                if(mode==4){
                    // Reserve the last quarter for different intermediate
                    // length profiles and operators before filling by score.
                    std::unordered_set<Key> families;
                    auto profile=[](const Node &v){
                        Key h=v.path.back();
                        for(auto &r:v.state)h=10*h+r.n;
                        return h;
                    };
                    for(const auto &v:chosen)families.insert(profile(v));
                    for(auto &v:next){
                        if(chosen.size()>=count)break;
                        if(families.insert(profile(v)).second && selected.insert(v.key).second)
                            chosen.push_back(v);
                    }
                    for(auto &v:next){
                        if(chosen.size()>=count)break;
                        if(selected.insert(v.key).second)chosen.push_back(v);
                    }
                }
                next=std::move(chosen);
                for(auto &node:next) seen.insert(node.key);
            } else {
                auto end=next.begin()+std::min(size_t(width),next.size());
                std::partial_sort(next.begin(),end,next.end(),order);
                next.erase(end,next.end());
            }
            beam.swap(next);
        }
    }
};
}

int main() {
    const auto words=dictionary();
    int count;
    if(!(std::cin>>count) || count<1 || count>10000) return 2;
    for(int i=0;i<count;i++) {
        Trial t;
        if(!(std::cin>>t.width>>t.limit>>t.budget>>t.use_bridge>>t.mode)
            || t.width<1 || t.width>4096 || t.limit<1 || t.limit>25
            || t.budget<100 || t.budget>6000000 || t.use_bridge<0 || t.use_bridge>1
            || t.mode<0 || t.mode>4 || !read(t.start) || !read(t.goal)) return 2;
        t.run(words);
        if(t.mode==4)std::stable_sort(t.answers.begin(),t.answers.end(),
            [](const Word&a,const Word&b){return a.size()<b.size();});
        std::cout<<t.steps<<' '<<t.attempts<<' '<<t.meetings;
        for(auto &p:t.answers) std::cout<<' '<<p;
        std::cout<<'\n';
    }
}
