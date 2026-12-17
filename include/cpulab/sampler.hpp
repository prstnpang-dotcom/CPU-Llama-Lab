#pragma once
#include <vector>
#include <random>
namespace cpulab {
// temperature==0 selects greedy (first index on ties). top_k==0 retains all tokens.
int sample(const std::vector<float>& logits,float temperature,size_t top_k,std::mt19937& rng);
}
