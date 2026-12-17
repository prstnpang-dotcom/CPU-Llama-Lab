# WikiText data preparation — no formal performance observed

2026-12-04. Source: Salesforce/wikitext, wikitext-2-raw-v1, frozen revision b08601e04326c79dfdd32d625aee71d232d685c3. Official API/card declares CC-BY-SA-3.0 and GFDL. README and three parquet files are retained in ignored data/wikitext-source; file SHA256 values are in the manifest. Do not apply the project's code license to corpus text. Default public materials contain script, hashes, article identifiers/titles and summary only, not complete texts or recoverable token arrays.

Script: scripts/prepare_wikitext.py. Reads single-equals top-level headers as article starts; double-equals section headers remain inside the same article. Body excludes top-level heading; Unicode NFC and whitespace collapse are applied before hashing/tokenization. No BOS or chat template; add_special_tokens=False. A two-article fixture checked section handling, start/end rows and final flush. Independent review is still required for parser coverage.

Observed pool: train629 articles,600 eligible; test62 articles,58 eligible; validation60 articles,60 eligible (eligibility >=640 tokens). Deterministic selection follows SHA256('20261203|split|article_id'), article_id=row_start:normalized-casefolded-title. Select12 unique train development articles; select30 test articles excluding selected development titles/document hashes; no validation fallback needed. All42 selected titles/documents unique. This does not prove the corpus was unseen in model pretraining; the experiment studies runtime, not generalization.

Frozen manifest: data/manifests/wikitext-v1/manifest.json; SHA256 3c0248f2db455fdd88646cff29f2f87873644e3cdb9b5da444b022b3b49593dc. Complete text and IDs are retained only in ignored data/wikitext-private. Validation checked42 article lengths and126 prefix hashes for L32/128/512; evidence/verification/wikitext-manifest.json. No formal model execution, loss, timing, or optimization selection was performed. Merely creating the manifest does not open the formal gate.

Tokenizer warned about a source article longer than its default2048 token metadata. This preparation only tokenizes whole articles and selects prefixes up to512; it does not feed full long articles to the model. The warning is retained as context, not suppressed into a claim of long-context inference support.

Added pyarrow23.0.1 to the project environment and refreshed requirements-reference-win.lock.txt. It reads parquet without installing a separate datasets stack. Acquisition/selection is separate from C++ execution. Before pilot, use only the12 development articles. Before formal, freeze budget choice, complete W/K correctness, P2/P3 review, schedule and run identity.

```powershell
.\.venv\Scripts\python.exe -X utf8 scripts/prepare_wikitext.py --out data/manifests/wikitext-v1-new --private-out data/wikitext-private-new
```

The script refuses to overwrite an existing manifest. Choose a new output only for a declared rerun; do not silently replace the frozen dataset selection. The example requires the pinned source parquet files already downloaded.
