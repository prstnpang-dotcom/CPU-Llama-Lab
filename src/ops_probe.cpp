#include "cpulab/ops.hpp"
#include <iostream>
#include <iomanip>
void emit(const char* name,const std::vector<float>& v,bool comma){if(comma)std::cout<<",";std::cout<<"\""<<name<<"\":[";for(size_t i=0;i<v.size();++i){if(i)std::cout<<",";std::cout<<v[i];}std::cout<<"]";}
int main(){std::cout<<std::setprecision(9)<<"{";emit("rmsnorm",cpulab::rmsnorm({1,-2,3,-4},{1,1,1,1},1e-5f),false);emit("softmax",cpulab::softmax({1000,1001,999}),true);emit("swiglu",cpulab::swiglu({-100,-1,0,1,100},{1,2,3,4,5}),true);std::vector<float> q(64);for(size_t i=0;i<64;++i)q[i]=static_cast<float>(i)/64;cpulab::rope(q,1,7,1e5f);emit("rope",q,true);std::cout<<"}\n";}
