# W/K implementation contract (development draft, no pilot permission)

Prerequisite: protocol-v1.1 numerical acceptance, fixed input/model/mode, reviewer signoff. This document contains no measured benefit.

## Shared numerical operator boundary
Introduce linear_into(input, output, shape, options) used by batch and single-token paths. Fix the k accumulation order for every output element; preserve FP64 multiply/accumulate and FP32 output in all four variants. Baseline B00 must remain a reasonable contiguous CPU implementation with no artificial redundant copy or reload.

## W: lifetime only
Session Workspace owns separate norm, Q/K/V, attention, residual-projection, gate, up and down buffers. Keep alias boundaries explicit: input and output must not alias unless a documented in-place operation supports it. W off uses request/step-local buffers with the same dimensions and exact operator sequence. W on only extends buffer lifetime/capacity. Do not implement W by routing decode through a different math kernel.
Instrument allocation counts in a separate build/run; never mix counter overhead into formal timing. Count grow/reallocate events and retained capacity separately. Reset clears logical cache/session contents; workspace allocations can survive.

## K: blocking only
Tiled linear implementation uses tile candidates16/32/64, supports ragged edges, and retains ascending k for every accumulation. Tile output channels and token rows with independent sums; no reassociation/fast-math. Decode matrix shape is M=1 and may receive little or negative benefit; keep it in results.

## Required pre-pilot tests
1. Four paths vs B00 on fixed-prefix logits and greedy IDs, plus independent HF tolerance gate.
2. Ragged dimensions and tiles larger than shape, batch1, empty/invalid shapes; all failures explicit.
3. Chunk/nonzero offset, capacity/reset, future causality under all four paths.
4. Workspace alias/lifetime test and ASan under all four paths.
5. Separate allocation-count diagnostic demonstrates W changes allocation count, not operation count.
6. Baseline implementation review before tile selection/pilot.

No benchmark scheduler/formal run should start solely because this plan or option flags exist.
