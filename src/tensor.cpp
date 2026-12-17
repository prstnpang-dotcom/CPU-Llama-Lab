#include "cpulab/tensor.hpp"
#include <limits>
#include <stdexcept>
namespace cpulab {
Tensor::Tensor(std::vector<std::size_t> shape):shape_(std::move(shape)) {
 if(shape_.empty() || shape_.size()>3) throw std::invalid_argument("rank must be 1..3");
 std::size_t n=1; strides_.resize(shape_.size());
 for(std::size_t i=shape_.size();i-->0;) {
  if(!shape_[i]) throw std::invalid_argument("zero dimension");
  strides_[i]=n;
  if(shape_[i]>std::numeric_limits<std::size_t>::max()/n) throw std::overflow_error("shape overflow");
  n*=shape_[i];
 }
 if(n>data_.max_size()) throw std::overflow_error("storage overflow");
 data_.resize(n);
}
float& Tensor::at(const std::vector<std::size_t>& ids) {
 if(ids.size()!=shape_.size()) throw std::invalid_argument("index rank");
 std::size_t p=0;
 for(std::size_t i=0;i<ids.size();++i) {
  if(ids[i]>=shape_[i]) throw std::out_of_range("index");
  p+=ids[i]*strides_[i];
 }
 return data_.at(p);
}
Tensor matmul(const Tensor& a,const Tensor& b) {
 if(a.shape().size()!=2 || b.shape().size()!=2 || a.shape()[1]!=b.shape()[0]) throw std::invalid_argument("matmul shape");
 const auto m=a.shape()[0], k=a.shape()[1], n=b.shape()[1];
 Tensor c({m,n});
 // Fixed k-order FP32 accumulation is the numerical baseline.
 for(std::size_t i=0;i<m;++i) for(std::size_t j=0;j<n;++j) {
  float sum=0; for(std::size_t t=0;t<k;++t) sum+=a.flat(i*k+t)*b.flat(t*n+j);
  c.flat(i*n+j)=sum;
 }
 return c;
}
}
