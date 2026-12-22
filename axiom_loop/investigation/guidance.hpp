// Study-only checkpoint estimates. No target can veto an exact match.
struct Guidance {
    bool reverse = true, enabled = false;
    double targets[4][N][5]{};
    bool read_targets() {
        int variant;
        if (!(std::cin >> variant) || variant < 0 || variant > 2) return false;
        reverse = variant != 0;
        enabled = variant == 2;
        for (auto &step:targets) for (auto &row:step) for (double &x:row)
            if (!(std::cin >> x) || !std::isfinite(x) || x < 0 || x > 1) return false;
        return true;
    }
    double penalty(const State &state, int length) const {
        int at = std::clamp((length + 2)/5, 1, 4)-1;
        double error = 0;
        for (int i=0; i<N; ++i) {
            const auto &r=state[i];
            int pos=0, even=0, peak=0, asc=1;
            for (int j=0; j<r.n; ++j) {
                pos += r.x[j]>=0;
                even += r.x[j]%2==0;
                peak = std::max(peak, std::abs(r.x[j]));
                if (j && r.x[j]<r.x[j-1]) asc=0;
            }
            const double n=std::max(r.n,1);
            const double f[]={r.n/12.,pos/n,even/n,std::min(1.,std::log2(1.+peak)/10.),double(asc)};
            for (int j=0; j<5; ++j) error += std::abs(f[j]-targets[at][i][j]);
        }
        return 2.*error/(5*N);
    }
};
