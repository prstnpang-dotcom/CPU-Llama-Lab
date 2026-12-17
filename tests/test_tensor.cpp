#include "cpulab/tensor.hpp"
#include <iostream>
#include <limits>
#include <stdexcept>
void check(bool v){if(!v)throw std::runtime_error("check failed");}
template<class F> void rejects(F f){bool caught=false;try{f();}catch(const std::exception&){caught=true;}check(caught);}
int main(){try{
 cpulab::Tensor a({2,3}),b({3,2});for(size_t i=0;i<6;++i){a.flat(i)=float(i+1);b.flat(i)=float(i+7);}
 auto c=cpulab::matmul(a,b);float expected[]={58,64,139,154};for(size_t i=0;i<4;++i)check(c.flat(i)==expected[i]);
 cpulab::Tensor t({2,3,4});t.at({1,2,3})=7;check(t.flat(23)==7);
 rejects([&]{t.at({2,0,0});}); rejects([&]{t.at({0});});
 rejects([&]{cpulab::matmul(a,a);}); rejects([]{cpulab::Tensor x({0,1});});
 rejects([]{cpulab::Tensor x({std::numeric_limits<size_t>::max(),2});});
 std::cout<<"tensor checks passed\n";return 0;
}catch(const std::exception& e){std::cerr<<e.what();return 1;}}
