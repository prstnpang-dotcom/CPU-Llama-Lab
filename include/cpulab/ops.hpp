#pragma once
#include <vector>
#include <cstddef>
namespace cpulab {
void rmsnorm_into(const std::vector<float>& x,const std::vector<float>& weight,float eps,std::vector<float>& y);
void swiglu_into(const std::vector<float>& gate,const std::vector<float>& up,std::vector<float>& y);
std::vector<float> rmsnorm(const std::vector<float>& x,const std::vector<float>& weight,float eps);
std::vector<float> swiglu(const std::vector<float>& gate,const std::vector<float>& up);
// HF split-half convention: pair i with i + head_dim/2; absolute position.
void rope(std::vector<float>& x,std::size_t heads,std::size_t position,float theta);
std::vector<float> softmax(const std::vector<float>& x);
}
