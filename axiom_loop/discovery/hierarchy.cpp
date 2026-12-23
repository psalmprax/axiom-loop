// Appended to the pinned frontier interpreter by programs.build.
#include <map>

namespace {
struct Route {
    State state;
    std::string path;
    double score;
};
#ifdef AXIOM_STATE_STUDY
#include "guidance.hpp"
#endif
#ifdef AXIOM_TRACE
#include "trace.hpp"
#endif
struct Solver {
#ifdef AXIOM_STATE_STUDY
    Guidance guidance;
#endif
#ifdef AXIOM_TRACE
    Trace trace;
#endif
    State start{}, goal{};
    std::vector<std::string> units;
    std::vector<std::pair<State,State>> tests;
    int width=0, limit=0, budget=0, mode=0, steps=0, joins=0, rejected=0;
    std::unordered_map<Key,Route> inverse;
    std::unordered_set<Key> seen;
    std::map<std::pair<int,int>,std::string> affine;
    std::string answer;
    int boundary=0;

    // Enumerate a small library of exact integer affine maps, keeping shortest witnesses.
    void transforms() {
        affine[{1,0}]="";
        for (int d=0; d<9; ++d) {
            auto prior=affine;
            for (const auto &item:prior) {
                if (int(item.second.size())!=d) continue;
                auto [a,b]=item.first;
                for (int op:{2,3,4,5,7}) {
                    int m=op==4 ? 2 : op==5 ? 3 : op==7 ? -1 : 1;
                    affine.emplace(std::make_pair(a*m,b*m+(op==2)-(op==3)),item.second+char('a'+op));
                }
            }
        }
    }

    bool accept(const std::string &p, int cut) {
        if (p.empty() || int(p.size())>limit) return false;
        ++joins;
        for (const auto &test:tests) {
            State trial=test.first;
            for (char c:p)
                for (auto &row:trial)
                    if (!apply(row,c-'a')) return false;
            if (!same(trial,test.second)) {++rejected;return false;}
        }
        answer=p;
        boundary=cut;
        return true;
    }

    bool fit(const State &s, const std::string &path) {
        // Solve y = a*x + b from two distinct values, then replay all rows.
        int64_t x0=0, y0=0, a=0, b=0;
        bool first=true;
        for (int i=0;i<N;i++) {
            if (s[i].n!=goal[i].n) return false;
            for (int j=0;j<s[i].n;j++) {
                int64_t x=s[i].x[j], y=goal[i].x[j];
                if (first) {first=false;x0=x;y0=y;continue;}
                if (!a) {
                    if (x==x0) {if (y!=y0) return false;continue;}
                    if ((y-y0)%(x-x0)) return false;
                    a=(y-y0)/(x-x0);
                    if (!a || std::abs(a)>19683) return false;
                    b=y-a*x;
                    if (std::abs(b)>19683) return false;
                } else if (a*x+b!=y) return false;
            }
        }
        auto it=affine.find({int(a),int(b)});
        return it!=affine.end() && accept(path+it->second,int(path.size()));
    }

    void backwards() {
        Key key=fingerprint(goal);
        inverse.emplace(key,Route{goal,"",0});
        std::vector<Key> layer{key};
        for (int i=0;i<std::min(limit-1,6);i++) {
            std::vector<Key> next;
            for (Key k:layer) {
                const auto &base=inverse.at(k);
                for (int op:{0,2,3,4,5,7,8,18,23}) {
                    if (steps>=budget/5) return;
                    ++steps;
                    State prev=base.state;
                    if (!std::all_of(prev.begin(),prev.end(),[&](Row &r){return undo(r,op);})) continue;
                    Key h=fingerprint(prev);
                    if (!inverse.count(h)) {
                        inverse.emplace(h,Route{prev,char('a'+op)+base.path,0});
                        next.push_back(h);
                    }
                }
            }
            layer.swap(next);
        }
    }

    // A deterministic suffix cannot separate identical intermediate lists.
    // Compare full lists. A hash collision alone cannot establish this conflict.
    bool conflict(const State &state) const {
        for (int i=0; i<N; ++i) for (int j=0; j<i; ++j) {
            const Row &a=state[i], &b=state[j];
            if (a.n != b.n || !std::equal(a.x, a.x+a.n, b.x)) continue;
            const Row &x=goal[i], &y=goal[j];
            if (x.n != y.n || !std::equal(x.x, x.x+x.n, y.x)) return true;
        }
        return false;
    }

