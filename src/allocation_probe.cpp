#include "cpulab/model.hpp"
#include <cstdlib>
#include <new>
#include <iostream>
#include <algorithm>
static size_t allocations=0;static bool counting=false;
void* operator new(std::size_t size){if(void* p=std::malloc(size?size:1)){if(counting)++allocations;return p;}throw std::bad_alloc();}
void* operator new[](std::size_t n){return ::operator new(n);}
void operator delete(void* p) noexcept{std::free(p);}void operator delete[](void* p) noexcept{std::free(p);}void operator delete(void* p,std::size_t) noexcept{std::free(p);}void operator delete[](void* p,std::size_t) noexcept{std::free(p);}
int main(int argc,char** argv){try{if(argc!=3)throw std::invalid_argument("usage: allocation_probe MODEL B00|B10|B01|B11");std::string v=argv[2];if(v!="B00"&&v!="B10"&&v!="B01"&&v!="B11")throw std::invalid_argument("variant");cpulab::Model m(argv[1],64,{v[1]=='1',v[2]=='1',32});std::vector<int> ids={504,3575,282,4649,314};counting=true;auto logits=m.prefill(ids);size_t prefill_alloc=allocations;for(int i=0;i<15;++i){int id=static_cast<int>(std::distance(logits.begin(),std::max_element(logits.begin(),logits.end())));logits=m.decode(id);}counting=false;std::cout<<"{\"variant\":\""<<v<<"\",\"prefill_new_calls\":"<<prefill_alloc<<",\"decode_new_calls\":"<<allocations-prefill_alloc<<",\"decode_calls\":15,\"scope\":\"operator new/new[] calls; not OS allocation count; not timed benchmark\"}\n";return 0;}catch(const std::exception& e){counting=false;std::cerr<<e.what();return 1;}}
