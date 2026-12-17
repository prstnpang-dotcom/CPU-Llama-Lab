# Third-party sources and redistribution boundaries

## Model

The implementation targets [HuggingFaceTB/SmolLM2-135M-Instruct](https://huggingface.co/HuggingFaceTB/SmolLM2-135M-Instruct/tree/5a33ba103645800d7b3790c4448546c1b73efc71), revision `5a33ba103645800d7b3790c4448546c1b73efc71`. The retrieved model card declares Apache-2.0. Retain upstream license and attribution information when obtaining or redistributing model artifacts. This repository's normal source distribution excludes original and converted weights; users obtain the pinned source separately and verify hashes.

## Workload data

[Salesforce/WikiText](https://huggingface.co/datasets/Salesforce/wikitext) is pinned to revision `b08601e04326c79dfdd32d625aee71d232d685c3`. Its retrieved data card lists CC-BY-SA-3.0 and GFDL. Dataset terms are separate from any project-code license. Full articles and recoverable token arrays are stored only in ignored local directories. The distributable research materials use article identifiers/hashes, selection rules and aggregate measurements, not a republished text corpus.

## Implemented methods and reference software

GQA, RoPE, RMSNorm and Transformer inference are established methods; citations and reading depth appear in `docs/related-work.md`. The project does not claim ownership of those methods. llama.cpp/llama2.c are comparison and architectural reading sources, not evidence that this project reproduces their performance or supports their formats. Any future code copied from upstream requires a file-specific license/provenance record.

The reference/conversion/analysis environment uses Python packages recorded in `requirements-reference-win.lock.txt`. Their upstream licenses remain applicable; the version inventory is not a relicense of dependencies. System compiler tools are not bundled with the project. Report-generation tools are separate from the frozen inference environment.

## Project release status

The local project and report are AI-assisted research artifacts. Public redistribution has not been executed. Before publishing, the owner must finalize the project-code license and public attribution, retain applicable upstream notices, and review the candidate package for private paths/credentials. No upstream endorsement, university endorsement or peer-reviewed publication is implied.
