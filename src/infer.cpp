#include "cpulab/model.hpp"
#include <iostream>
#include <fstream>
#include <algorithm>
#include <string>
#include <filesystem>
int main(int argc,char** argv){try{
 if(argc<4)throw std::invalid_argument("usage: infer MODEL_DIRECTORY OUTPUT_LOGITS TOKEN_ID...");
 auto output=std::filesystem::weakly_canonical(argv[2]);auto modeldir=std::filesystem::weakly_canonical(argv[1]);
 if(output.parent_path()==modeldir)throw std::invalid_argument("output must be outside model directory");
 cpulab::Model model(argv[1]);std::ofstream out(argv[2],std::ios::binary);if(!out)throw std::runtime_error("output open failed");
 for(int i=3;i<argc;++i){size_t consumed=0;int token=std::stoi(argv[i],&consumed);if(consumed!=std::string(argv[i]).size())throw std::invalid_argument("invalid token");auto logits=model.decode(token);out.write(reinterpret_cast<const char*>(logits.data()),static_cast<std::streamsize>(logits.size()*4));if(!out)throw std::runtime_error("output write failed");std::cout<<"position="<<model.length()-1<<" argmax="<<std::distance(logits.begin(),std::max_element(logits.begin(),logits.end()))<<"\n";}
 return 0;
}catch(const std::exception& e){std::cerr<<e.what()<<"\n";return 2;}}
