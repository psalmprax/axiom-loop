// Compiled after the unchanged primitive interpreter and search in frontier.cpp.
namespace {
struct Prefix {
    int parent, op, epoch = -1;
    Row row{};
    bool ok = false;
};
struct Library {
    std::vector<Prefix> trie{{-1, -1}};
    std::vector<int> ends;
    std::vector<std::string> programs;
    bool load(int size) {
        std::unordered_map<std::string,int> ids;
        for (int i=0;i<size;i++) {
            std::string p;
            if (!(std::cin>>p) || p.empty() || p.size()>5) return false;
            int parent = 0;
            for (std::size_t j=0;j<p.size();j++) {
                if (p[j]<'a' || p[j]>'x') return false;
                auto it=ids.emplace(p.substr(0,j+1),int(trie.size()));
                if (it.second) trie.push_back(Prefix{parent,p[j]-'a'});
                parent=it.first->second;
            }
            ends.push_back(parent);
            programs.push_back(p);
        }
        return true;
    }
    bool compute(int id,int epoch,int need,int &work) {
        auto &v=trie[id];
        if (v.epoch==epoch) return v.ok;
        v.epoch=epoch;
        if (!compute(v.parent,epoch,need,work)) return v.ok=false;
        v.row=trie[v.parent].row;
        work++;
        return v.ok=apply(v.row,v.op) && v.row.n>=need;
    }
    int find(State &s,State &goal,int epoch,int &work) {
        int first=0;
        for (int i=1;i<N;i++) if (goal[i].n>goal[first].n) first=i;
        std::swap(s[0],s[first]);
        std::swap(goal[0],goal[first]);
        trie[0].row=s[0];
        trie[0].epoch=epoch;
        trie[0].ok=true;
        for (int i=0;i<int(ends.size());i++) {
            if (!compute(ends[i],epoch,goal[0].n,work)) continue;
            const auto &r=trie[ends[i]].row;
            if (r.n!=goal[0].n || !std::equal(r.x,r.x+r.n,goal[0].x)) continue;
            bool hit=true;
            for (int k=1;k<N && hit;k++) {
                Row v=s[k];
                for (auto c:programs[i]) {
                    ++work;
                    if (!apply(v,c-'a') || v.n<goal[k].n) {hit=false;break;}
                }
                if (v.n!=goal[k].n || !std::equal(v.x,v.x+v.n,goal[k].x)) hit=false;
            }
            if (hit) return i;
        }
        return -1;
    }
};
}
int main() {
    std::ios::sync_with_stdio(false);
    int size, count, fallback;
    Library lib;
    if (!(std::cin>>size>>count>>fallback) || size<0 || size>100000 || count<1 ||
        count>10000 || fallback<0 || fallback>1 || !lib.load(size)) return 2;
    for (int i=0;i<count;i++) {
        State s{};
        Search q{};
        if (!read(s) || !read(q.goal)) return 2;
        int work=0;
        int hit=lib.find(s,q.goal,i,work);
        if (hit>=0) q.result=lib.programs[hit];
        else if (fallback) {
            q.limit=5;
            q.width=4096;
            q.budget=500000;
            q.run(s);
        }
        std::cout << work+q.steps << ' ' << (hit<0 ? size : hit+1);
        for (auto c:q.result) std::cout << ' ' << c-'a';
        std::cout << '\n';
    }
}
