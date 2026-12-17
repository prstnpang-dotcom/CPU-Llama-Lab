#include "cpulab/ops.hpp"
#include <cmath>
#include <iostream>
#include <stdexcept>
#include <limits>
void close(float a,float b){if(!std::isfinite(a)||!std::isfinite(b)||std::abs(a-b)>1e-5f)throw std::runtime_error("numeric mismatch");}
int main(){try{
 bool rejected=false;try{close(std::numeric_limits<float>::quiet_NaN(),1);}catch(...){rejected=true;}if(!rejected)throw std::runtime_error("NaN assertion accepted");
 rejected=false;try{cpulab::rmsnorm({3e38f},{1},1e-5f);}catch(...){rejected=true;}if(!rejected)throw std::runtime_error("overflow accepted");
 std::vector<float> multi={1,2,3,4,5,6,7,8};auto original=multi;cpulab::rope(multi,2,7,100000);
 for(size_t h=0;h<2;++h)for(size_t i=0;i<2;++i){double angle=7/std::pow(100000.0,2.0*i/4);size_t a=h*4+i,b=a+2;close(multi[a],float(original[a]*std::cos(angle)-original[b]*std::sin(angle)));close(multi[b],float(original[b]*std::cos(angle)+original[a]*std::sin(angle)));}
 auto r=cpulab::rmsnorm({3,4},{1,2},1e-5f);close(r[0],3/std::sqrt(12.5f+1e-5f));close(r[1],8/std::sqrt(12.5f+1e-5f));
 auto y=cpulab::swiglu({0,1,-100},{5,2,1});close(y[0],0);close(y[1],2/(1+std::exp(-1.0f)));close(y[2],0);
 std::vector<float> v={1,2,3,4};cpulab::rope(v,1,0,100000);for(int i=0;i<4;++i)close(v[i],float(i+1));
 cpulab::rope(v,1,1,100000);close(v[0],std::cos(1.0f)-3*std::sin(1.0f));close(v[2],3*std::cos(1.0f)+std::sin(1.0f));
 auto p=cpulab::softmax({1000,1000});close(p[0],0.5f);close(p[1],0.5f);
 std::cout<<"ops checks passed\n";return 0;
}catch(const std::exception& e){std::cerr<<e.what();return 1;}}
