#pragma once
#include <vector>
#include <cstddef>
namespace cpulab {
// Owns contiguous row-major storage; checked indexing rejects out-of-bounds access.
class Tensor {
 std::vector<std::size_t> shape_, strides_;
 std::vector<float> data_;
public:
 explicit Tensor(std::vector<std::size_t> shape);
 const std::vector<std::size_t>& shape() const { return shape_; }
 std::size_t size() const { return data_.size(); }
 float& flat(std::size_t i) { return data_.at(i); }
 float flat(std::size_t i) const { return data_.at(i); }
 float& at(const std::vector<std::size_t>& indices);
};
Tensor matmul(const Tensor& a, const Tensor& b);
}
