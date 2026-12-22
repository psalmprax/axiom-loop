// Search a fixed list DSL. Input is one batch of bounded integer arrays.
// Results are proposals only. The caller must run both semantic checkers.
#include <algorithm>
#include <array>
#include <cmath>
#include <cstdint>
#include <iostream>
#include <limits>
#include <string>
#include <unordered_map>
#include <unordered_set>
#include <vector>

namespace {
constexpr int N = 5, L = 12, CAP = 1000000000;
struct Row {
    int n = 0;
    int x[L]{};
};
using State = std::array<Row,N>;
using Key = std::uint64_t;
struct Node {
    State state;
    std::string path;
    double score;
    Key key;
};

// Non-growing list primitives. Wide arithmetic before enforcing the DSL cap.
bool apply(Row &a, int op) {
    auto x = a.x;
    int n = a.n;
    if (!n) return true;
    if (op == 0) std::reverse(x,x+n);
    else if (op == 1) std::sort(x,x+n);
    else if (op == 23) std::rotate(x,x+1,x+n);
    else if (op == 14 || op == 15) a.n = std::min(n,op-12);
    else if (op == 16 || op == 17) {
        int k = std::min(n,op-15);
        for (int i=k;i<n;i++) x[i-k]=x[i];
        a.n -= k;
    } else if (op == 22) --a.n;
    else if (op == 20) {
        a.n = 0;
        for (int i=0;i<n;i++)
            if (std::find(x,x+a.n,x[i]) == x+a.n) { x[a.n]=x[i]; ++a.n; }
    } else if (op >= 10 && op <= 13) {
        a.n = 0;
        for (int i=0;i<n;i++) {
            bool keep = op==10 ? x[i]%2==0 : op==11 ? x[i]%2!=0 : op==12 ? x[i]>0 : x[i]<0;
            if (keep) x[a.n++]=x[i];
        }
    } else {
        if (op == 21) --a.n;
        for (int i=0;i<a.n;i++) {
            std::int64_t v = x[i];
            switch (op) {
                case 2: ++v; break;
                case 3: --v; break;
                case 4: v*=2; break;
                case 5: v*=3; break;
                case 6: v=(v-(v<0))/2; break;
                case 7: v=-v; break;
                case 8: v*=v; break;
                case 9: v=std::abs(v); break;
                case 18: if (i) v+=x[i-1]; break;
                case 19: if (i && x[i-1]>v) v=x[i-1]; break;
                case 21: v=x[i+1]-v; break;
                default: return false;
            }
            if (v>CAP || v< -CAP) return false;
            x[i]=int(v);
        }
    }
    return true;
}

bool undo(Row &a, int op) {
    if (!a.n) return true;
    if (op==0 || op==7) return apply(a,op);
    if (op==2 || op==3) return apply(a,5-op);
    if (op==23) {
        std::rotate(a.x,a.x+a.n-1,a.x+a.n);
        return true;
    }
    for (int j=a.n-1;j>=0;j--) {
        int &v=a.x[j];
        if (op==18 && j) v-=a.x[j-1];
        if (op==4 || op==5) {
            if (v%(op-2)) return false;
            v/=op-2;
        }
        if (op==8) {
            if (v<0) return false;
            int k=int(std::sqrt(v));
            if (k*k!=v) return false;
            v=k;
        }
        if (std::abs(v)>CAP) return false;
    }
    return true;
}

Key fingerprint(const State &s) {
    Key h=14695981039346656037ULL;
    for (auto &row:s) {
        h=(h^row.n)*1099511628211ULL;
        for (int i=0;i<row.n;i++) h=(h^std::uint32_t(row.x[i]))*1099511628211ULL;
    }
    return h;
}

bool same(const State &a,const State &b) {
    for (int i=0;i<N;i++)
        if (a[i].n!=b[i].n || !std::equal(a[i].x,a[i].x+a[i].n,b[i].x)) return false;
    return true;
}

// Keep paths that already explain individual values and paths whose outputs
// differ from the goal mostly by an unknown affine map.
double distance(const State &s,const State &goal,int depth,bool alternate) {
    double gap=0, mismatch=0, sx=0, sy=0, xx=0, yy=0, xy=0, count=0;
    double sequence=0, edge=0;
    for (int i=0;i<N;i++) {
        const auto &a=s[i], &b=goal[i];
        gap+=a.n-b.n;
        for (int j=0;j<b.n;j++) {
            double x=a.x[j], y=b.x[j];
            if (alternate) {
                // A later step may reverse the sequence or trim either end.
                int mirrored=a.n-1-j, aligned=a.n-b.n+j;
                if (y!=x && y!=a.x[mirrored] && y!=a.x[aligned]) sequence+=1;
                if (j>0) {
                    double dx=x-a.x[j-1], dy=y-b.x[j-1];
                    if (dx!=dy && dx!= -dy) edge+=1;
                }
            }
            sx+=x; sy+=y; xx+=x*x; yy+=y*y; xy+=x*y; count++;
            if (x!=y) mismatch+=0.45+std::min(1.,std::abs(x-y)/(1+std::abs(y)));
        }
    }
    double covariance=count*xy-sx*sy;
    double scale=(count*xx-sx*sx)*(count*yy-sy*sy);
    double corr=scale>0 ? std::min(1.,std::abs(covariance)/std::sqrt(scale)) : 0.;
    if (alternate) {
        return (sequence+0.45*edge+0.18*mismatch)/std::max(1.,count)
            +0.3*(1.-corr) + 0.006*gap;
    }
    return mismatch/std::max(1.,count)+(depth%3==0 ? 1.8 : 0.6)*(1.-corr)
        + (depth%2 ? 0.04 : 0.012)*gap;
}

struct Search {
    int limit, width, budget, alternate, steps=0;
    State goal;
    std::unordered_map<Key,Node> back;
    std::unordered_set<Key> seen;
    std::string result;
    bool tick() {
        if (steps==budget) return false;
        ++steps;
        return true;
    }
    void run(const State &start) {
        // A fingerprint collision may prune a branch, never approve an answer.
        Key target=fingerprint(goal);
        back.emplace(target,Node{goal,"",0,target});
        std::vector<Key> frontier{target};
        for (int level=0;level<(limit>5 ? 5 : 2);level++) {
            std::vector<Key> next;
            for (auto key:frontier) {
                const auto &node=back.at(key);
                for (int op:{0,2,3,7,23,18,4,5,8}) {
                    if (!tick()) return;
                    State prev=node.state;
                    if (!std::all_of(prev.begin(),prev.end(),[&](Row &r){return undo(r,op);})) continue;
                    Key k=fingerprint(prev);
                    if (back.emplace(k,Node{prev,char('a'+op)+node.path,0,k}).second)
                        next.push_back(k);
                }
            }
            frontier.swap(next);
        }
        std::vector<Node> beam{{start,"",0,fingerprint(start)}};
        for (int depth=1;depth<=limit && !beam.empty();depth++) {
            std::vector<Node> next;
            next.reserve(std::min(std::size_t(width)*24,beam.size()*24));
            for (const auto &node:beam) for (int op=0;op<24;op++) {
                if (!tick()) return;
                State state=node.state;
                bool ok=true;
                for (int i=0;i<N;i++) {
                    if (!apply(state[i],op) || state[i].n<goal[i].n || (!state[i].n && goal[i].n)) {
                        ok=false;
                        break;
                    }
                    if (depth==limit && (state[i].n!=goal[i].n ||
                            !std::equal(state[i].x,state[i].x+state[i].n,goal[i].x))) {
                        ok=false;
                        break;
                    }
                }
                if (!ok) continue;
                Key k=fingerprint(state);
                auto it=back.find(k);
                if (it!=back.end() && depth+int(it->second.path.size())<=limit && same(state,it->second.state)) {
                    std::string hit=node.path+char('a'+op)+it->second.path;
                    if (result.empty() || hit.size()<result.size()) result=hit;
                    if (int(hit.size())==depth) return;
                }
                if (depth>=limit || (!result.empty() && depth+1>=int(result.size()))) continue;
                if (!seen.insert(k).second) continue;
                next.push_back({state,node.path+char('a'+op),distance(state,goal,depth,alternate),k});
            }
            if (!result.empty() && depth+1>=int(result.size())) break;
            auto order=[](const Node &a,const Node &b){
                return a.score==b.score ? a.key<b.key : a.score<b.score;
            };
            auto last=next.begin()+std::min(next.size(),std::size_t(width));
            std::partial_sort(next.begin(),last,next.end(),order);
            next.erase(last,next.end());
            beam.swap(next);
        }
    }
};

bool read(State &s) {
    for (auto &r:s) {
        if (!(std::cin>>r.n) || r.n<0 || r.n>L) return false;
        for (int i=0;i<r.n;i++)
            if (!(std::cin>>r.x[i]) || r.x[i]< -CAP || r.x[i]>CAP) return false;
    }
    return true;
}
}

int main() {
    std::ios::sync_with_stdio(false);
    Search q{};
    State start{};
    if (!(std::cin>>q.limit>>q.width>>q.budget>>q.alternate) || q.alternate<0 || q.alternate>1 || q.limit<1 || q.limit>25 ||
        q.width<1 || q.width>12000 || q.budget<1 || q.budget>4000000 ||
        !read(start) || !read(q.goal)) return 2;
    q.run(start);
    std::cout << q.steps;
    for (char c:q.result) std::cout << ' ' << c-'a';
    std::cout << '\n';
}
