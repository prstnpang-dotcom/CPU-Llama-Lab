#include "cpulab/linear_kernel.hpp"
#include <stdexcept>
#include <iostream>
int main(){try{float a[]={1,2,3},b[]={4,5,6};const float* x[]={a,b};float weights[]={7,9,11,8,10,12},o1[2],o2[2];float* y[]={o1,o2};
 for(auto version:{cpulab::KernelVersion::legacy_v1,cpulab::KernelVersion::decode_fallback_v2})for(bool tiled:{false,true})for(size_t tile:{16,32,64}){cpulab::linear_kernel(x,2,weights,3,2,y,tiled,tile,version);if(o1[0]!=58||o1[1]!=64||o2[0]!=139||o2[1]!=154)throw std::runtime_error("hand matrix mismatch");cpulab::KernelScratch scratch;cpulab::linear_kernel(x,1,weights,3,2,y,tiled,tile,version,&scratch);if(o1[0]!=58||o1[1]!=64)throw std::runtime_error("M1 mismatch");}
 bool rejected=false;try{cpulab::linear_kernel(x,0,weights,3,2,y,false,32,cpulab::KernelVersion::legacy_v1);}catch(...){rejected=true;}if(!rejected)throw std::runtime_error("empty accepted");std::cout<<"PASS hand matrix, ragged tile edges, M1, both kernel versions\n";return 0;
}catch(const std::exception& e){std::cerr<<e.what();return 1;}}
