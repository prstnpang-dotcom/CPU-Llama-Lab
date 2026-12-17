#include "cpulab/model.hpp"
#include <fstream>
#include <iostream>
#include <filesystem>
#include <algorithm>
int main(int argc,char** argv){try{
 if(argc<5)throw std::invalid_argument("usage: batch_trace MODEL OUTPUT CHUNK TOKEN...");
 auto output=std::filesystem::weakly_canonical(argv[2]);if(output.parent_path()==std::filesystem::weakly_canonical(argv[1]))throw std::invalid_argument("unsafe output");
 size_t used=0,chunk=std::stoul(argv[3],&used);if(!chunk||used!=std::string(argv[3]).size())throw std::invalid_argument("invalid chunk");
 cpulab::RuntimeOptions options;std::string variant="B00";std::vector<int> ids;for(int i=4;i<argc;++i){std::string arg=argv[i];if(arg.rfind("--variant=",0)==0){variant=arg.substr(10);if(variant!="B00"&&variant!="B10"&&variant!="B01"&&variant!="B11")throw std::invalid_argument("variant");options.workspace=variant[1]=='1';options.tiled=variant[2]=='1';continue;}if(arg.rfind("--tile=",0)==0){options.tile=std::stoul(arg.substr(7),&used);if(used!=arg.size()-7)throw std::invalid_argument("tile syntax");continue;}int token=std::stoi(argv[i],&used);if(used!=std::string(argv[i]).size())throw std::invalid_argument("token syntax");ids.push_back(token);}
 cpulab::Model model(argv[1],1024,options);std::ofstream out(argv[2],std::ios::binary);if(!out)throw std::runtime_error("output open");
 for(size_t i=0;i<ids.size();i+=chunk){std::vector<int> part(ids.begin()+i,ids.begin()+std::min(ids.size(),i+chunk));std::vector<std::vector<float>> logits;model.prefill(part,&logits);for(const auto& row:logits)out.write(reinterpret_cast<const char*>(row.data()),row.size()*4);if(!out)throw std::runtime_error("output write");}
 std::cout<<"mode="<<cpulab::Model::numerical_mode()<<" variant="<<variant<<" tile="<<options.tile<<" tokens="<<model.length()<<" chunk="<<chunk<<"\n";return 0;
}catch(const std::exception& e){std::cerr<<e.what();return 2;}}
