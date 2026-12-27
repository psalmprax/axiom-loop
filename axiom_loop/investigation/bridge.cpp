// Use the same bounded primitives, not a second hand-coded list language.
#include "frontier_impl.hpp"
#include <map>
#include <numeric>
#include <queue>
#include <ctime>
#include <cstdlib>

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
    long cpu_us=0; std::clock_t cpu_start=0;
    bool expired() const { return cpu_us>0 && double(std::clock()-cpu_start)*1000000.0/CLOCKS_PER_SEC>=cpu_us; }
    std::unordered_map<Key,std::vector<Ending>> index;
    std::unordered_map<Key,std::vector<Ending>> diff_index;
    std::unordered_map<Key,std::vector<Ending>> sorted_index;
    std::unordered_map<Key,std::vector<Ending>> nonneg_index;
    std::vector<Word> answers;
    std::vector<std::pair<State,Word>> anchors;
    std::unordered_set<Word> known;
    std::vector<Word> macros;
    // 2-layer ReLU MLP (16 -> 32 -> 1 value + 24 op-policy logits).
    std::array<std::array<double,16>,32> mlp_w1{};
    std::array<double,32> mlp_b1{};
    std::array<double,32> mlp_wv{};
    double mlp_bv = 0.0;
    std::array<std::array<double,32>,24> mlp_wp{};
    std::array<double,24> mlp_bp{};
    std::array<double,32> mlp_hidden(const std::array<double,16> &f) const {
        std::array<double,32> h{};
        for(int i=0;i<32;i++) {
            double z = mlp_b1[i];
            for(int k=0;k<16;k++) z += mlp_w1[i][k] * f[k];
            h[i] = z > 0.0 ? z : 0.0;
        }
        return h;
    }
    double mlp_value(const State &s, const State &target, int depth, int lim) const {
        auto h = mlp_hidden(state_features(s, target, depth, lim));
        double v = mlp_bv;
        for(int i=0;i<32;i++) v += mlp_wv[i] * h[i];
        return v;
    }
    double mlp_anchor_value(const State &s, int depth) const {
        double best = mlp_value(s, goal, depth, limit);
        for(const auto &a:anchors) {
            if(depth + int(a.second.size()) > limit) continue;
            double v = mlp_value(s, a.first, depth, limit) + 0.04 * double(a.second.size());
            if(v < best) best = v;
        }
        return best;
    }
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
    static inline int smooth3_min_ops(int m) {
        if (m == 0) return -1;
        unsigned int u = m < 0 ? unsigned(-m) : unsigned(m);
        int ops = 0;
        while ((u & 1u) == 0u) { u >>= 1u; ++ops; }
        while (u % 3u == 0u) { u /= 3u; ++ops; }
        if (u != 1u || ops > 10) return -1;
        return ops;
    }
    static inline bool is_qr_candidate(int v) {
        if (v < 0) return false;
        // Exact quadratic residue filter mod 8 ({0,1,4}), mod 3 ({0,1}), mod 5 ({0,1,4}).
        if (((0x13u >> (unsigned(v) & 7u)) & 1u) == 0u) return false;
        if (v % 3 == 2) return false;
        int r5 = v % 5;
        return r5 == 0 || r5 == 1 || r5 == 4;
    }
    // D(m*x+b) = m*D(x). Compare adjacent differences directly. Each
    // example loses its own offset, but all examples share one scale.
    // Empty and singleton inputs both yield an empty difference row.
    static Signature diff_signature(const State &s, bool prefix) {
        int g=0, sign=1;
        auto value = [prefix](const Row &r, int j) {
            return prefix ? r.x[j+1]-r.x[j] : r.x[j];
        };
        for(const auto &r:s) for(int j=0;j<r.n-int(prefix);++j) {
            const int d=value(r,j); // bounded by 2*CAP, within int
            if(!g && d) sign=d<0 ? -1 : 1;
            g=std::gcd(g,d);
        }
        const int unit=g ? sign*g : 1;
        Key h=14695981039346656037ULL;
        for(const auto &r:s) {
            int n=std::max(0,r.n-int(prefix));
            h=(h^n)*1099511628211ULL;
            for(int j=0;j<n;++j)
                h=(h^std::uint32_t(value(r,j)/unit))*1099511628211ULL;
        }
        return {h,0,unit};
    }
    static bool is_all_sorted(const State &s) {
        for (const auto &r : s)
            for (int j = 1; j < r.n; j++)
                if (r.x[j] < r.x[j - 1]) return false;
        return true;
    }
    static bool is_all_nonneg(const State &s) {
        for (const auto &r : s)
            for (int j = 0; j < r.n; j++)
                if (r.x[j] < 0) return false;
        return true;
    }
    static bool has_dup(const State &s) {
        for (const auto &r : s)
            for (int i = 0; i < r.n; i++)
                for (int j = i + 1; j < r.n; j++)
                    if (r.x[i] == r.x[j]) return true;
        return false;
    }
    void backwards() {
        std::vector<std::pair<State,Word>> frontier{{goal,""}};
        std::unordered_set<Key> seen{fingerprint(goal)};
        std::vector<std::pair<State,Word>> diff_seeds;
        for(int d=0;d<=std::min(5,limit);d++) {
            std::vector<std::pair<State,Word>> next;
            for(auto &item:frontier) {
                auto k=signature(item.first);
                index[use_bridge ? k.key : fingerprint(item.first)].push_back({k,item.second});
                if((mode==7 || mode==8 || mode==9 || mode==10) && use_bridge) {
                    if(is_all_sorted(item.first)) sorted_index[k.key].push_back({k,item.second});
                    if(is_all_nonneg(item.first)) nonneg_index[k.key].push_back({k,item.second});
                    if(d<=2 && diff_seeds.size()<256) diff_seeds.push_back(item);
                }
                if(mode>=3 && d<=2 && anchors.size()<14 &&
                    std::none_of(anchors.begin(),anchors.end(),[&](const auto &a){
                        return signature(a.first).key==k.key;
                    })) anchors.push_back(item);
                if(d==5 || d==limit) continue;
                for(int op:{0,2,3,4,5,7,8,18,23}) {
                    if(steps>=budget/5 || ((steps&127)==0 && expired())) break;
                    ++steps;
                    if((mode==7 || mode==8 || mode==9 || mode==10) && op==8) {
                        bool qr_ok=true;
                        for(const auto &r : item.first)
                            for(int j=0;j<r.n;j++)
                                if(!is_qr_candidate(r.x[j])) { qr_ok=false; break; }
                        if(!qr_ok) continue;
                    }
                    State prev=item.first;
                    if(!std::all_of(prev.begin(),prev.end(),[&](Row &r){return undo(r,op);})) continue;
                    if(seen.insert(fingerprint(prev)).second)
                        next.emplace_back(prev,char(97+op)+item.second);
                }
            }
            frontier.swap(next);
        }
        // In mode 7, add translation-invariant difference (op 21) endings in a separate
        // diff_index AFTER the core backward pass so mode-4 anchors & index are untouched.
        if((mode==7 || mode==8 || mode==9 || mode==10) && use_bridge) {
            int diff_cap = steps + budget / 25;
            for(const auto &item : diff_seeds) {
                if(steps >= diff_cap || steps >= budget / 4) break;
                if(item.second.size() + 1 > size_t(limit)) continue;
                ++steps;
                auto kd = diff_signature(item.first,false);
                diff_index[kd.key].push_back({kd, char(97+21) + item.second});
            }
        }
    }
    void try_candidate(const Word &candidate, const Word &bridge_word) {
        if(candidate.empty() || candidate.size()>size_t(limit) || !known.insert(candidate).second) return;
        State check=start;
        bool ok=true;
        for(char ch:candidate) {
            for(auto &r:check) if(!apply(r,ch-'a')) {ok=false;break;}
            if(!ok) break;
        }
        if(ok && same(check,goal)) {
            if(!bridge_word.empty()) ++meetings;
            if(mode>=4)retain(candidate);
            else answers.push_back(candidate);
        }
    }
    void join(const State &s,const Word &prefix,const std::map<Affine,Word> &words) {
        auto k=signature(s);
        if(lengths(s)) {
            auto it=index.find(use_bridge ? k.key : fingerprint(s));
            if(it!=index.end()) {
                for(const Ending &end:it->second) {
                    if(prefix.size()+end.path.size()>size_t(limit)) continue;
                    if(attempts==budget || ((attempts&127)==0 && expired())) return;
                    ++attempts;
                    if(end.sig.unit%k.unit) continue;
                    int m=end.sig.unit/k.unit;
                    if(mode==7 || mode==8 || mode==9 || mode==10) {
                        int m_ops=smooth3_min_ops(m);
                        if(m_ops<0 || prefix.size()+size_t(m_ops)+end.path.size()>size_t(limit)) continue;
                    }
                    auto b=std::int64_t(end.sig.origin)-std::int64_t(m)*k.origin;
                    if(std::abs(b)>60000 || (!use_bridge && (m!=1 || b))) continue;
                    auto word=words.find({m,int(b)});
                    if(word==words.end()) continue;
                    try_candidate(prefix+word->second+end.path, word->second);
                    if(answers.size()>=64) return;
                }
            }
        }
        // In mode 7, exact translation-invariant diff bridge + zero-branching one-step non-invertible
        // bridges into backward indices, guarded so extra bridges never starve core mode-4 attempts
        // or prematurely fill the 64-answer buffer before deeper paths are explored.
        if((mode==7 || mode==8 || mode==9 || mode==10) && use_bridge && answers.size()<48 && attempts < (budget * 3) / 4) {
            // All suffixes in diff_index preserve length after D.
            bool diff_lengths=!diff_index.empty();
            for(int i=0;i<N && diff_lengths;++i)
                diff_lengths=std::max(0,s[i].n-1)==goal[i].n;
            if(diff_lengths) {
                auto ks=diff_signature(s,true);
                auto dit=diff_index.find(ks.key);
                if(dit!=diff_index.end()) {
                    for(const Ending &end:dit->second) {
                        if(prefix.size()+end.path.size()>size_t(limit)) continue;
                        if(attempts >= (budget * 3) / 4 || answers.size()>=48) break;
                        ++attempts;
                        if(end.sig.unit%ks.unit) continue;
                        int m=end.sig.unit/ks.unit;
                        int m_ops=smooth3_min_ops(m);
                        if(m_ops<0 || prefix.size()+size_t(m_ops)+end.path.size()>size_t(limit)) continue;
                        auto w_scale=words.find({m,0});
                        if(w_scale!=words.end()) {
                            try_candidate(prefix+w_scale->second+end.path, w_scale->second);
                        }
                    }
                }
            }
            if(prefix.size()+1<=size_t(limit)) {
                auto try_bridge_op = [&](int op, const std::unordered_map<Key,std::vector<Ending>> &tbl) {
                    if(tbl.empty() || answers.size()>=48 || attempts >= (budget * 3) / 4) return;
                    State ss=s;
                    for(auto &r:ss) if(!apply(r, op)) return;
                    if(!lengths(ss)) return;
                    auto ks=signature(ss);
                    auto sit=tbl.find(ks.key);
                    if(sit==tbl.end()) return;
                    for(const Ending &end:sit->second) {
                        if(prefix.size()+1+end.path.size()>size_t(limit)) continue;
                        if(attempts >= (budget * 3) / 4 || answers.size()>=48) return;
                        ++attempts;
                        if(end.sig.unit%ks.unit) continue;
                        int m=end.sig.unit/ks.unit;
                        int m_ops=smooth3_min_ops(m);
                        if(m_ops<0 || prefix.size()+1+size_t(m_ops)+end.path.size()>size_t(limit)) continue;
                        auto b=std::int64_t(end.sig.origin)-std::int64_t(m)*ks.origin;
                        if(std::abs(b)>60000) continue;
                        auto word=words.find({m,int(b)});
                        if(word==words.end()) continue;
                        try_candidate(prefix+char(97+op)+word->second+end.path, word->second);
                    }
                };
                if(lengths(s)) {
                    if(!sorted_index.empty() && !is_all_sorted(s)) {
                        try_bridge_op(1, sorted_index);   // sort
                        try_bridge_op(19, sorted_index);  // scan_max
                    }
                    if(!nonneg_index.empty() && !is_all_nonneg(s)) {
                        try_bridge_op(9, nonneg_index);   // abs
                    }
                    try_bridge_op(6, index);              // floor-div2
                } else {
                    bool plus1=true, plus2=true, max2=true, max3=true;
                    for(int i=0;i<N;i++) {
                        if(s[i].n != goal[i].n + 1) plus1=false;
                        if(s[i].n != goal[i].n + 2) plus2=false;
                        if(goal[i].n > 2 || s[i].n < goal[i].n) max2=false;
                        if(goal[i].n > 3 || s[i].n < goal[i].n) max3=false;
                    }
                    if(plus1) {
                        try_bridge_op(16, index);         // drop_first
                        try_bridge_op(22, index);         // drop_last
                    }
                    if(plus2) try_bridge_op(17, index);   // drop_2
                    if(max2)  try_bridge_op(14, index);   // take_2
                    if(max3)  try_bridge_op(15, index);   // take_3
                    if(has_dup(s)) try_bridge_op(20, index); // dedup
                    // Exact 2-adic parity & sign-count pre-screen before filter bridges (zero false negatives).
                    bool ok_even=true, ok_odd=true, ok_pos=true, ok_neg=true;
                    for(int i=0;i<N;i++) {
                        int ce=0, co=0, cp=0, cn=0;
                        for(int j=0;j<s[i].n;j++) {
                            int v=s[i].x[j];
                            if((v & 1)==0) ++ce; else ++co;
                            if(v > 0) ++cp; else if(v < 0) ++cn;
                        }
                        if(ce != goal[i].n) ok_even=false;
                        if(co != goal[i].n) ok_odd=false;
                        if(cp != goal[i].n) ok_pos=false;
                        if(cn != goal[i].n) ok_neg=false;
                    }
                    if(ok_even) try_bridge_op(10, index);
                    if(ok_odd)  try_bridge_op(11, index);
                    if(ok_pos)  try_bridge_op(12, index);
                    if(ok_neg)  try_bridge_op(13, index);
                }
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
    static std::array<double,16> state_features(const State &s, const State &goal, int depth, int limit) {
        double gap_sum=0, exact_len=0, pref_mm=0, suff_mm=0, rev_mm=0, elem_tot=0;
        double ms_hit=0, lcs_hit=0, scorr_sum=0, scorr_n=0, sign_ok=0, par_ok=0;
        double sorted_both=0, mag_diff=0, exact_row=0, non_empty=0;
        for (int i=0;i<N;i++) {
            const auto &a=s[i], &b=goal[i];
            gap_sum += (a.n - b.n);
            if (a.n == b.n) exact_len += 1.0;
            if (a.n > 0) non_empty += 1.0;
            if (a.n == b.n && std::equal(a.x, a.x+a.n, b.x)) exact_row += 1.0;
            int ma=0, mb=0;
            bool sa_ord=true, sb_ord=true;
            int a_sign=0, b_sign=0, a_par=0, b_par=0;
            for (int j=0;j<a.n;j++) {
                ma = std::max(ma, std::abs(a.x[j]));
                if (j && a.x[j] < a.x[j-1]) sa_ord=false;
                a_sign |= (a.x[j]>0 ? 1 : (a.x[j]<0 ? 2 : 4));
                a_par |= ((std::abs(a.x[j])%2)==0 ? 1 : 2);
            }
            for (int j=0;j<b.n;j++) {
                mb = std::max(mb, std::abs(b.x[j]));
                if (j && b.x[j] < b.x[j-1]) sb_ord=false;
                b_sign |= (b.x[j]>0 ? 1 : (b.x[j]<0 ? 2 : 4));
                b_par |= ((std::abs(b.x[j])%2)==0 ? 1 : 2);
            }
            if ((a_sign & b_sign) == b_sign) sign_ok += 1.0;
            if ((a_par & b_par) == b_par) par_ok += 1.0;
            if (sa_ord && sb_ord) sorted_both += 1.0;
            mag_diff += std::abs(std::log1p(double(ma)) - std::log1p(double(mb)));
            if (b.n == 0) continue;
            elem_tot += b.n;
            int off = a.n - b.n;
            for (int j=0;j<b.n;j++) {
                if (j >= a.n || a.x[j] != b.x[j]) pref_mm += 1.0;
                if (off+j < 0 || off+j >= a.n || a.x[off+j] != b.x[j]) suff_mm += 1.0;
                int rj = a.n - 1 - j;
                if (rj < 0 || rj >= a.n || a.x[rj] != b.x[j]) rev_mm += 1.0;
            }
            // Multiset intersection count (exact for bounded length <= 12).
            bool used[L]{};
            for (int j=0;j<b.n;j++) {
                for (int k=0;k<a.n;k++) {
                    if (!used[k] && a.x[k] == b.x[j]) { used[k]=true; ms_hit += 1.0; break; }
                }
            }
            // Exact LCS length (O(a.n * b.n) <= 81 ops).
            int dp[L+1]{};
            for (int k=0;k<a.n;k++) {
                int prev_diag=0;
                for (int j=0;j<b.n;j++) {
                    int tmp=dp[j+1];
                    if (a.x[k]==b.x[j]) dp[j+1]=prev_diag+1;
                    else dp[j+1]=std::max(dp[j+1], dp[j]);
                    prev_diag=tmp;
                }
            }
            lcs_hit += dp[b.n];
            if (a.n == b.n && b.n >= 2) {
                int sa[L], sb[L];
                std::copy_n(a.x, a.n, sa); std::sort(sa, sa+a.n);
                std::copy_n(b.x, b.n, sb); std::sort(sb, sb+b.n);
                double sx=0, sy=0, xx=0, yy=0, xy=0;
                for (int j=0;j<b.n;j++) {
                    double vx=sa[j], vy=sb[j];
                    sx+=vx; sy+=vy; xx+=vx*vx; yy+=vy*vy; xy+=vx*vy;
                }
                double cov=b.n*xy - sx*sy;
                double sc=(b.n*xx - sx*sx)*(b.n*yy - sy*sy);
                scorr_sum += sc>0 ? (1.0 - std::min(1.0, std::abs(cov)/std::sqrt(sc))) : 1.0;
                scorr_n += 1.0;
            }
        }
        double denom = std::max(1.0, elem_tot);
        double mg = gap_sum / double(N);
        return {
            mg / 9.0,
            exact_len / double(N),
            mg / double(std::max(1, limit - depth + 1)),
            pref_mm / denom,
            suff_mm / denom,
            rev_mm / denom,
            ms_hit / denom,
            lcs_hit / denom,
            scorr_n > 0 ? (scorr_sum / scorr_n) : 1.0,
            sign_ok / double(N),
            par_ok / double(N),
            sorted_both / double(N),
            std::min(10.0, mag_diff / double(N)) / 10.0,
            exact_row / double(N),
            non_empty / double(N),
            1.0
        };
    }

    // Exact lower bound for alternate anchor distance. Dropping the
    // nonnegative correlation term permits early rejection only when
    // the partial sum is already strictly above the incumbent.
    static double bounded_alt(const State&s,const State&goal,double incumbent,double extra) {
        double gap=0,den=0, mismatch=0,sx=0,sy=0,xx=0,yy=0,xy=0,count=0,sequence=0,edge=0;
        for(int i=0;i<N;i++){gap+=s[i].n-goal[i].n;den+=goal[i].n;}
        den=std::max(1.,den);
        for(int i=0;i<N;i++){
            const auto&a=s[i],&b=goal[i];
            for(int j=0;j<b.n;j++){
                double x=a.x[j],y=b.x[j];int mirrored=a.n-1-j,aligned=a.n-b.n+j;
                if(y!=x && y!=a.x[mirrored] && y!=a.x[aligned])sequence+=1;
                if(j>0){double dx=x-a.x[j-1],dy=y-b.x[j-1];if(dx!=dy && dx!=-dy)edge+=1;}
                sx+=x;sy+=y;xx+=x*x;yy+=y*y;xy+=x*y;count++;
                if(x!=y)mismatch+=0.45+std::min(1.,std::abs(x-y)/(1+std::abs(y)));
            }
            if((sequence+0.45*edge+0.18*mismatch)/den+0.006*gap+extra>incumbent+1e-12)return incumbent;
        }
        double covariance=count*xy-sx*sy;double scale=(count*xx-sx*sx)*(count*yy-sy*sy);
        double corr=scale>0?std::min(1.,std::abs(covariance)/std::sqrt(scale)):0.;
        return (sequence+0.45*edge+0.18*mismatch)/std::max(1.,count)+0.3*(1.-corr)+0.006*gap+extra;
    }

    void run(const std::map<Affine,Word> &words) {
        cpu_start=std::clock();backwards();
        if(expired()) return;
        std::unordered_set<Key> seen;
        std::vector<Node> beam{{start,"",0,fingerprint(start)}};
        for(int depth=1;depth<=limit && !beam.empty();depth++) {
            std::vector<Node> next;
            std::vector<double> guided_scores;
            std::unordered_set<Key> generated;
            next.reserve(beam.size()*12);
            if(mode>=5) guided_scores.reserve(beam.size()*12);
            for(const Node &prev:beam) {
                std::array<double,24> logp{};
                if(mode==5 || mode==6) {
                    auto h = mlp_hidden(state_features(prev.state, goal, depth-1, limit));
                    double mx = -1e30;
                    for(int op=0;op<24;op++) {
                        double z = mlp_bp[op];
                        for(int i=0;i<32;i++) z += mlp_wp[op][i]*h[i];
                        logp[op]=z;
                        if(z>mx) mx=z;
                    }
                    double esum=0;
                    for(int op=0;op<24;op++) esum += std::exp(logp[op]-mx);
                    double lse = mx + std::log(std::max(1e-30, esum));
                    for(int op=0;op<24;op++) logp[op] -= lse;
                }
                for(int op=0;op<24;op++) {
                    if(steps>=budget || attempts>=budget || answers.size()>=64 || ((steps&127)==0 && expired())) return;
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
                    if(path.size()>size_t(limit)) continue;
                    join(state,path,words);
                    if(int(path.size())>=limit) continue;
                    double score=mode==9 ? 0 : distance(state,goal,int(path.size()),mode==1);
                    next.push_back({state,path,score,k});
                    if(mode==5 || mode==6) {
                        double gv = mlp_anchor_value(state, int(path.size()));
                        // Lower score is better: predicted remaining distance minus policy log-prob bonus.
                        guided_scores.push_back(gv - 0.12 * logp[op]);
                    }
                }
                if(mode==7 || mode==8 || mode==9 || mode==10) {
                    // Charge each attempted primitive, including a failed macro prefix.
                    for(const Word &mac:macros) {
                        if(prev.path.size()+mac.size()>size_t(limit)) continue;
                        if(steps>=budget || attempts>=budget || answers.size()>=64 || ((steps&127)==0 && expired())) return;
                        auto state=prev.state;
                        bool ok=true;
                        for(char ch:mac) {
                            if(steps>=budget) return;
                            ++steps;
                            for(int i=0;i<N;i++) if(!apply(state[i],ch-'a') || state[i].n<goal[i].n) {ok=false;break;}
                            if(!ok) break;
                        }
                        if(!ok || conflict(state)) continue;
                        Key k=fingerprint(state);
                        if(seen.count(k) || !generated.insert(k).second) continue;
                        auto path=prev.path+mac;
                        join(state,path,words);
                        if(int(path.size())>=limit) continue;
                        double score=distance(state,goal,int(path.size()),false);
                        next.push_back({state,path,score,k});
                    }
                }
            }
            auto order=[](const Node&a,const Node&b){
                return a.score==b.score ? a.path<b.path : a.score<b.score;
            };
            if(mode==9) {
                auto random_order=[](const Node&a,const Node&b){auto h=[](Key x){x^=x>>30;x*=0xbf58476d1ce4e5b9ULL;x^=x>>27;x*=0x94d049bb133111ebULL;return x^(x>>31);};return h(a.key)==h(b.key)?a.path<b.path:h(a.key)<h(b.key);};
                auto end=next.begin()+std::min(size_t(width),next.size());std::partial_sort(next.begin(),end,next.end(),random_order);next.erase(end,next.end());for(auto &node:next)seen.insert(node.key);
            } else if(mode==6) {
                // Pure learned execution-guided beam (ablation).
                for(size_t i=0;i<next.size();i++) next[i].score = guided_scores[i];
                const size_t count=std::min(size_t(width),next.size());
                auto end=next.begin()+count;
                std::partial_sort(next.begin(),end,next.end(),order);
                next.erase(end,next.end());
                for(auto &node:next) seen.insert(node.key);
            } else if(mode>=2) {
                // Competing distance families + optional learned execution-guided slice (mode 5).
                const size_t count=std::min(size_t(width),next.size());
                std::vector<Node> chosen;
                std::unordered_set<Key> selected;
                const int n_slices = (mode==5) ? 5 : ((mode==4 || mode==7 || mode==8 || mode==10) ? 4 : 3);
                const int n_fams = (mode==5) ? 4 : 3;
                // Preserve guided_scores aligned with original next index before sorting.
                std::vector<size_t> orig_idx(next.size());
                std::iota(orig_idx.begin(), orig_idx.end(), 0);
                std::vector<double> cur_score(next.size()),alt_cache(mode==10?next.size():0);
                for(int family=0;family<n_fams;++family) {
                    if(expired()) return;
                    for(size_t i=0;i<next.size();i++) {
                        const auto &node = next[i];
                        if(family==0) cur_score[i] = node.score;
                        else if(family==1) {cur_score[i] = distance(node.state,goal,depth,true);if(mode==10)alt_cache[i]=cur_score[i];}
                        else if(family==2 && mode>=3) {
                            double best=1e9;
                            for(const auto &a:anchors) {
                                if(node.path.size()+a.second.size()>size_t(limit)) continue;
                                if(mode==10)best=std::min(best,a.second.empty()?alt_cache[i]:bounded_alt(node.state,a.first,best,0.02*a.second.size()));
                                else best=std::min(best,distance(node.state,a.first,depth,true)+0.02*a.second.size());
                            }
                            cur_score[i] = best;
                        } else if(family==2 && mode==2) {
                            double match=0, gap=0;
                            for(int r=0;r<N;++r) {
                                gap+=node.state[r].n-goal[r].n;
                                if(node.state[r].n==goal[r].n &&
                                    std::equal(node.state[r].x,node.state[r].x+node.state[r].n,goal[r].x)) ++match;
                            }
                            cur_score[i] = distance(node.state,goal,depth,false)-.4*match+.1*gap;
                        } else if(family==3 && mode==5) {
                            cur_score[i] = guided_scores[i];
                        }
                    }
                    size_t take=(family+1)*count/n_slices;
                    if(mode==8 && depth<=5) take=(family+1)*count/5;
                    auto cmp=[&](size_t a,size_t b){return cur_score[a]==cur_score[b]?next[a].path<next[b].path:cur_score[a]<cur_score[b];};
                    if(mode==10 && family<n_fams-1)std::partial_sort(orig_idx.begin(),orig_idx.begin()+std::min(take,orig_idx.size()),orig_idx.end(),cmp);
                    else std::sort(orig_idx.begin(),orig_idx.end(),cmp);
                    for(size_t idx:orig_idx) {
                        if(chosen.size()>=take) break;
                        if(selected.insert(next[idx].key).second) chosen.push_back(next[idx]);
                    }
                }
                if(mode==4 || mode==5 || mode==7 || mode==8 || mode==10){
                    // Reserve the last slice for different intermediate length profiles and operators.
                    std::unordered_set<Key> families;
                    auto profile=[&](const Node &v){
                        if(mode==8) {Key h=14695981039346656037ULL;for(const auto &r:v.state){h=(h^r.n)*1099511628211ULL;unsigned eq=0,asc=0,desc=0;for(int j=1;j<r.n;j++){eq|=unsigned(r.x[j]==r.x[j-1])<<(j-1);asc|=unsigned(r.x[j]>r.x[j-1])<<(j-1);desc|=unsigned(r.x[j]<r.x[j-1])<<(j-1);}h=(h^eq)*1099511628211ULL;h=(h^std::min(asc,desc))*1099511628211ULL;h=(h^std::max(asc,desc))*1099511628211ULL;}return h;}
                        Key h=v.path.back();
                        for(auto &r:v.state)h=10*h+r.n;
                        return h;
                    };
                    for(const auto &v:chosen)families.insert(profile(v));
                    for(size_t idx:orig_idx){
                        if(chosen.size()>=count)break;
                        if(families.insert(profile(next[idx])).second && selected.insert(next[idx].key).second)
                            chosen.push_back(next[idx]);
                    }
                    for(size_t idx:orig_idx){
                        if(chosen.size()>=count)break;
                        if(selected.insert(next[idx].key).second)chosen.push_back(next[idx]);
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

int main(int argc,char** argv) {
    long cpu_us=0; if(argc==3 && std::string(argv[1])=="--cpu-us") {cpu_us=std::strtol(argv[2],nullptr,10);if(cpu_us<1000 || cpu_us>10000000)return 2;} else if(argc!=1)return 2;
    const auto words=dictionary();
    int count;
    if(!(std::cin>>count) || count<1 || count>10000) return 2;
    for(int i=0;i<count;i++) {
        Trial t;t.cpu_us=cpu_us;
        if(!(std::cin>>t.width>>t.limit>>t.budget>>t.use_bridge>>t.mode)
            || t.width<1 || t.width>4096 || t.limit<1 || t.limit>25
            || t.budget<100 || t.budget>6000000 || t.use_bridge<0 || t.use_bridge>1
            || t.mode<0 || t.mode>10 || !read(t.start) || !read(t.goal)) return 2;
        if(t.mode==5 || t.mode==6) {
            for(int i=0;i<32;i++) for(int k=0;k<16;k++)
                if(!(std::cin>>t.mlp_w1[i][k]) || !std::isfinite(t.mlp_w1[i][k])) return 2;
            for(int i=0;i<32;i++) if(!(std::cin>>t.mlp_b1[i]) || !std::isfinite(t.mlp_b1[i])) return 2;
            for(int i=0;i<32;i++) if(!(std::cin>>t.mlp_wv[i]) || !std::isfinite(t.mlp_wv[i])) return 2;
            if(!(std::cin>>t.mlp_bv) || !std::isfinite(t.mlp_bv)) return 2;
            for(int op=0;op<24;op++) for(int i=0;i<32;i++)
                if(!(std::cin>>t.mlp_wp[op][i]) || !std::isfinite(t.mlp_wp[op][i])) return 2;
            for(int op=0;op<24;op++) if(!(std::cin>>t.mlp_bp[op]) || !std::isfinite(t.mlp_bp[op])) return 2;
        }
        if(t.mode==7) {
            int nm=0;
            if(!(std::cin>>nm) || nm<0 || nm>32) return 2;
            t.macros.resize(nm);
            for(int j=0;j<nm;j++) {
                if(!(std::cin>>t.macros[j]) || t.macros[j].size()<2 || t.macros[j].size()>4) return 2;
                for(char ch:t.macros[j]) if(ch<'a' || ch>'x') return 2;
            }
        }
        t.run(words);
        if(t.mode>=4)std::stable_sort(t.answers.begin(),t.answers.end(),
            [](const Word&a,const Word&b){return a.size()<b.size();});
        std::cout<<t.steps<<' '<<t.attempts<<' '<<t.meetings;
        for(auto &p:t.answers) std::cout<<' '<<p;
        std::cout<<'\n';
    }
}
