#include "cpulab/model.hpp"
#include <chrono>
#include <algorithm>
#include <iostream>
#include <iomanip>
using Clock=std::chrono::steady_clock;
double ms(Clock::time_point a,Clock::time_point b){return std::chrono::duration<double,std::milli>(b-a).count();}
int main(int argc,char** argv){try{
 if(argc==2&&std::string(argv[1])=="--version"){std::cout<<cpulab::Model::numerical_mode()<<"\n";return 0;}
 if(argc<6)throw std::invalid_argument("usage: benchmark MODEL B00|B10|B01|B11 TILE O TOKEN...");std::string variant=argv[2];if(variant!="B00"&&variant!="B10"&&variant!="B01"&&variant!="B11")throw std::invalid_argument("variant");
 size_t consumed=0,tile=std::stoul(argv[3],&consumed);if(consumed!=std::string(argv[3]).size())throw std::invalid_argument("tile syntax");size_t count=std::stoul(argv[4],&consumed);if(consumed!=std::string(argv[4]).size()||count<1||count>256)throw std::invalid_argument("output count");
 std::vector<int> ids;for(int i=5;i<argc;++i){int id=std::stoi(argv[i],&consumed);if(consumed!=std::string(argv[i]).size()||id<0||id>=49152)throw std::invalid_argument("token");ids.push_back(id);}if(ids.size()+count-1>1024)throw std::invalid_argument("context capacity");
 auto load_start=Clock::now();cpulab::Model model(argv[1],1024,{variant[1]=='1',variant[2]=='1',tile});auto load_end=Clock::now();
 // Warm the same loaded model/workspace twice; clear only logical KV between requests.
 double warmup_ms[2]={0,0};for(int attempt=0;attempt<2;++attempt){auto begin=Clock::now();model.reset();auto warm_logits=model.prefill(ids);int next=static_cast<int>(std::distance(warm_logits.begin(),std::max_element(warm_logits.begin(),warm_logits.end())));for(size_t i=1;i<count;++i){warm_logits=model.decode(next);next=static_cast<int>(std::distance(warm_logits.begin(),std::max_element(warm_logits.begin(),warm_logits.end())));}warmup_ms[attempt]=ms(begin,Clock::now());}
 auto request_start=Clock::now();model.reset();std::vector<int> generated;generated.reserve(count);auto prefill_start=Clock::now();auto logits=model.prefill(ids);generated.push_back(static_cast<int>(std::distance(logits.begin(),std::max_element(logits.begin(),logits.end()))));auto prefill_end=Clock::now();
 for(size_t i=1;i<count;++i){logits=model.decode(generated.back());generated.push_back(static_cast<int>(std::distance(logits.begin(),std::max_element(logits.begin(),logits.end()))));}auto request_end=Clock::now();
 std::cout<<std::setprecision(12)<<"{\"numerical_mode\":\""<<cpulab::Model::numerical_mode()<<"\",\"variant\":\""<<variant<<"\",\"tile\":"<<tile<<",\"L\":"<<ids.size()<<",\"O\":"<<count<<",\"generated_count\":"<<generated.size()<<",\"decode_calls\":"<<count-1<<",\"fixed_length\":true,\"load_ms\":"<<ms(load_start,load_end)<<",\"internal_warmup_count\":2,\"warmup_first_ms\":"<<warmup_ms[0]<<",\"warmup_second_ms\":"<<warmup_ms[1]<<",\"prefill_ms\":"<<ms(prefill_start,prefill_end)<<",\"decode_ms\":"<<ms(prefill_end,request_end)<<",\"request_ms\":"<<ms(request_start,request_end)<<",\"tokens\":[";for(size_t i=0;i<generated.size();++i){if(i)std::cout<<",";std::cout<<generated[i];}std::cout<<"]}\n";return 0;
}catch(const std::exception& e){std::cerr<<e.what();return 2;}}
