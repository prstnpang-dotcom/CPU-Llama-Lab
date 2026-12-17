# Independent acceptance checklist — 2026-12-03

Reviewer owns review documents only. Status begins NOT_RUN; developer reports are not acceptance evidence. Applies verification-before-completion skill.

## P0 scope and environment
- Current Windows CPU, RAM, disk, compiler, CMake, Python and Git recorded; no GPU dependency.
- Research plan hash retained; source model revision/config/license fixed and full snapshot availability checked.
- Research questions, contributions, limitations and AI assistance explicit. Data manifest may remain pending before formal research, but must not be called complete.

## P1 minimum engineering baseline
- Fresh configure/build/CTest succeeds; no dependency on pre-existing build output.
- Hand-computed matmul [[58,64],[139,154]]; rank/shape/index/overflow/zero-size behavior tested.
- Python independently computes expected results, with finite checks and explicit tolerances.
- CLI usable; malformed input and deliberately failing verification return nonzero.
- Verification skill has launch/doctor/drive/evidence/cleanup and executable mapped journey; proof survives cleanup.
- Evidence contains actual commands, exit codes, source/binary hashes and environment.
- Personal explanation of shape/stride/ownership remains pending until user demonstrates it.

## P2 inference and cache
- Model loader validates missing/truncated/duplicate/overlapping/wrong-shape data and hashes.
- Embedding/RMSNorm/SwiGLU/RoPE/GQA and causal mask independently aligned.
- Full recomputation vs cached token/chunk prefill agrees; nonzero offsets/reset/capacity boundaries tested.
- Real pinned model produces logits aligned to independent reference; synthetic model alone insufficient.
- Greedy ties, invalid logits, sampling parameter boundaries explicit.
- EOS, zero generation, multi-turn reset, context overflow, UTF-8 streaming independently driven.
- Windows ASan actually run; Linux leakage checks separately NOT_RUN unless evidence exists.
- Personal forward/cache explanation remains pending. No performance-equivalence claims before correctness.

## Reporting rules
PASS applies only to demonstrated scope. PARTIAL identifies missing criteria. BLOCKED identifies concrete dependency. No claim of full project completion, open source publication, admissions advantage, or personal independent authorship without evidence.
