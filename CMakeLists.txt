cmake_minimum_required(VERSION 3.20)
project(cpu_llama_lab LANGUAGES CXX)
set(CMAKE_CXX_STANDARD 17)
option(CPULAB_DOUBLE_ACCUM "Diagnostic FP64 accumulation (not FP32 baseline)" OFF)
option(CPULAB_ASAN "Address sanitizer" OFF)
add_library(cpulab src/tensor.cpp src/ops.cpp src/model.cpp src/sampler.cpp src/linear_kernel.cpp)
target_include_directories(cpulab PUBLIC include)
if(CPULAB_DOUBLE_ACCUM)
 target_compile_definitions(cpulab PRIVATE CPULAB_DOUBLE_ACCUM=1)
endif()
if(MSVC)
 target_compile_options(cpulab PUBLIC /W4 /fp:strict)
 if(CPULAB_ASAN)
  target_compile_options(cpulab PUBLIC /fsanitize=address /Zi)
  target_link_options(cpulab PUBLIC /INCREMENTAL:NO /DEBUG)
 endif()
else()
 target_compile_options(cpulab PUBLIC -Wall -Wextra -ffp-contract=off)
endif()
add_executable(cpu_llama src/cli.cpp)
target_link_libraries(cpu_llama PRIVATE cpulab)
add_executable(test_tensor tests/test_tensor.cpp)
target_link_libraries(test_tensor PRIVATE cpulab)
enable_testing()
add_test(NAME tensor COMMAND test_tensor)
add_test(NAME cli_invalid COMMAND cpu_llama unknown)
set_tests_properties(cli_invalid PROPERTIES WILL_FAIL TRUE)

add_executable(test_ops tests/test_ops.cpp)
target_link_libraries(test_ops PRIVATE cpulab)
add_test(NAME ops COMMAND test_ops)

add_executable(infer src/infer.cpp)
target_link_libraries(infer PRIVATE cpulab)

add_executable(token_server src/server.cpp)
target_link_libraries(token_server PRIVATE cpulab)

add_executable(test_model tests/test_model.cpp)
target_link_libraries(test_model PRIVATE cpulab)

add_executable(test_sampler tests/test_sampler.cpp)
target_link_libraries(test_sampler PRIVATE cpulab)
add_test(NAME sampler COMMAND test_sampler)

add_executable(trace src/trace.cpp)
target_link_libraries(trace PRIVATE cpulab)

add_executable(ops_probe src/ops_probe.cpp)
target_link_libraries(ops_probe PRIVATE cpulab)

add_executable(batch_trace src/batch_trace.cpp)
target_link_libraries(batch_trace PRIVATE cpulab)

add_executable(test_session tests/test_session.cpp)
target_link_libraries(test_session PRIVATE cpulab)

add_executable(test_variants tests/test_variants.cpp)
target_link_libraries(test_variants PRIVATE cpulab)

add_executable(benchmark src/benchmark.cpp)
target_link_libraries(benchmark PRIVATE cpulab)
add_executable(allocation_probe src/allocation_probe.cpp)
target_link_libraries(allocation_probe PRIVATE cpulab)

add_executable(kernel_microbench src/kernel_microbench.cpp)
target_link_libraries(kernel_microbench PRIVATE cpulab)

add_executable(test_kernel tests/test_kernel.cpp)
target_link_libraries(test_kernel PRIVATE cpulab)
add_test(NAME kernel COMMAND test_kernel)

add_executable(benchmark_server src/benchmark_server.cpp)
target_link_libraries(benchmark_server PRIVATE cpulab)
