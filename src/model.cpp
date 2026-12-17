#include "cpulab/model.hpp"
#include "cpulab/ops.hpp"
#include <fstream>
#include <sstream>
#include <stdexcept>
#include <cmath>
#include <filesystem>
#include <limits>
#include <algorithm>
namespace cpulab {
#ifdef CPULAB_DOUBLE_ACCUM
using Accumulator=double;
#else
using Accumulator=float;
#endif
const char* Model::numerical_mode(){
#ifdef CPULAB_DOUBLE_ACCUM
 return "fp32-storage-fp64-linear-v1";
#else
 return "strict-fp32-v1";
#endif
}
const std::vector<float>& Model::weight(const std::string& n,size_t s)const{auto it=weights_.find(n);if(it==weights_.end()||it->second.size()!=s)throw std::runtime_error("missing/invalid weight: "+n);return it->second;}
std::vector<float> Model::linear(const std::vector<float>& x,const std::string& n,size_t rows)const{
 const auto& w=weight(n,rows*x.size());std::vector<float> y(rows);
 for(size_t i=0;i<rows;++i){Accumulator v=0;for(size_t j=0;j<x.size();++j)v+=static_cast<Accumulator>(w[i*x.size()+j])*x[j];y[i]=static_cast<float>(v);}return y;
}
std::vector<std::vector<float>> Model::linear_batch(const std::vector<std::vector<float>>& x,const std::string& name,size_t rows) const {
 if(x.empty())throw std::invalid_argument("empty linear batch");const size_t width=x.front().size();
 for(const auto& row:x)if(row.size()!=width)throw std::invalid_argument("ragged linear batch");
 const auto& w=weight(name,rows*width);std::vector<std::vector<float>> y(x.size(),std::vector<float>(rows));
 // Output-channel outer loop shares weight reads over tokens, preserving each reduction order.
 std::vector<Accumulator> sums(x.size());
 for(size_t i=0;i<rows;++i){std::fill(sums.begin(),sums.end(),Accumulator(0));
  for(size_t k=0;k<width;++k){const Accumulator wk=w[i*width+k];for(size_t t=0;t<x.size();++t)sums[t]+=wk*x[t][k];}
  for(size_t t=0;t<x.size();++t)y[t][i]=static_cast<float>(sums[t]);
 }return y;
}
void Model::linear_rows(const float*const* x,size_t m,const std::string& name,size_t width,size_t rows,float*const* y) const {
 const auto& w=weight(name,rows*width);linear_kernel(x,m,w.data(),width,rows,y,options_.tiled,options_.tile,options_.kernel);
}
void Model::set_runtime_options(RuntimeOptions options){
 if(length_!=0)throw std::invalid_argument("reset before switching runtime options");
 if(options.tile!=16&&options.tile!=32&&options.tile!=64)throw std::invalid_argument("tile");options_=options;
 // Keep capacities: each following condition gets its own complete warmups before measurement.
}
void Model::linear_into(const std::vector<float>& x,const std::string& name,size_t rows,std::vector<float>& y) const {
 if(&x==&y)throw std::invalid_argument("linear alias");y.resize(rows);const float* inputs[]={x.data()};float* outputs[]={y.data()};linear_rows(inputs,1,name,x.size(),rows,outputs);
}
void Model::linear_batch_into(const std::vector<std::vector<float>>& x,const std::string& name,size_t rows,std::vector<std::vector<float>>& y) const {
 if(&x==&y||x.empty())throw std::invalid_argument("linear batch alias/empty");const size_t width=x.front().size();y.resize(x.size());std::vector<const float*> inputs;std::vector<float*> outputs;
 for(size_t t=0;t<x.size();++t){if(x[t].size()!=width)throw std::invalid_argument("ragged batch");y[t].resize(rows);inputs.push_back(x[t].data());outputs.push_back(y[t].data());}linear_rows(inputs.data(),x.size(),name,width,rows,outputs.data());
}
Model::Model(const std::string& dir,size_t capacity,RuntimeOptions options):options_(options),keys_(30),values_(30),capacity_(capacity){
 if(options.tile!=16&&options.tile!=32&&options.tile!=64)throw std::invalid_argument("tile must be 16,32,64");
 if(!capacity||capacity>8192)throw std::invalid_argument("invalid context capacity");
 const auto root=std::filesystem::path(dir);std::ifstream index(root/"index.txt"),bin(root/"weights.bin",std::ios::binary);
 if(!index||!bin)throw std::runtime_error("missing weights/index");
 size_t expected_offset=0;std::string line;
 while(std::getline(index,line)){
  std::istringstream row(line);std::string name;size_t rank,elems=1,offset,bytes;
  if(!(row>>name>>rank)||rank<1||rank>2)throw std::runtime_error("invalid index rank");
  std::vector<size_t> shape;for(size_t i=0;i<rank;++i){size_t d;if(!(row>>d)||!d||d>1000000||elems>100000000/d)throw std::runtime_error("invalid shape");elems*=d;shape.push_back(d);}
  std::vector<size_t> wanted;
  if(name=="model.embed_tokens.weight")wanted={49152,576};
  else if(name=="model.norm.weight"||name.find("layernorm.weight")!=std::string::npos)wanted={576};
  else if(name.find("k_proj.weight")!=std::string::npos||name.find("v_proj.weight")!=std::string::npos)wanted={192,576};
  else if(name.find("q_proj.weight")!=std::string::npos||name.find("o_proj.weight")!=std::string::npos)wanted={576,576};
  else if(name.find("gate_proj.weight")!=std::string::npos||name.find("up_proj.weight")!=std::string::npos)wanted={1536,576};
  else if(name.find("down_proj.weight")!=std::string::npos)wanted={576,1536};
  if(shape!=wanted)throw std::runtime_error("unsupported tensor shape/name");
  std::string extra;if(!(row>>offset>>bytes)||(row>>extra)||offset!=expected_offset||bytes!=elems*4||weights_.count(name))throw std::runtime_error("invalid index range");
  std::vector<float> w(elems);if(!bin.read(reinterpret_cast<char*>(w.data()),static_cast<std::streamsize>(bytes)))throw std::runtime_error("truncated weights");
  for(float v:w)if(!std::isfinite(v))throw std::runtime_error("nonfinite weight");weights_.emplace(name,std::move(w));expected_offset+=bytes;
 }
 char extra;if(bin.get(extra))throw std::runtime_error("trailing weights");
 weight("model.embed_tokens.weight",49152*576);weight("model.norm.weight",576);
 for(size_t l=0;l<30;++l){std::string p="model.layers."+std::to_string(l)+".";
 weight(p+"input_layernorm.weight",576);weight(p+"post_attention_layernorm.weight",576);
 weight(p+"self_attn.q_proj.weight",576*576);weight(p+"self_attn.k_proj.weight",192*576);weight(p+"self_attn.v_proj.weight",192*576);weight(p+"self_attn.o_proj.weight",576*576);
 weight(p+"mlp.gate_proj.weight",1536*576);weight(p+"mlp.up_proj.weight",1536*576);weight(p+"mlp.down_proj.weight",576*1536);
 keys_[l].reserve(capacity_*192);values_[l].reserve(capacity_*192);
 }
 if(weights_.size()!=272)throw std::runtime_error("unexpected tensor count");
}
std::vector<std::vector<float>> Model::forward_full(const std::vector<int>& tokens,std::vector<float>* hidden,bool last_only) const {
 if(tokens.empty()||tokens.size()>capacity_)throw std::invalid_argument("full context length");
 const auto& emb=weight("model.embed_tokens.weight",49152*576);std::vector<std::vector<float>> x;
 for(int token:tokens){if(token<0||token>=49152)throw std::invalid_argument("full token");x.emplace_back(emb.begin()+token*576,emb.begin()+(token+1)*576);}
 if(hidden){hidden->clear();for(const auto& row:x)hidden->insert(hidden->end(),row.begin(),row.end());}
 // Layer-major full sequence path; never reads or writes the incremental cache.
 for(size_t l=0;l<30;++l){std::string p="model.layers."+std::to_string(l)+".";
 std::vector<std::vector<float>> queries,keys,values;
 for(size_t t=0;t<x.size();++t){auto norm=rmsnorm(x[t],weight(p+"input_layernorm.weight",576),1e-5f);
 auto q=linear(norm,p+"self_attn.q_proj.weight",576),k=linear(norm,p+"self_attn.k_proj.weight",192);rope(q,9,t,100000);rope(k,3,t,100000);
 queries.push_back(std::move(q));keys.push_back(std::move(k));values.push_back(linear(norm,p+"self_attn.v_proj.weight",192));}
 for(size_t t=0;t<x.size();++t){std::vector<float> attention(576);
 for(size_t h=0;h<9;++h){size_t kh=h/3;std::vector<float> scores(t+1);
 for(size_t j=0;j<=t;++j){float dot=0;for(size_t d=0;d<64;++d)dot+=queries[t][h*64+d]*keys[j][kh*64+d];scores[j]=dot/8;}
 auto probs=softmax(scores);for(size_t d=0;d<64;++d){float sum=0;for(size_t j=0;j<=t;++j)sum+=probs[j]*values[j][kh*64+d];attention[h*64+d]=sum;}}
 auto out=linear(attention,p+"self_attn.o_proj.weight",576);for(size_t i=0;i<576;++i)x[t][i]+=out[i];
 auto norm=rmsnorm(x[t],weight(p+"post_attention_layernorm.weight",576),1e-5f);auto gate=linear(norm,p+"mlp.gate_proj.weight",1536),up=linear(norm,p+"mlp.up_proj.weight",1536);
 out=linear(swiglu(gate,up),p+"mlp.down_proj.weight",576);for(size_t i=0;i<576;++i)x[t][i]+=out[i];}
 if(hidden&&l<29)for(const auto& row:x)hidden->insert(hidden->end(),row.begin(),row.end());
 }
 std::vector<std::vector<float>> logits;for(size_t index=0;index<x.size();++index){const auto& row=x[index];if(last_only&&index+1!=x.size())continue;auto normalized=rmsnorm(row,weight("model.norm.weight",576),1e-5f);if(hidden)hidden->insert(hidden->end(),normalized.begin(),normalized.end());auto y=linear(normalized,"model.embed_tokens.weight",49152);for(float v:y)if(!std::isfinite(v))throw std::runtime_error("full nonfinite logits");logits.push_back(std::move(y));}return logits;
}
std::vector<float> Model::prefill(const std::vector<int>& tokens,std::vector<std::vector<float>>* all_logits){
 if(tokens.empty()||tokens.size()>capacity_-length_)throw std::invalid_argument("prefill length");
 for(int token:tokens)if(token<0||token>=49152)throw std::invalid_argument("prefill token");
 try {
 BatchBuffers local;auto& buffers=options_.workspace?batch_buffers_[options_.tiled?1:0]:local;
 auto& x=buffers.x;auto& norm=buffers.norm;auto& q=buffers.q;auto& k=buffers.k;auto& v=buffers.v;auto& attention=buffers.attention;auto& out=buffers.out;auto& gate=buffers.gate;auto& up=buffers.up;
 const size_t start=length_;const auto& emb=weight("model.embed_tokens.weight",49152*576);x.resize(tokens.size());
 for(size_t t=0;t<tokens.size();++t)x[t].assign(emb.begin()+tokens[t]*576,emb.begin()+(tokens[t]+1)*576);
 for(size_t l=0;l<30;++l){const std::string p="model.layers."+std::to_string(l)+".";
 norm.resize(x.size());for(size_t t=0;t<x.size();++t)rmsnorm_into(x[t],weight(p+"input_layernorm.weight",576),1e-5f,norm[t]);
 linear_batch_into(norm,p+"self_attn.q_proj.weight",576,q);linear_batch_into(norm,p+"self_attn.k_proj.weight",192,k);linear_batch_into(norm,p+"self_attn.v_proj.weight",192,v);
 for(size_t t=0;t<x.size();++t){rope(q[t],9,start+t,100000);rope(k[t],3,start+t,100000);keys_[l].insert(keys_[l].end(),k[t].begin(),k[t].end());values_[l].insert(values_[l].end(),v[t].begin(),v[t].end());}
 attention.resize(x.size());for(auto& row:attention)row.assign(576,0);
 for(size_t t=0;t<x.size();++t)for(size_t h=0;h<9;++h){const size_t kh=h/3;std::vector<float> scores(start+t+1);
  for(size_t j=0;j<=start+t;++j){float dot=0;for(size_t d=0;d<64;++d)dot+=q[t][h*64+d]*keys_[l][j*192+kh*64+d];scores[j]=dot/8;}
  auto probs=softmax(scores);for(size_t d=0;d<64;++d){float sum=0;for(size_t j=0;j<=start+t;++j)sum+=probs[j]*values_[l][j*192+kh*64+d];attention[t][h*64+d]=sum;}}
 linear_batch_into(attention,p+"self_attn.o_proj.weight",576,out);
 for(size_t t=0;t<x.size();++t){for(size_t i=0;i<576;++i)x[t][i]+=out[t][i];rmsnorm_into(x[t],weight(p+"post_attention_layernorm.weight",576),1e-5f,norm[t]);}
 linear_batch_into(norm,p+"mlp.gate_proj.weight",1536,gate);linear_batch_into(norm,p+"mlp.up_proj.weight",1536,up);
 for(size_t t=0;t<x.size();++t)swiglu_into(gate[t],up[t],gate[t]);linear_batch_into(gate,p+"mlp.down_proj.weight",576,out);
 for(size_t t=0;t<x.size();++t)for(size_t i=0;i<576;++i)x[t][i]+=out[t][i];
 }
 if(all_logits){all_logits->clear();for(const auto& row:x){std::vector<float> y;linear_into(rmsnorm(row,weight("model.norm.weight",576),1e-5f),"model.embed_tokens.weight",49152,y);for(float value:y)if(!std::isfinite(value))throw std::runtime_error("prefill diagnostic nonfinite");all_logits->push_back(std::move(y));}}
 std::vector<float> logits;linear_into(rmsnorm(x.back(),weight("model.norm.weight",576),1e-5f),"model.embed_tokens.weight",49152,logits);
 for(float v:logits)if(!std::isfinite(v))throw std::runtime_error("prefill nonfinite logits");length_+=tokens.size();return logits;
 }catch(...){reset();throw;}
}
size_t Model::kv_capacity_bytes() const{size_t bytes=0;for(const auto& row:keys_)bytes+=row.capacity()*sizeof(float);for(const auto& row:values_)bytes+=row.capacity()*sizeof(float);return bytes;}
void Model::reset(){length_=0;for(auto& k:keys_)k.clear();for(auto& v:values_)v.clear();}
std::vector<float> Model::decode(int token){
 if(token<0||token>=49152||length_>=capacity_)throw std::invalid_argument("token/context out of range");
 try {
 StepBuffers local;auto& buffers=options_.workspace?step_buffers_[options_.tiled?1:0]:local;
 auto& x=buffers.x;auto& norm=buffers.norm;auto& q=buffers.q;auto& k=buffers.k;auto& v=buffers.v;auto& attention=buffers.attention;auto& out=buffers.out;auto& gate=buffers.gate;auto& up=buffers.up;
 const auto& emb=weight("model.embed_tokens.weight",49152*576);x.assign(emb.begin()+token*576,emb.begin()+(token+1)*576);
 for(size_t l=0;l<30;++l){std::string p="model.layers."+std::to_string(l)+".";
 rmsnorm_into(x,weight(p+"input_layernorm.weight",576),1e-5f,norm);
 linear_into(norm,p+"self_attn.q_proj.weight",576,q);linear_into(norm,p+"self_attn.k_proj.weight",192,k);linear_into(norm,p+"self_attn.v_proj.weight",192,v);
 rope(q,9,length_,100000);rope(k,3,length_,100000);
 keys_[l].insert(keys_[l].end(),k.begin(),k.end());values_[l].insert(values_[l].end(),v.begin(),v.end());
 attention.assign(576,0);
 // Contiguous Q groups map to one KV head; only initialized prefix is visible.
 for(size_t h=0;h<9;++h){size_t kh=h/3;std::vector<float> scores(length_+1);
 for(size_t t=0;t<=length_;++t){float dot=0;for(size_t d=0;d<64;++d)dot+=q[h*64+d]*keys_[l][t*192+kh*64+d];scores[t]=dot/8;}
 auto probs=softmax(scores);
 for(size_t d=0;d<64;++d){float sum=0;for(size_t t=0;t<=length_;++t)sum+=probs[t]*values_[l][t*192+kh*64+d];attention[h*64+d]=sum;}}
 linear_into(attention,p+"self_attn.o_proj.weight",576,out);for(size_t i=0;i<576;++i)x[i]+=out[i];
 rmsnorm_into(x,weight(p+"post_attention_layernorm.weight",576),1e-5f,norm);
 linear_into(norm,p+"mlp.gate_proj.weight",1536,gate);linear_into(norm,p+"mlp.up_proj.weight",1536,up);
 swiglu_into(gate,up,gate);linear_into(gate,p+"mlp.down_proj.weight",576,out);for(size_t i=0;i<576;++i)x[i]+=out[i];
 }
 std::vector<float> logits;linear_into(rmsnorm(x,weight("model.norm.weight",576),1e-5f),"model.embed_tokens.weight",49152,logits);
 for(float v:logits)if(!std::isfinite(v))throw std::runtime_error("nonfinite logits");++length_;return logits;
 } catch(...) { reset(); throw; }
}
}
