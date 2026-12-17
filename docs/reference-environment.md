# Windows reference environment

Project-local Python 3.12.0 environment `.venv` was installed and actually ran FP32 CPU eager reference inference. `pip check` passed. It no longer requires the SpecDecode-Lab environment. The installed package inventory is `requirements-reference-win.lock.txt`; this is an exact-version lock, not a cryptographic wheel lock.

Recreate from the repository root (PowerShell):

```powershell
py -3.12 -m venv .venv
.\.venv\Scripts\python.exe -m pip install torch==2.8.0+cpu --index-url https://download.pytorch.org/whl/cpu
.\.venv\Scripts\python.exe -m pip install -r requirements-reference-win.lock.txt
.\.venv\Scripts\python.exe -m pip check
.\.venv\Scripts\python.exe -X utf8 scripts/export_weights.py --out models/smollm2-fp32 --verify-only
.\.venv\Scripts\python.exe -X utf8 scripts/reference_model.py --model-dir models/smollm2-135m --ids 504,3575,282,4649,314 --out evidence/reference/local-reproduction
```

The initial installation used `D:\tools\python\python.exe -m venv .venv` because that Python 3.12 interpreter already existed; the `py` launcher alternative above requires it to be registered. No CUDA runtime or GPU is required. The first CPU torch wheel download was 619.4 MB; the prior pip cache had no locally built torch wheel. Subsequent installs may reuse pip HTTP cache. Downloads and checks succeeded; no system-wide dependencies or old-project environment were changed.

Model acquisition is separately pinned to revision `5a33ba103645800d7b3790c4448546c1b73efc71`. Source/derived weights stay excluded from Git. The exact model and tokenizer hashes are retained in each reference JSON. The local environment is not portable by copying `.venv`; recreate it from commands and lock.
