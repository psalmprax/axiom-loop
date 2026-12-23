// Budgeted whole-word repair. Each primitive application to a five-row
// panel counts as one evaluation. Only public examples influence fitness.
#include "frontier_impl.hpp"
#include <random>
#include <set>
namespace {
struct Candidate {
    std::string word;
    double score;
    int exact;
};
struct Trial {
    State start{},goal{};
    int width=0,limit=0,budget=0,steps=0;
    std::mt19937 rng{0};
    std::vector<Candidate> bank;
    std::unordered_set<std::string> seen;
    std::vector<std::string> answers;
    void evaluate(const std::string &word) {
        if(answers.size()>=64||word.empty()||word.size()>size_t(limit)||!seen.insert(word).second)return;
        State s=start;
        for(char op:word){
            if(steps>=budget)return;
            ++steps;
            for(int i=0;i<N;i++) if(!apply(s[i],op-'a') || s[i].n<goal[i].n)return;
        }
        int exact=0;
        for(int i=0;i<N;i++) if(s[i].n==goal[i].n &&
            std::equal(s[i].x,s[i].x+s[i].n,goal[i].x)) ++exact;
        if(exact==N) {
            answers.push_back(word);
            return;
        }
        double score=distance(s,goal,int(word.size()),false)-0.25*exact+0.006*word.size();
        bank.push_back({word,score,exact});
    }
    void trim(){
        auto byscore=[](const Candidate&a,const Candidate&b){
            return a.score==b.score ? a.word<b.word : a.score<b.score;
        };
        std::sort(bank.begin(),bank.end(),byscore);
        if(bank.size()<=size_t(width))return;
        // Reserve half for different lengths and exact-row counts; avoid
        // eliminating every lineage behind one deceptively close solution.
        std::set<std::pair<size_t,int>> families;
        std::unordered_set<std::string> retained;
        std::vector<Candidate> output;
        for(int i=0;i<width/2;i++){
            output.push_back(bank[i]); retained.insert(bank[i].word);
            families.emplace(bank[i].word.size(),bank[i].exact);
        }
        for(const auto &c:bank) if(output.size()<size_t(width) &&
            families.emplace(c.word.size(),c.exact).second && retained.insert(c.word).second)output.push_back(c);
        for(const auto &c:bank) if(output.size()<size_t(width) && retained.insert(c.word).second)output.push_back(c);
        bank.swap(output);
    }
    char op(){return char('a'+rng()%24);}
    std::string mutate(){
        if(bank.empty()||rng()%16==0){
            std::string w;
            int n=1+rng()%std::min(limit,12);
            while(n--)w+=op();
            return w;
        }
        auto w=bank[rng()%bank.size()].word;
        auto at=rng()%w.size();
        switch(rng()%5){
            case 0: w[at]=op();break;
            case 1: if(w.size()<size_t(limit))w.insert(w.begin()+at,op());break;
            case 2: if(w.size()>1)w.erase(w.begin()+at);break;
            case 3: if(w.size()>1)std::swap(w[at],w[rng()%w.size()]);break;
            default:{
                const auto &v=bank[rng()%bank.size()].word;
                w=w.substr(0,at)+v.substr(rng()%v.size());
                if(w.size()>size_t(limit))w.resize(limit);
            }
        }
        return w;
    }
    void run(){
        for(int op=0;op<24;op++)evaluate(std::string(1,'a'+op));
        for(int a=0;a<24;a++)for(int b=0;b<24;b++)evaluate(std::string{char('a'+a),char('a'+b)});
        trim();
        // Attempts bound covers invalid/duplicate mutations as well as DSL work.
        for(int i=0;i<budget*2 && steps<budget && answers.size()<64;++i){
            evaluate(mutate());
            if(i%128==127)trim();
        }
    }
};
}
int main(){
    int count;if(!(std::cin>>count)||count<1||count>10000)return 2;
    for(int i=0;i<count;++i){
        Trial t;unsigned seed;
        if(!(std::cin>>t.width>>t.limit>>t.budget>>seed)||t.width<2||t.width>4096||
            t.limit<1||t.limit>25||t.budget<100||t.budget>6000000||!read(t.start)||!read(t.goal))return 2;
        t.rng.seed(seed);t.run();
        std::cout<<t.steps;
        for(const auto &w:t.answers)std::cout<<' '<<w;
        std::cout<<'\n';
    }
}
