#include "cpulab/sampler.hpp"
#include <algorithm>
#include <numeric>
#include <cmath>
#include <stdexcept>
namespace cpulab {
int sample(const std::vector<float>& logits,float temperature,size_t top_k,std::mt19937& rng){
 if(logits.empty()||temperature<0||!std::isfinite(temperature))throw std::invalid_argument("sampling parameters");
 for(float v:logits)if(!std::isfinite(v))throw std::invalid_argument("nonfinite logits");
 if(temperature==0)return static_cast<int>(std::distance(logits.begin(),std::max_element(logits.begin(),logits.end())));
 std::vector<size_t> order(logits.size());std::iota(order.begin(),order.end(),0);
 std::stable_sort(order.begin(),order.end(),[&](size_t a,size_t b){return logits[a]>logits[b];});if(top_k)order.resize(std::min(top_k,order.size()));
 std::vector<double> probs;for(size_t i:order)probs.push_back(std::exp((static_cast<double>(logits[i])-logits[order[0]])/temperature));
 std::discrete_distribution<size_t> d(probs.begin(),probs.end());return static_cast<int>(order[d(rng)]);
}
}
