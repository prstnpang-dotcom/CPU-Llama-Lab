# Architecture and dependency boundaries

The implementation is deliberately specialized to the frozen SmolLM2-135M architecture. It is not a general GGUF runtime. Python performs conversion, tokenization, reference generation and experiment orchestration; model forward computation and token selection run in C++.

```mermaid
flowchart TD
    Chat[Python chat / tokenizer] --> Server[C++ token server]
    Runner[Python experiment runner] --> Bench[C++ resident benchmark server]
    Export[Fixed checkpoint export + hash validation] --> Weights[FP32 weight container]
    Weights --> Model[C++ Model]
    Server --> Model
    Bench --> Model
    Model --> Prefill[Layer-major batch prefill]
    Model --> Decode[Single-token decode]
    Model --> Full[No-cache full recomputation]
    Prefill --> Ops[RMSNorm / RoPE / GQA / SwiGLU]
    Decode --> Ops
    Full --> Ops
    Ops --> Linear[Shared linear kernel + numerical mode]
    Prefill <--> KV[Logical KV length + allocated capacity]
    Decode <--> KV
    Runner --> Raw[Append-only timings + identities]
    Raw --> Gates[Complete sessions / exact schedules / token hashes]
    Gates --> Analysis[Article-cluster analysis]
    Analysis --> Report[Figures / claims / report]
```

## Model and numerical contract

`Model` owns weights and per-layer K/V vectors. `reset()` clears logical cache state while retaining reserved storage. `prefill()` operates over token rows by layer and uses absolute positions based on the existing cache length. `decode()` appends one token. `forward_full()` is a separate layer-major no-cache computation for mechanism validation. An optional last-position-only projection avoids computing every vocabulary projection when those logits are not needed.

The research mode is FP32 storage/activation with FP64 linear accumulation, not pure FP32 arithmetic. The original strict-FP32 path and its failed tolerance checks remain recorded. Runtime W/K options do not change this mode. Changing runtime options with a live logical cache is rejected; requests reset before switching paths.

## Workspace and kernel factors

W controls whether activation/projection buffers survive across calls. B00 still has reasonable local reuse and preallocated KV storage. B10 and B11 retain separate workspace slots, avoiding accidental cross-variant workspace initialization. This does not remove all heap allocations.

K chooses a versioned blocked linear implementation. The revised family uses the baseline matrix-vector path when M=1 and blocking for M>1. Every output preserves its ascending reduction order. Tile selection is conducted on development articles before formal data collection. Previous kernel versions and their negative results are retained as separate observations.

## Validation and reproducibility boundary

The Python export gate verifies cryptographic weight/container provenance. The direct C++ loader additionally validates supported names, exact shapes, ranges and finite values; it does not itself implement the full SHA256 gate. Documented user workflows run the external gate before execution.

Timed binaries do not include allocation-probe instrumentation. The runner checks frozen identity and keeps raw records separate from derived analysis. A build-time manifest binds the executable to the code it actually compiled; later file reads are not substituted for that snapshot. The report must distinguish finite test coverage from universal correctness and distinguish independent agent review from external peer review.
