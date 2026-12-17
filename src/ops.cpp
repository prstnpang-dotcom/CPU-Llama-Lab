#include "cpulab/ops.hpp"
#include <algorithm>
#include <cmath>
#include <stdexcept>
namespace cpulab {
void rmsnorm_into(const std::vector<float>& x,const std::vector<float>& w,float eps,std::vector<float>& y){
 if(x.empty()||x.size()!=w.size()||!(eps>0)||!std::isfinite(eps))throw std::invalid_argument("rmsnorm shape/epsilon");
 float ss=0;for(float v:x)ss+=v*v;if(!std::isfinite(ss))throw std::runtime_error("nonfinite rms sum");float scale=1/std::sqrt(ss/static_cast<float>(x.size())+eps);
 y.resize(x.size());for(size_t i=0;i<x.size();++i)y[i]=x[i]*scale*w[i];
}
void swiglu_into(const std::vector<float>& g,const std::vector<float>& u,std::vector<float>& y){
 if(g.empty()||g.size()!=u.size())throw std::invalid_argument("swiglu shape");
 y.resize(g.size());for(size_t i=0;i<g.size();++i){float s=g[i]>=0?1/(1+std::exp(-g[i])):std::exp(g[i])/(1+std::exp(g[i]));y[i]=g[i]*s*u[i];}
}
std::vector<float> rmsnorm(const std::vector<float>& x,const std::vector<float>& w,float eps){std::vector<float> y;rmsnorm_into(x,w,eps,y);return y;}
std::vector<float> swiglu(const std::vector<float>& g,const std::vector<float>& u){std::vector<float> y;swiglu_into(g,u,y);return y;}
void rope(std::vector<float>& x,size_t heads,size_t pos,float theta){
 if(!heads||x.empty()||x.size()%heads||!(theta>0)||!std::isfinite(theta))throw std::invalid_argument("rope configuration");
 size_t d=x.size()/heads;if(d%2)throw std::invalid_argument("rope odd head dimension");
 for(size_t h=0;h<heads;++h)for(size_t i=0;i<d/2;++i){float angle=static_cast<float>(pos)/std::pow(theta,2.0f*static_cast<float>(i)/static_cast<float>(d));float c=std::cos(angle),s=std::sin(angle);auto a=h*d+i,b=a+d/2;float va=x[a],vb=x[b];x[a]=va*c-vb*s;x[b]=vb*c+va*s;}
}
std::vector<float> softmax(const std::vector<float>& x){
 if(x.empty())throw std::invalid_argument("empty softmax");float m=*std::max_element(x.begin(),x.end());if(!std::isfinite(m))throw std::invalid_argument("invalid softmax maximum");
 std::vector<float> y(x.size());float sum=0;for(size_t i=0;i<x.size();++i){y[i]=std::exp(x[i]-m);sum+=y[i];}if(!std::isfinite(sum)||sum<=0)throw std::invalid_argument("invalid softmax sum");for(float& v:y)v/=sum;return y;
}
}
