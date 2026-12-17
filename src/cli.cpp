#include "cpulab/tensor.hpp"
#include <iostream>
#include <iomanip>
#include <string>
#include <cmath>
int main(int argc,char** argv) {
 try {
  if(argc!=2) throw std::invalid_argument("usage: cpu_llama --version|matmul");
  std::string cmd=argv[1];
  if(cmd=="--version") {std::cout<<"cpu-llama-lab 0.1.0-baseline\n";return 0;}
  if(cmd!="matmul") throw std::invalid_argument("unknown command");
  // Text protocol: m k n, then row-major A and B. Size cap limits CLI allocations.
  long long m,k,n;
  if(!(std::cin>>m>>k>>n)||m<1||k<1||n<1||m>4096||k>4096||n>4096) throw std::invalid_argument("invalid dimensions");
  cpulab::Tensor a({static_cast<size_t>(m),static_cast<size_t>(k)}),b({static_cast<size_t>(k),static_cast<size_t>(n)});
  for(auto* t:{&a,&b}) for(size_t i=0;i<t->size();++i) if(!(std::cin>>t->flat(i))||!std::isfinite(t->flat(i))) throw std::invalid_argument("invalid values");
  std::string extra; if(std::cin>>extra) throw std::invalid_argument("trailing data");
  auto c=cpulab::matmul(a,b); for(size_t i=0;i<c.size();++i) if(!std::isfinite(c.flat(i))) throw std::runtime_error("nonfinite result"); std::cout<<std::setprecision(9)<<"[";
  for(size_t i=0;i<c.size();++i) {if(i)std::cout<<",";std::cout<<c.flat(i);} std::cout<<"]\n";
 } catch(const std::exception& e) {std::cerr<<e.what()<<"\n";return 2;}
}
