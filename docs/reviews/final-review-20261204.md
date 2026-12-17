# Independent acceptance summary — 2026-12-04

## Verdict
P2 engineering gates for **fp32-storage-fp64-linear-v1** passed within tested scope. P3 implementation plus the authorized eight-row development smoke completed. **Formal study remains NOT RUN / NOT FROZEN.** Original strict-FP32 numeric failures are retained, and personal learning remains separately pending.

## Independent evidence
- Protocol v1.1 accurately changes arithmetic mode, retains planned logits tolerance and same-mode controls.
- Real-model Release and Windows ASan full/cache/batch/chunk/causal/reset/capacity16 tests passed.
- Capacity1024 fill/reject1025/reset/invalid-prefill test independently passed.
- Synthetic32-token chunk1/5/17/32 outputs bitwise equal and pass HF gate; all16 natural whole/chunk7 comparisons independently passed (maxabs8.010864e-5).
- Live batch multi-turn sampled chat/reset, zero output and malformed-batch recovery passed.
- All12 W/K/tile combinations independently passed under Windows ASan, including17-position full/chunk/decode and8 greedy tokens; executable09915b5f09d2cc8302ed328ffe7e12e9cac5685fabeaceb6f8496940197508e5. Reviewed Release equivalent tests and natural32 four-path cases passed; corresponding source manifests agree.
- WikiText12 development/30 formal article manifests disjoint;126prefix hashes checked. No formal inference.
- Analysis9synthetic tests independently passed. Pilot report separately reproduced from raw.

## Pilot result and limitations
Eight serial measurements: first2 development articles, L32/O32, tile32, four variants, one session. Raw hash f1383bd0939e456288dfcc2443ccee83298d7c40bcfefe79a36edf719a7298a1. Same token hashes per four-path block,31decode calls,2same-instance warmups and valid timing boundaries independently checked.

Paired geometric ratios: B10/B00=0.9997708, B01/B00=0.5618928, B11/B00=0.5658944. Lower than1 means slower. Tiled variants regressed on this small workload; W is near parity. Two articles and one session are insufficient for general performance conclusions, and bootstrap interval width must not be presented as broad certainty. This is not the planned128/128primary endpoint and not a completed tile-selection pilot.

Allocation probe is separate from timing: W removes126 of12660decode new/new[] calls over15steps in the cold-prefill probe; it does not remove all allocations. K adds scratch allocations. Warmup-first duration includes inference and is not isolated workspace initialization time.

## Reliability repairs and provenance
NaN-blind checks, stale-PASS report lifecycle, source/binary binding, manifest preflight and schedule/summary identity gates have explicit evidence. Runner now uses project-wide lock, development-only inputs, append-only raw, private token inputs and token hashes. Original acceptance is immutable; v2 acceptance binds schedule/tile/row count for future use.

P2 source frozen at74698d5; see p2-source-snapshot.json. Later W/K changes are bound by build/variants/build-manifest.json, hash40d1325ad93c96dfa1f823a212ff0d6a5d01ec4b1b34368c2b6bc2034a7cc367; benchmark hashf8e8bed22245555a2090dfa21689fd827926d36c1d47a9ac44d0461846e1e40f. Dynamic source hashes captured after parallel edits are explicitly marked unsuitable as build identity.

Next: inspect tiled-kernel bottleneck and development tile selection without using formal results; retain the observed regression. Full pilot, formal protocol freeze, timed matrix, report/release, Linux leak checks and user explanation/reproduction are outstanding. No publication, admissions outcome or unaided personal authorship claim is certified.