    void run() {
        transforms();
#ifdef AXIOM_STATE_STUDY
        if (guidance.reverse)
#endif
        backwards();
        std::vector<Route> beam{{start,"",0}};
        for (int d=1;d<=limit && !beam.empty();d++) {
            std::vector<Route> next;
#ifdef AXIOM_TRACE
            std::vector<std::pair<int,Key>> marked;
#endif
            for (const auto &node:beam) for (const auto &unit:units) {
                int length=int(node.path.size()+unit.size());
                if (length>limit) continue;
                State state=node.state;
                bool valid=true;
                for (char c:unit) {
                    if (steps>=budget) {
#ifdef AXIOM_TRACE
                        std::cerr << "B " << d << ' ' << (&node-beam.data()) << '\n';
#endif
                        return;
                    }
                    ++steps;
                    for (int i=0;i<N;i++) {
                        if (!apply(state[i],c-'a') || state[i].n<goal[i].n) {valid=false;break;}
                    }
                    if (!valid) break;
                }
                if (!valid) continue;
#ifdef AXIOM_PRUNE_CONFLICTS
                if (conflict(state)) continue;
#endif
                Key k=fingerprint(state);
#ifdef AXIOM_TRACE
                const int source=trace.find(state);
                if (source) std::cerr << (seen.count(k) ? "D " : "G ") << d << ' ' << source << ' ' << length << '\n';
#endif
                if (!seen.insert(k).second) continue;
                auto found=inverse.find(k);
                auto path=node.path+unit;
                if (found!=inverse.end() && same(state,found->second.state) &&
                    accept(path+found->second.path,length)) return;
                if (fit(state,path)) return;
                if (length==limit) continue;
                double score=distance(state,goal,d,mode==1)+.0005*length;
                if (mode==2) {
                    // Preserve candidates explaining subsets of the observations.
                    int matches=0, aligned=0;
                    for (int i=0;i<N;i++) {
                        if (state[i].n==goal[i].n) {
                            aligned++;
                            if (std::equal(state[i].x,state[i].x+state[i].n,goal[i].x)) matches++;
                        }
                    }
                    score-=.1*aligned+.22*matches;
                }
#ifdef AXIOM_STATE_STUDY
                if (guidance.enabled) score += guidance.penalty(state, length);
#endif
#ifdef AXIOM_TRACE
                if (source) {
                    if (trace.kept_at(d)) score-=1e6;
                    marked.emplace_back(source,k);
                }
#endif
                next.push_back({state,std::move(path),score});
            }
#ifdef AXIOM_TRACE
            // Rank of each source state among this level's candidates, from 0; kept when below the width.
            for (const auto &[source,k]:marked) for (const auto &r:next) if (fingerprint(r.state)==k) {
                std::size_t rank=0;
                for (const auto &o:next) rank+=o.score<r.score || (o.score==r.score && o.path<r.path);
                std::cerr << "R " << d << ' ' << source << ' ' << rank << ' ' << next.size() << '\n';
                // The same without any source state's bonus: where the ordinary score alone would put it.
                auto own=[](const Route &o){ return o.score< -1e5 ? o.score+1e6 : o.score; };
                std::size_t natural=0;
                for (const auto &o:next) natural+=own(o)<own(r) || (own(o)==own(r) && o.path<r.path);
                std::cerr << "N " << d << ' ' << source << ' ' << natural << ' ' << next.size() << '\n';
            }
#endif
            auto end=next.begin()+std::min(next.size(),std::size_t(width));
            std::partial_sort(next.begin(),end,next.end(),[](const auto &a,const auto &b){
                return a.score==b.score ? a.path<b.path : a.score<b.score;
            });
            next.erase(end,next.end());
            beam.swap(next);
        }
    }
};
}
int main() {
    Solver s;
    int macros,extra;
    if (!(std::cin>>s.limit>>s.width>>s.budget>>s.mode>>macros>>extra) ||
        s.limit<1 || s.limit>100 || s.width<1 || s.width>4096 || s.budget<100 || s.budget>6000000 ||
        s.mode<0 || s.mode>2 || macros<0 || macros>128 || extra<0 || extra>16) return 2;
    for (int i=0;i<24;i++) s.units.emplace_back(1,char('a'+i));
    for (int i=0;i<macros;i++) {
        std::string p;
        if (!(std::cin>>p) || p.size()>25 || p.find_first_not_of("abcdefghijklmnopqrstuvwx")!=std::string::npos) return 2;
        s.units.push_back(p);
    }
    for (int j=0;j<=extra;j++) {
        State x{},y{};
        if (!read(x)||!read(y)) return 2;
        s.tests.emplace_back(x,y);
    }
#ifdef AXIOM_STATE_STUDY
    if (!s.guidance.read_targets()) return 2;
#ifdef AXIOM_TRACE
    if (!s.trace.read_path()) return 2;
#endif
#else
    // An adviser may reorder the existing primitives, never add or remove one.
    std::string order;
    if (std::cin >> order) {
        auto check = order;
        std::sort(check.begin(), check.end());
        if (check != "abcdefghijklmnopqrstuvwx") return 2;
        for (int i=0; i<24; ++i) s.units[i][0] = order[i];
    }
#endif
    s.start=s.tests.back().first;
    s.goal=s.tests.back().second;
    s.run();
    std::cout << s.steps << ' ' << s.joins << ' ' << s.rejected << ' ' << s.boundary;
    for (char c:s.answer) std::cout << ' ' << int(c-'a');
    std::cout << '\n';
}
