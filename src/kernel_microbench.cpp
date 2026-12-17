#include "cpulab/linear_kernel.hpp"
#include "cpulab/model.hpp"
#include <vector>
#include <iostream>
#include <iomanip>
#include <chrono>
#include <random>
#include <algorithm>
#include <stdexcept>
struct Case {size_t m,k,n;};struct Variant {bool tiled;size_t tile;cpulab::KernelVersion version;bool reuse;};
int main(){try{
 std::vector<Case> cases={{1,576,576},{32,576,576},{128,576,576},{512,576,576},{1,576,192},{32,576,192},{1,576,1536},{32,576,1536},{1,1536,576},{32,1536,576},{1,576,49152}};
 std::vector<Variant> variants={{false,32,cpulab::KernelVersion::legacy_v1,false}};for(size_t tile:{16,32,64}){variants.push_back({true,tile,cpulab::KernelVersion::legacy_v1,false});variants.push_back({true,tile,cpulab::KernelVersion::legacy_v1,true});variants.push_back({true,tile,cpulab::KernelVersion::decode_fallback_v2,false});}
 std::mt19937 rng(20261204);size_t order=0;
 for(const auto c:cases){std::vector<float> x(c.m*c.k),w(c.n*c.k),y(c.m*c.n),expected(c.m*c.n);for(size_t i=0;i<x.size();++i)x[i]=float(int(i%31)-15)/16;for(size_t i=0;i<w.size();++i)w[i]=float(int(i%23)-11)/32;
 std::vector<const float*> input(c.m);std::vector<float*> output(c.m),reference(c.m);for(size_t t=0;t<c.m;++t){input[t]=x.data()+t*c.k;output[t]=y.data()+t*c.n;reference[t]=expected.data()+t*c.n;}
 cpulab::linear_kernel(input.data(),c.m,w.data(),c.k,c.n,reference.data(),false,32,cpulab::KernelVersion::legacy_v1);
 std::vector<cpulab::KernelScratch> scratch(variants.size());std::vector<size_t> indices(variants.size());for(size_t i=0;i<indices.size();++i)indices[i]=i;
 for(size_t i=0;i<variants.size();++i)for(int j=0;j<2;++j){auto v=variants[i];cpulab::linear_kernel(input.data(),c.m,w.data(),c.k,c.n,output.data(),v.tiled,v.tile,v.version,v.reuse?&scratch[i]:nullptr);if(y!=expected)throw std::runtime_error("warmup equality");}
 for(int rep=0;rep<5;++rep){std::shuffle(indices.begin(),indices.end(),rng);for(auto i:indices){auto v=variants[i];auto start=std::chrono::steady_clock::now();cpulab::linear_kernel(input.data(),c.m,w.data(),c.k,c.n,output.data(),v.tiled,v.tile,v.version,v.reuse?&scratch[i]:nullptr);auto end=std::chrono::steady_clock::now();if(y!=expected)throw std::runtime_error("timed equality");
 std::cout<<std::setprecision(12)<<"{\"M\":"<<c.m<<",\"K\":"<<c.k<<",\"N\":"<<c.n<<",\"tiled\":"<<(v.tiled?"true":"false")<<",\"tile\":"<<v.tile<<",\"kernel_id\":\""<<cpulab::kernel_name(v.version)<<"\",\"scratch\":\""<<(v.reuse?"retained":"per-call")<<"\",\"rep\":"<<rep<<",\"order\":"<<order++<<",\"ms\":"<<std::chrono::duration<double,std::milli>(end-start).count()<<",\"exact_equal\":true,\"numerical_mode\":\""<<cpulab::Model::numerical_mode()<<"\"}"<<std::endl;
 }}
 }return 0;
}catch(const std::exception& e){std::cerr<<e.what();return 1;}}
