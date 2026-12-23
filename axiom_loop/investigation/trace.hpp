// Study only. Follow the source program's own intermediate states through the beam.
// The states are an oracle: they are read after the task, never used by normal builds,
// and change the search only when keep>0 (an upper bound for any ranking of states).
struct Trace {
    std::vector<State> path;              // states after 1..k source operations
    int keep = 0, salt = 0;               // keep: per mille of levels at which source states are kept
    bool read_path() {
        int k;
        if (!(std::cin >> keep >> salt >> k) || keep<0 || keep>1000 || salt<0 || k<1 || k>100) return false;
        path.resize(k);
        for (auto &s:path) if (!read(s)) return false;
        return true;
    }
    int find(const State &s) const {      // the furthest source state equal to s, counted from 1; 0 if none
        for (int k=int(path.size()); k>0; --k) if (same(path[k-1],s)) return k;
        return 0;
    }
    bool kept_at(int depth) const {
        std::uint64_t h=(std::uint64_t(salt)*1000003u+depth)*0x9E3779B97F4A7C15ull;
        h^=h>>31; h*=0xBF58476D1CE4E5B9ull; h^=h>>29;
        return int(h%1000)<keep;
    }
};
