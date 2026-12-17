#include "cpulab/model.hpp"
#include <iostream>
#include <cmath>
#include <stdexcept>
int main(int argc,char** argv){try{
 if(argc!=2)throw std::invalid_argument("model directory required");cpulab::Model m(argv[1],16);std::vector<int> ids={504,3575,282,4649,314,7042,30,7042,314,260,257,253,198,100,42,2};std::vector<std::vector<float>> cached;
 for(int id:ids)cached.push_back(m.decode(id));
 auto full=m.forward_full(ids);if(full!=cached||m.length()!=16)throw std::runtime_error("independent full path mismatch");
 auto changed=ids;changed.back()=1000;auto causal=m.forward_full(changed);for(size_t t=0;t+1<ids.size();++t)if(causal[t]!=full[t])throw std::runtime_error("future token leak");
 // Independent invocation schedule: reset and recompute each complete prefix.
 for(size_t end=1;end<=ids.size();++end){m.reset();std::vector<float> y;for(size_t i=0;i<end;++i)y=m.decode(ids[i]);if(y!=cached[end-1])throw std::runtime_error("cache/recompute mismatch");}
 bool capacity_rejected=false;try{m.decode(1);}catch(const std::exception&){capacity_rejected=true;}if(!capacity_rejected||m.length()!=16)throw std::runtime_error("capacity boundary");
 m.reset();auto batch=m.prefill(ids);if(batch!=cached.back()||m.length()!=16)throw std::runtime_error("whole batch mismatch");
 m.reset();m.prefill({ids.begin(),ids.begin()+5});auto chunked=m.prefill({ids.begin()+5,ids.end()});if(chunked!=cached.back())throw std::runtime_error("chunked prefill mismatch");
 m.reset();if(m.length()!=0)throw std::runtime_error("reset length");bool invalid_batch=false;try{m.prefill({504,-1});}catch(...){invalid_batch=true;}if(!invalid_batch||m.length()!=0)throw std::runtime_error("invalid batch state");
 auto first=m.decode(ids[0]);if(first!=cached[0])throw std::runtime_error("reset mismatch");
 bool rejected=false;try{m.decode(-1);}catch(const std::exception&){rejected=true;}if(!rejected||m.length()!=1)throw std::runtime_error("invalid token state");
 std::cout<<"mode="<<cpulab::Model::numerical_mode()<<"\n";std::cout<<"PASS: full/cache/batch/chunk/causal/reset/capacity and invalid token checks\n";return 0;
}catch(const std::exception& e){std::cerr<<e.what();return 1;}}
