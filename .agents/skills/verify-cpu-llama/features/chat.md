# Chat
## Sub-features
Greedy generation, history replay, reset and exit.
## How to get to it (user POV)
Run project .venv Python scripts/chat.py.
## Driving it with Python
Pipe two prompts, /reset and /quit into scripts/chat.py; retain stdout/stderr/exit code.
## Gotchas
FP32 C++ forward only; tokenizer requires Python. No stochastic UI yet. UTF8 incomplete final tail is dropped. Long context rejects request with reset guidance; does not silently truncate.
