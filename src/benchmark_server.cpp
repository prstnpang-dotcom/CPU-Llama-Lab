#include "cpulab/model.hpp"
#include <chrono>
#include <algorithm>
#include <iostream>
#include <iomanip>
#include <sstream>
using Clock=std::chrono::steady_clock;
double elapsed(Clock::time_point a,Clock::time_point b){return std::chrono::duration<double,std::milli>(b-a).count();}
int main(int argc,char** argv){try{
 if(argc==2&&std::string(argv[1])=="--version"){std::cout<<"{\"numerical_mode\":\""<<cpulab::Model::numerical_mode()<<"\",\"kernel_id\":\"decode-fallback-v2\"}\n";return 0;}
 if(argc!=2)throw std::invalid_argument("usage: benchmark_server MODEL_DIRECTORY");auto load_start=Clock::now();cpulab::Model model(argv[1],1024);auto load_end=Clock::now();
 std::cout<<std::setprecision(12)<<"{\"status\":\"READY\",\"numerical_mode\":\""<<model.numerical_mode()<<"\",\"kernel_id\":\""<<model.kernel_id()<<"\",\"load_ms\":"<<elapsed(load_start,load_end)<<"}"<<std::endl;
 std::string line,previous="NONE";while(std::getline(std::cin,line)){if(line=="Q")return 0;try{
 std::istringstream in(line);char kind;size_t index,tile,count;std::string variant;if(!(in>>kind>>index>>variant>>tile>>count)||(kind!='W'&&kind!='R')||(variant!="A"&&variant!="B00"&&variant!="B10"&&variant!="B01"&&variant!="B11")||count<1||count>256)throw std::invalid_argument("request header");
 std::vector<int> ids;int id;while(in>>id){if(id<0||id>=49152)throw std::invalid_argument("token range");ids.push_back(id);}if(!in.eof()||ids.empty()||ids.size()+count-1>1024)throw std::invalid_argument("context/request syntax");
 const auto input_length=ids.size();auto request_start=Clock::now();model.reset();model.set_runtime_options({variant.size()==3&&variant[1]=='1',variant.size()==3&&variant[2]=='1',tile,cpulab::KernelVersion::decode_fallback_v2});std::vector<int> generated;generated.reserve(count);
 auto prefill_start=Clock::now();auto logits=variant=="A"?model.forward_full(ids,nullptr,true).back():model.prefill(ids);generated.push_back(static_cast<int>(std::distance(logits.begin(),std::max_element(logits.begin(),logits.end()))));auto prefill_end=Clock::now();
 for(size_t i=1;i<count;++i){if(variant=="A"){ids.push_back(generated.back());logits=model.forward_full(ids,nullptr,true).back();}else logits=model.decode(generated.back());generated.push_back(static_cast<int>(std::distance(logits.begin(),std::max_element(logits.begin(),logits.end()))));}auto request_end=Clock::now();
 std::cout<<"{\"status\":\"ok\",\"kind\":\""<<kind<<"\",\"request_index\":"<<index<<",\"numerical_mode\":\""<<model.numerical_mode()<<"\",\"kernel_id\":\""<<model.kernel_id()<<"\",\"variant\":\""<<variant<<"\",\"previous_variant\":\""<<previous<<"\",\"tile\":"<<tile<<",\"L\":"<<input_length<<",\"O\":"<<count<<",\"generated_count\":"<<generated.size()<<",\"decode_calls\":"<<(variant=="A"?0:count-1)<<",\"recompute_calls\":"<<(variant=="A"?count:0)<<",\"generation_steps_after_first\":"<<count-1<<",\"fixed_length\":true,\"prefill_ms\":"<<elapsed(prefill_start,prefill_end)<<",\"decode_ms\":"<<elapsed(prefill_end,request_end)<<",\"request_ms\":"<<elapsed(request_start,request_end)<<",\"kv_active_bytes\":"<<model.kv_active_bytes()<<",\"kv_capacity_bytes\":"<<model.kv_capacity_bytes()<<",\"tokens\":[";for(size_t i=0;i<generated.size();++i){if(i)std::cout<<",";std::cout<<generated[i];}std::cout<<"]}"<<std::endl;previous=variant;
 }catch(const std::exception& e){model.reset();std::cout<<"{\"status\":\"failed\",\"error\":\"invalid_request_or_inference_failure\"}"<<std::endl;std::cerr<<e.what()<<"\n";}}
 return 0;
}catch(const std::exception& e){std::cerr<<e.what();return 2;}}
