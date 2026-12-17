#include "cpulab/model.hpp"
#include "cpulab/sampler.hpp"
#include <iostream>
#include <sstream>
#include <algorithm>
#include <string>
#include <cmath>
int main(int argc,char** argv){try{
 if(argc!=2&&argc!=5)throw std::invalid_argument("usage: token_server MODEL_DIRECTORY [TEMPERATURE TOP_K SEED]");
 float temperature=0;size_t top_k=0;unsigned long seed=20261203;
 if(argc==5){size_t used=0;temperature=std::stof(argv[2],&used);if(used!=std::string(argv[2]).size())throw std::invalid_argument("temperature syntax");
 if(argv[3][0]=='-'||argv[4][0]=='-')throw std::invalid_argument("negative integer parameter");
 top_k=std::stoul(argv[3],&used);if(used!=std::string(argv[3]).size())throw std::invalid_argument("top-k syntax");
 seed=std::stoul(argv[4],&used);if(used!=std::string(argv[4]).size())throw std::invalid_argument("seed syntax");}
 std::mt19937 rng(seed);
 if(!std::isfinite(temperature)||temperature<0)throw std::invalid_argument("sampling parameters");cpulab::Model model(argv[1]);std::cout<<"READY"<<std::endl;
 std::string line;while(std::getline(std::cin,line)){try{std::istringstream input(line);std::string cmd;input>>cmd;
 if(cmd=="reset"){model.reset();std::cout<<"OK"<<std::endl;continue;}
 if(cmd=="quit")return 0;
 if(cmd=="prefill"){std::vector<int> ids;int id;while(input>>id)ids.push_back(id);if(!input.eof())throw std::invalid_argument("invalid prefill token");auto logits=model.prefill(ids);std::cout<<cpulab::sample(logits,temperature,top_k,rng)<<std::endl;continue;}
 if(cmd!="token")throw std::invalid_argument("unknown command");int id;std::string extra;if(!(input>>id)||(input>>extra))throw std::invalid_argument("invalid token command");
 auto logits=model.decode(id);std::cout<<cpulab::sample(logits,temperature,top_k,rng)<<std::endl;
 }catch(const std::exception& e){model.reset();std::cout<<"ERROR "<<e.what()<<std::endl;}}
 return 0;
}catch(const std::exception& e){std::cerr<<e.what();return 2;}}
