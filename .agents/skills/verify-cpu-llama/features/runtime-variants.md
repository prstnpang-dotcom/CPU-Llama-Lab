# Runtime variants
## Sub-features
W buffer lifetime reuse, K output/token tiling, fixed-length greedy request timing.
## How to get to it (user POV)
Build variants preset; verify build-manifest.json PASS and executable hash before every proof.
## Driving it with CLI
`build/variants/Release/test_variants.exe models/smollm2-fp32` expects12 PASS lines across tiles16/32/64 and all W/K combinations, checking17 fixed positions and8 generated token IDs.
`build/variants/Release/allocation_probe.exe models/smollm2-fp32 B10` counts operator new calls only; never use it as a speed benchmark.
## Gotchas
Correctness test binary mode must be fp32-storage-fp64-linear-v1. Independent natural-prefix HF comparison and ASan remain separate gates. B00 already reuses buffers within layers. Workspace reuse does not eliminate scores/probabilities/scratch allocations. Formal performance runner must enforce single-machine serial execution after review. Two per-condition warmups are not proof of complete cross-order carryover control.
