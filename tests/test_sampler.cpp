#include "cpulab/sampler.hpp"
#include <iostream>
#include <stdexcept>
int main(){try{std::mt19937 rng(123);if(cpulab::sample({1,2,2},0,0,rng)!=1)throw std::runtime_error("greedy tie");for(int i=0;i<100;++i){if(cpulab::sample({1,3,2},1,1,rng)!=1)throw std::runtime_error("top1");if(cpulab::sample({1,3,2},1,2,rng)==0)throw std::runtime_error("top2 support");}if(cpulab::sample({1},1,100,rng)!=0)throw std::runtime_error("large k clamp");bool bad=false;try{cpulab::sample({1},-1,0,rng);}catch(...){bad=true;}if(!bad)throw std::runtime_error("negative temperature");std::cout<<"sampling checks passed\n";return 0;}catch(const std::exception& e){std::cerr<<e.what();return 1;}}
