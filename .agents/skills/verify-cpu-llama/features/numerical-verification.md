# Numerical verification
## Sub-features
Row-major matmul and malformed input rejection.
## How to get to it (user POV)
Build and invoke cpu_llama matmul with dimensions and row-major arrays on stdin.
## Driving it with Python
`python -X utf8 scripts/verify.py --suite tiny --out evidence/verification/skill-proof`
Expected PASS and all report records passed=true.
## Gotchas
Current independent cases have small integer values; no full-model or floating-error tolerance evidence yet.
