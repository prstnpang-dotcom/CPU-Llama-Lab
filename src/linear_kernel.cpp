#include "cpulab/linear_kernel.hpp"
#include <algorithm>
#include <stdexcept>
namespace cpulab {
const char* kernel_name(KernelVersion v){return v==KernelVersion::legacy_v1?"legacy-tiled-v1":"decode-fallback-v2";}
void linear_kernel(const float*const* x,size_t m,const float* w,size_t width,size_t rows,float*const* y,bool tiled,size_t tile,KernelVersion version,KernelScratch* external){
 if(!m||!width||!rows||!x||!w||!y||(tile!=16&&tile!=32&&tile!=64))throw std::invalid_argument("linear kernel shape/tile");
#ifdef CPULAB_DOUBLE_ACCUM
 using Accumulator=double;
#else
 using Accumulator=float;
#endif
 if(m==1&&(!tiled||version==KernelVersion::decode_fallback_v2)){for(size_t i=0;i<rows;++i){Accumulator sum=0;for(size_t k=0;k<width;++k)sum+=static_cast<Accumulator>(w[i*width+k])*x[0][k];y[0][i]=static_cast<float>(sum);}return;}
 KernelScratch local;auto& storage=external?*external:local;
#ifdef CPULAB_DOUBLE_ACCUM
 auto& sums=storage.fp64;
#else
 auto& sums=storage.fp32;
#endif
 if(!tiled){sums.resize(m);for(size_t i=0;i<rows;++i){std::fill(sums.begin(),sums.end(),Accumulator(0));for(size_t k=0;k<width;++k){const Accumulator wk=w[i*width+k];for(size_t t=0;t<m;++t)sums[t]+=wk*x[t][k];}for(size_t t=0;t<m;++t)y[t][i]=static_cast<float>(sums[t]);}return;}
 sums.resize(tile*tile);
 for(size_t tb=0;tb<m;tb+=tile)for(size_t ob=0;ob<rows;ob+=tile){size_t mt=std::min(tile,m-tb),nt=std::min(tile,rows-ob);
 if(version==KernelVersion::legacy_v1)std::fill(sums.begin(),sums.end(),Accumulator(0));else for(size_t t=0;t<mt;++t)std::fill_n(sums.begin()+t*tile,nt,Accumulator(0));
 for(size_t k=0;k<width;++k)for(size_t j=0;j<nt;++j){const Accumulator wk=w[(ob+j)*width+k];for(size_t t=0;t<mt;++t)sums[t*tile+j]+=wk*x[tb+t][k];}
 for(size_t t=0;t<mt;++t)for(size_t j=0;j<nt;++j)y[tb+t][ob+j]=static_cast<float>(sums[t*tile+j]);}
}
}
