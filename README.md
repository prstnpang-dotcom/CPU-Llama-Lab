# CPU-Llama-Lab

## Research archive · December 2026

[Expanded report](docs/report-v2/report.pdf) · [LaTeX](docs/report-v2/report.tex) · [Summary](docs/report-v2/summary.pdf) · [C++ engine](src) · [Tests](tests)

Start with the [main measurements](results/main-formal-v1/raw.jsonl) and [derived results](results/derived/main-formal). The combined file has 2,160 requests. Do not concatenate session attempts with it. Warmups are separate. See the [data manifest](data/manifests/wikitext-v1/manifest.json), [data preparation](docs/data-preparation.md) and [third-party notices](THIRD_PARTY_NOTICES.md). WikiText articles, reversible input arrays and model weights stay local.

This private snapshot preserves the working source and selected evidence. Historical paths and commit IDs refer to the original lab. Some machine paths are masked. Application packages, build environments, third-party papers, weights and binary diagnostics are excluded. Historical audit and packaging scripts may need local files. See [SHA-256 inventory](SHA256SUMS) for this snapshot.


AI-assisted C++17 CPU inference engineering research for SmolLM2-135M. No CUDA required.

## Verified results

Main study:2,160 requests+144warmups; primaryL128/O128 B11/B00 **0.9943 [0.9876, 1.0009]** (95%article-bootstrap interval), no evidence for5%gain. Longer-prompt gains are exploratory. Separate strategy study72+24 and4fresh-process memory observations are accepted; statistics independently recomputed. Personal mastery remains unverified.

## Deliverables

- [Research report](docs/report-en.md) / [PDF](docs/pdf/report-en.pdf)
- [Summary](docs/summary-en.md) / [PDF](docs/pdf/summary-en.pdf)
- [Reproduction guide](docs/reproduce.md)
- [Evidence map](docs/report-evidence-map.md), [claims](docs/claims.csv), [AI disclosure](docs/AI_USAGE.md)

The frozen binary/source identities define the completed experiments. Do not overwrite evidence builds or rerun accepted studies merely to inspect them. See the reproduction guide for fresh output commands. Public GitHub upload requires confirmation.

## CPU chat and checks

```powershell
.venv/Scripts/python.exe scripts/export_weights.py --out models/smollm2-fp32 --verify-only
.venv/Scripts/python.exe scripts/chat.py --max-new-tokens 64
.venv/Scripts/python.exe -m unittest discover -s tests -p 'test_*.py'
```

Chat supports /reset,/quit, greedy and temperature/top-k sampling. It uses a Python tokenizer bridge and replays the full template each turn; top-p and repetition penalty are not implemented. The accepted research numerical mode is FP32 storage/FP64 linear accumulation. The original strict-FP32 path has a retained numerical failure. WindowsASan is not a Linux leak check.