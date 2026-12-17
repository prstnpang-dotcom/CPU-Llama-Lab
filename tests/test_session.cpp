#include "cpulab/model.hpp"
#include <stdexcept>
#include <iostream>
int main(int argc,char** argv){try{
 if(argc!=2)throw std::invalid_argument("weights required");cpulab::Model model(argv[1],1024);std::vector<int> ids(1024,504);auto logits=model.prefill(ids);if(model.length()!=1024||logits.size()!=49152)throw std::runtime_error("capacity fill");
 bool rejected=false;try{model.prefill({1});}catch(const std::exception&){rejected=true;}if(!rejected||model.length()!=1024)throw std::runtime_error("capacity overflow state");
 model.reset();auto a=model.prefill({504,3575});model.reset();model.decode(504);auto b=model.decode(3575);if(a!=b)throw std::runtime_error("session reset contamination");
 auto length=model.length();rejected=false;try{model.prefill({504,-1,2});}catch(...){rejected=true;}if(!rejected||model.length()!=length)throw std::runtime_error("invalid input mutation");
 std::cout<<"PASS capacity1024/reject1025/reset/invalid-prefill mode="<<cpulab::Model::numerical_mode()<<"\n";return 0;
}catch(const std::exception& e){std::cerr<<e.what();return 1;}}
