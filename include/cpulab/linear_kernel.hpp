#pragma once
#include <vector>
#include <cstddef>
namespace cpulab {
enum class KernelVersion {legacy_v1,decode_fallback_v2};
struct KernelScratch {std::vector<float> fp32;std::vector<double> fp64;};
// Inputs/outputs must not alias; rows share a common width. Optional scratch changes allocation lifetime only.
void linear_kernel(const float*const* x,std::size_t m,const float* w,std::size_t width,std::size_t rows,float*const* y,bool tiled,std::size_t tile,KernelVersion version,KernelScratch* scratch=nullptr);
const char* kernel_name(KernelVersion version);
}
