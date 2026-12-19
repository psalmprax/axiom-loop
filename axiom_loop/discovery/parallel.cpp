// Compiled with the pinned frontier interpreter and the short-program library.
#include <atomic>
#include <thread>
struct Reply {
    int work=0, rank=0;
    std::string answer;
};
int main() {
    std::ios::sync_with_stdio(false);
    int size,count,fallback;
    Library initial;
    if (!(std::cin>>size>>count>>fallback) || size<0 || size>100000 || count<1 ||
        count>10000 || fallback<0 || fallback>1 || !initial.load(size)) return 2;
    std::vector<State> tasks(count), goals(count);
    for (int i=0;i<count;i++) if (!read(tasks[i]) || !read(goals[i])) return 2;
    std::vector<Reply> results(count);
    std::atomic<int> cursor{0};
    // Each worker owns a prefix cache. Larger claims amortize scheduling on easy rows.
    auto worker=[&]() {
        Library lib=initial;
        int grain=4;
        for (;;) {
            int begin=cursor.fetch_add(grain);
            if (begin>=count) break;
            int end=std::min(count,begin+grain);
            long long work=0;
            for (int i=begin;i<end;i++) {
                Search q{};
                q.goal=goals[i];
                auto &out=results[i];
                int hit=lib.find(tasks[i],q.goal,i,out.work);
                if (hit>=0) out.answer=lib.programs[hit];
                else if (fallback) {
                    q.limit=5;
                    q.width=4096;
                    q.budget=500000;
                    q.run(tasks[i]);
                    out.answer=q.result;
                    out.work+=q.steps;
                }
                out.rank=(hit<0 ? size : hit+1);
                work+=out.work;
            }
            grain=int(std::clamp(24000LL*(end-begin)/std::max(1LL,work),1LL,32LL));
        }
    };
    std::vector<std::thread> pool;
    int threads=std::min(WORKERS,(count+127)/128);
    for (int j=1;j<threads;j++) pool.emplace_back(worker);
    worker();
    for (auto &t:pool) t.join();
    for (const auto &out:results) {
        std::cout << out.work << ' ' << out.rank;
        for (auto c:out.answer) std::cout << ' ' << c-'a';
        std::cout << '\n';
    }
}
