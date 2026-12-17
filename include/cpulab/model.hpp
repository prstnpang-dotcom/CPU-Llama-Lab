#pragma once
#include <vector>
#include <string>
#include <unordered_map>
#include <array>
#include "cpulab/linear_kernel.hpp"
namespace cpulab {
// Deliberately specialized to the frozen SmolLM2-135M architecture.
struct RuntimeOptions {bool workspace=false;bool tiled=false;size_t tile=32;KernelVersion kernel=KernelVersion::decode_fallback_v2;};
class Model {
 struct StepBuffers {std::vector<float> x,norm,q,k,v,attention,out,gate,up;};
 struct BatchBuffers {std::vector<std::vector<float>> x,norm,q,k,v,attention,out,gate,up;};
 RuntimeOptions options_;
 std::array<StepBuffers,2> step_buffers_;std::array<BatchBuffers,2> batch_buffers_;
 void linear_into(const std::vector<float>& x,const std::string& name,size_t rows,std::vector<float>& y) const;
 void linear_batch_into(const std::vector<std::vector<float>>& x,const std::string& name,size_t rows,std::vector<std::vector<float>>& y) const;
 void linear_rows(const float*const* x,size_t m,const std::string& name,size_t width,size_t rows,float*const* y) const;
 std::unordered_map<std::string,std::vector<float>> weights_;
 std::vector<std::vector<float>> keys_,values_;
 size_t length_=0;
 size_t capacity_;
 const std::vector<float>& weight(const std::string& name,size_t size) const;
 std::vector<float> linear(const std::vector<float>& x,const std::string& name,size_t rows) const;
 std::vector<std::vector<float>> linear_batch(const std::vector<std::vector<float>>& x,const std::string& name,size_t rows) const;
public:
 explicit Model(const std::string& directory,size_t capacity=1024,RuntimeOptions options={});
 std::vector<std::vector<float>> forward_full(const std::vector<int>& tokens,std::vector<float>* hidden=nullptr,bool last_only=false) const;
 std::vector<float> prefill(const std::vector<int>& tokens,std::vector<std::vector<float>>* all_logits=nullptr);
 static const char* numerical_mode();
 const char* kernel_id() const{return kernel_name(options_.kernel);}
 void set_runtime_options(RuntimeOptions options);
 void reset();
 // Append one token at the current absolute position. Returned logits predict the next token.
 std::vector<float> decode(int token);
 size_t length() const{return length_;}
 size_t kv_active_bytes() const{return 2*30*length_*192*sizeof(float);}
 size_t kv_capacity_bytes() const;
};
}
