// Contiguous dense signed posterior delta update. Each output independent.
// Build with -O3 -fopenmp -fPIC -shared. Distinct in/out buffers required.
#include <cstddef>
#include <cstdint>
#include <cmath>

extern "C" int qwp_xor_delta(const double* src,double* dst,std::size_t n,
                             const uint32_t* masks,const double* p,std::size_t k) {
    if(!src || !dst || src==dst || !masks || !p || !n || (n&(n-1)) || k<1 || k>256) return 1;
    for(std::size_t j=0;j<k;j++) if(masks[j]>=n || !std::isfinite(p[j])) return 2;
    #pragma omp parallel for schedule(static)
    for(std::size_t i=0;i<n;i++) {
        double v=0;
        for(std::size_t j=0;j<k;j++) v+=p[j]*src[i^masks[j]];
        dst[i]=v;
    }
    return 0;
}
