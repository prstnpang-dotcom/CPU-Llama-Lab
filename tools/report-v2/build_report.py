"""Assemble versioned LaTeX report from unchanged accepted results."""
import json,hashlib,re
from pathlib import Path
R=Path(__file__).resolve().parents[2];D=R/'docs/report-v2'
def load(p):return json.loads((R/p).read_text(encoding='utf8'))
main=load('results/derived/main-formal/report.json');mech=load('results/derived/mechanism-formal/report.json');ex=load('evidence/report-v2/examples.json')
primary=next(r for r in main['results'] if r['primary_endpoint'])
def ci(e,key='paired_geometric_speedup'):return f"{e[key]:.6f} [{e['ci95'][0]:.6f}, {e['ci95'][1]:.6f}]"
tables={}
tables['MAIN']='\n'.join(f"{r['L']}/{r['O']} & "+' & '.join(ci(r['comparisons'][v+'/B00']) for v in ['B10','B01','B11'])+r' \\' for r in main['results'])
tables['PHASE']='\n'.join(f"{r['L']}/{r['O']} & {r['request_ms_ratio']:.6f} & {r['prefill_ms_ratio']:.6f} & {r['decode_ms_ratio']:.6f}"+r' \\' for r in ex['decomposition'])
tables['ARTICLE']='\n'.join(f"{i+1} & {r['baseline_ms']:.4f} & {r['variant_ms']:.4f} & {r['ratio']:.9f} & {r['log_ratio']:.9f}"+r' \\' for i,r in enumerate(ex['actual_first_article']))
b=primary['comparisons']['B11/B00']
tables['SESSION']='\n'.join(f"{i+1} & {b['per_session'][s]:.9f} & {b['leave_one_session_out'][s]:.9f}"+r' \\' for i,s in enumerate(b['per_session']))
memory=[json.loads(x) for x in (R/'results/mechanism-memory-v1/raw.jsonl').read_text().splitlines()]
tables['MEMORY']='\n'.join(f"{r['L']} & {r['variant']} & {r['kv_active_bytes']:,} & 45.00 & {r['peak_working_set_bytes']/2**20:.3f}"+r' \\' for r in memory)
text=r'''\documentclass[11pt]{article}
\usepackage[margin=0.82in]{geometry}
\usepackage[T1]{fontenc}
\usepackage{lmodern,amsmath,amssymb,booktabs,longtable,array,graphicx}
\usepackage[hidelinks]{hyperref}
\setlength{\parskip}{5pt}\setlength{\parindent}{0pt}
\setlength{\emergencystretch}{2em}
\newcommand{\obs}{\textbf{Observed evidence.} }
\newcommand{\theory}{\textbf{Derived model.} }
\newcommand{\illustration}{\textbf{Hypothetical illustration.} }
\newcommand{\posthoc}{\textbf{Post-hoc description.} }
\newcommand{\R}{\mathbb{R}}
\title{CPU-Llama-Lab\\Correctness-Gated CPU Inference:\\Theory, Paired Experiments and Statistical Interpretation}
\author{AI-assisted engineering research; personal mastery separately unverified}
\date{Expanded report v2 --- 6 December 2026}
\begin{document}
\maketitle
\begin{abstract}
This report connects a checkpoint-specific C++ CPU inference engine to its performance models, numerical guarantees and frozen statistical analysis. The main study comprises 30 articles, six workloads, four implementation paths and three repeated sessions: 2,160 accepted requests plus 144 warmups. The prespecified L128/O128 combined-path speed ratio is 0.9942916653, with a 95\% article-bootstrap interval [0.9875875436, 1.0008510795]. It does not support the 1.05 practical target. Exploratory long-prompt improvements coexist with shorter-workload regressions. A separate 72-request comparison concerns complete recomputation versus batched-prefill/cached-decode strategies, not an isolated cache effect. Four memory observations verify logical KV storage accounting. We derive the estimands, uncertainty calculation, interaction and argmax stability bound; distinguish theory, measured evidence and illustrative assumptions; and retain the original failures, confounds and limitations. This revision runs no new inference or timing experiments and changes no frozen design, raw record or formal estimate. It is a technical report, not a peer-reviewed publication.
\end{abstract}

\section{Research questions, evidence categories and system}
The main question is whether workspace reuse ($W$) and blocked linear computation ($K$) reduce warm-model request latency under a fixed correctness criterion. Secondary questions concern workload dependence, end-to-end inference strategies, memory accounting and numerical stability. This order matters: running correctly, becoming faster, and generalizing to other environments are different claims.

Throughout, \emph{observed evidence} means accepted project measurements; \emph{derived model} means algebra under explicit assumptions; \emph{hypothetical illustration} means invented numbers for explanation; and \emph{post-hoc description} means a newly tabulated calculation from existing records, not a new endpoint or experiment. Literature supports general methods, never externally validates this project's effect size.

The C++17 core targets SmolLM2-135M-Instruct (revision \texttt{5a33ba10}): 30 layers, hidden width 576, nine query heads, three KV heads, head dimension 64, intermediate width 1536 and tied input/output embeddings. It includes embedding, RMSNorm, SwiGLU, RoPE, causal GQA, batched Prefill and incremental Decode. Python supplies tokenizer/chat bridges, weight export and reference checks; forward computation is in C++. GQA, RoPE and RMSNorm reproduce established mechanisms \cite{gqa,rope,rms}; none is claimed as an invention here.

The research mode stores weights, activations and caches in FP32 but forms products and reductions in linear layers in FP64 before returning FP32 values. Other operations retain their implemented FP32 behavior. This is neither pure FP32 inference nor an all-FP64 reference network. Strict-FP32 failure evidence remains separate.

\section{Performance models and what an improvement means}
\subsection{Ratio direction, percentages and the unchanged primary finding}
Let $T_0>0$ and $T_v>0$ be baseline and variant times for the same workload, in milliseconds. Define the dimensionless speed ratio $S$, latency reduction $D$ and latency increase $A$:
\begin{equation}\label{eq:speed}
S=\frac{T_0}{T_v},\qquad D=100\left(1-\frac{1}{S}\right)\%,\qquad A=100\left(\frac{1}{S}-1\right)\%.
\end{equation}
Thus $S>1$ favors the variant. The expression $100(S-1)$ is a percentage increase in reciprocal-time speed for a fixed workload, not a percentage decrease in latency. For example, $S=1.25$ means 20\% less latency, not 25\%. These quantities refer to the paired geometric estimand below; they are not a ratio of aggregate elapsed totals or an arithmetic mean of percentage changes.

\obs The primary $\widehat S=0.9942916653$ implies $A=0.5741107\%$. If, solely for interpretation, baseline time were 100 ms, the corresponding ratio would give 100.5741 ms; 100 ms is not a measured project latency. Transforming the accepted ratio interval $[\ell,u]$ requires reversing the endpoints for the decreasing function $1/S$:
\begin{equation}\label{eq:ci-transform}
\mathrm{CI}_{A}=100\left[\frac1u-1,\frac1\ell-1\right]\%
=[-0.0850356\%,\;1.2568462\%].
\end{equation}
This is a transformation of the existing interval, not a fresh bootstrap calculation. The original interval crosses 1, so it does not establish a speed gain, a slowdown, or equivalence. Its upper endpoint is far below 1.05: the predeclared practical speed-ratio target is not supported in the observed setting. A 1.05 speed ratio itself corresponds to approximately 4.762\% latency reduction, not exactly 5\% latency reduction.

\subsection{Amdahl-style bound and phase dilution}
\theory For a fixed request, suppose a fraction $f$ of baseline time can be sped up by a factor $s$, with all other work unchanged and no new overhead. Splitting $T_0$ into two parts gives the familiar Amdahl-style component model \cite{amdahl}:
\begin{align}
T_v&=(1-f)T_0+\frac{fT_0}{s},\quad 0\leq f<1,\quad s>0,\label{eq:amdahl-time}\\
S&=\frac{1}{(1-f)+f/s},\qquad \lim_{s\to\infty}S=\frac{1}{1-f}.\label{eq:amdahl}
\end{align}
The modern normalized formula is derived here from a fixed-work decomposition; it is not a verbatim formula attributed to the original paper. Added overhead $\Delta\geq0$ contributes $\Delta/T_0$ to the denominator and lowers the ideal gain. Changes to other phases invalidate the simple two-part assumption.

\illustration If removable allocation work were only $f=0.01$ of baseline time, even eliminating it would give $S_{\max}=1/0.99=1.010101$. The 1\% fraction is \emph{not measured in this project}. Allocation counts are not time shares. Workspace reuse retains selected buffers rather than all temporary allocations; this argument cannot prove why the observed $W$ result occurred.

For the actual timing boundary, let $R$ be reset/setup time, $P$ the Prefill region (including selection of the first output), and $D_{\mathrm{dec}}$ the recorded region for the remaining $O-1$ steps (including their selection and loop overhead). All are milliseconds:
\begin{equation}\label{eq:phases}
T_{\mathrm{req}}=R+P+D_{\mathrm{dec}},\qquad
D_{\mathrm{dec}}=\sum_{t=1}^{O-1} d_t.
\end{equation}
The per-step $d_t$ is conceptual accounting; the benchmark records the combined Decode region, not each $d_t$. In \texttt{benchmark\_server.cpp}, $R$ is the interval before \texttt{prefill\_start}; loading, tokenization, printing and log writing are outside the request boundary. This is not interactive end-to-end time to first token. If phase shares are $\alpha_R,\alpha_P,\alpha_D$ in a single baseline request and each phase receives speed factor $s_R,s_P,s_D$, then
\begin{equation}\label{eq:phase-speed}
S_{\mathrm{req}}=\left(\frac{\alpha_R}{s_R}+\frac{\alpha_P}{s_P}+\frac{\alpha_D}{s_D}\right)^{-1},
\quad \alpha_R+\alpha_P+\alpha_D=1.
\end{equation}
For instance, hypothetical $\alpha_P=0.2$, $\alpha_D=0.8$, $s_P=2$, $s_D=1$ gives only $1/0.9=1.1111$ overall. Geometric means of phase ratios cannot simply be added or inserted into this single-request formula with arbitrary mean shares.

\subsection{Matrix shape and blocking: plausible mechanisms, not measured counters}
For a projection $X\in\R^{m\times k}$, $W\in\R^{n\times k}$ and $Y=XW^\top\in\R^{m\times n}$, dense arithmetic is approximately $2mkn$ floating-point operations. A single-read/write idealization with $b$ bytes per stored value gives
\begin{equation}\label{eq:intensity}
\mathcal I_{\mathrm{ideal}}\approx\frac{2mkn}{b(mk+kn+mn)}\quad\text{operations per byte}.
\end{equation}
This is an illustrative traffic model, not measured DRAM/cache traffic; it omits rereads, scratch and conversion costs, and FP64 reduction arithmetic does not turn FP32 weight storage into 8-byte storage. Blocking can change reuse and loop overhead, while cache/TLB constraints matter \cite{goto}. That general rationale does not establish which bottleneck dominates this implementation.

For Prefill, $m$ can be the prompt/chunk length; for incremental Decode, $m=1$. The inspected \texttt{linear\_kernel.cpp} uses the direct matrix-vector path at $m=1$ for the accepted fallback kernel. B00 already traverses multiple prompt rows and uses KV caching; it is not a deliberately naive no-cache baseline. No hardware-counter evidence proves a cache-bandwidth explanation, and no affinity or calibrated thermal control was introduced after observing results.

\section{KV storage: shape, units and generation indexing}
Let $B$ be batch size, $N_\ell$ layers, $H_{\mathrm{KV}}$ KV heads, $d_h$ values per head, $n_c$ cached positions and $b$ bytes per value. Each layer stores one K and one V array with $B H_{\mathrm{KV}}n_c d_h$ values each. Therefore
\begin{equation}\label{eq:kv}
M_{\mathrm{active}}=2B N_\ell H_{\mathrm{KV}}d_h n_c b\quad\text{bytes}.
\end{equation}
The factor 2 is K plus V. GQA uses KV-head count, not query-head count. Per-layer reuse of previously processed keys and values is the caching principle \cite{hf}; the following byte calculation is a project-specific derivation, not a quoted performance claim.

\obs At $B=1$, $N_\ell=30$, $H_{\mathrm{KV}}=3$, $d_h=64$, $b=4$ (FP32), storage per cached token is
\begin{equation}\label{eq:per-token}
c_{\mathrm{KV}}=2\cdot1\cdot30\cdot3\cdot64\cdot4=46{,}080\ \text{bytes/token}.
\end{equation}
Prefill consumes $L$ input tokens and predicts output token $y_1$. The next step feeds $y_1$ to predict $y_2$, and so on. Generating $O$ output tokens uses $O-1$ additional inputs; the last generated token $y_O$ is not fed back when generation stops. Consequently
\begin{equation}\label{eq:cache-length}
n_c=L+(O-1),\qquad M_{\mathrm{active}}=46{,}080[L+(O-1)].
\end{equation}
At $O=32$, the cases are $46{,}080(32+31)=2{,}903{,}040$ bytes and $46{,}080(128+31)=7{,}326{,}720$ bytes. Capacity is separately provisioned for 1,024 positions: $46{,}080\times1{,}024=47{,}185{,}920$ bytes $=45$ MiB, using $1\,\mathrm{MiB}=2^{20}$ bytes.

\begin{table}[htbp]\centering\small
\begin{tabular}{rr r r r}\toprule
$L$ & Path & Active KV (bytes) & Capacity (MiB) & Peak working set (MiB)\\\midrule
@@MEMORY@@
\bottomrule\end{tabular}
\caption{Accepted memory observations: one article, one fresh process per cell. These are four descriptive observations, not replicated uncertainty estimates.}\label{tab:memory}
\end{table}
Active logical KV, reserved capacity and process working set are different quantities. The process includes weights, code and temporary buffers, and virtual reservation need not equal resident pages. A has zero persistent active KV but reserves the same capacity and creates temporary K/V values during full-prefix computation. Zero active cache is not zero allocated memory. PagedAttention studies memory management and serving throughput under different conditions \cite{paged}; its claims cannot be compared numerically with this study's strategy ratios.

\section{Frozen experiment and estimands}
\subsection{Design, sample sizes and exclusions}
The device is an AMD Ryzen 9 7945HX under Windows 11, about 15.69 GiB reported RAM, MSVC 19.44.35230 and CMake 3.31.6-msvc6. Inference uses one software thread. The tested binary hash begins \texttt{0debf506}, build manifest \texttt{099f61fc}, source commit \texttt{989a21c}; full identities remain in the original freezes. Timing is conditional on this build, device and observed sessions.

WikiText revision \texttt{b08601e0} supplies deterministically reconstructed articles and recorded hash selection, with pinned tokenization and development/formal overlap checks. Twelve training articles selected common tile 32 from 16/32/64 using 36 development measurements and a predeclared 1\% tie rule. Tile16/tile32 and tile64/tile32 geometric time ratios were 1.0410 and 1.3980. The budget pilot led to the full main design before formal outcomes; sample size was budget-constrained, not justified by a completed prospective power analysis.

The main design crosses $L\in\{32,128,512\}$, $O\in\{32,128\}$ and four paths. B00 has neither $W$ nor $K$; B10 has $W$ only, B01 $K$ only and B11 both. Thirty articles and three fresh-process sessions produce $30\times6\times4\times3=2{,}160$ measurements, plus 144 development warmups. Randomized complete blocks use balanced Latin rotations. Cooling is at least 600 seconds between sessions. Fixed-length generation ignores EOS; paired token hashes must agree. A separate E2 uses six selected articles, two lengths, two strategies and three sessions: 72 measurements and 24 warmups.

Main session3 attempt1 was sleep-interrupted and its entire 223-row attempt was invalidated, including the sleep-spanning observation and failure. Accepted session3 is a complete replacement, not stitched data. The new keep-awake wrapper is an operational difference and possible session confound; it cannot stop explicit user/application sleep. Failures and power-event evidence are retained. Repetition and uncertainty must be considered at the levels where variation arises \cite{kalibera}; the present study does not implement that paper's full multilevel repetition-allocation procedure.

\subsection{Indices, pairing and geometric aggregation}
Let $i=1,\ldots,n$ index articles ($n=30$ main; $n=6$ E2), $j=1,\ldots,J$ index recorded sessions ($J=3$), $q=(L,O)$ index a workload, and $v$ index a path. $T_{ijqv}>0$ denotes request latency in milliseconds. Let $v=00$ denote B00 in the main study; all logarithms are natural. Define
\begin{align}
r_{ijqv}&=\log\frac{T_{ijq,00}}{T_{ijqv}},\label{eq:pair}\\
\bar r_{iqv}&=\frac1J\sum_{j=1}^J r_{ijqv},\qquad
\widehat\mu_{qv}=\frac1n\sum_{i=1}^n\bar r_{iqv},\label{eq:average}\\
\widehat S_{qv}&=\exp(\widehat\mu_{qv})
=\prod_{i=1}^n\prod_{j=1}^J
\left(\frac{T_{ijq,00}}{T_{ijqv}}\right)^{1/(nJ)}.\label{eq:geo}
\end{align}
First compare matched article/session/workload cells, then average sessions inside each article, then weight articles equally. This avoids giving a slow article more weight merely because its absolute times are larger. The product form holds because the accepted design is balanced; silently dropping cells would change the interpretation and is rejected by the gates. For E2 replace the numerator by $T_{ijq,A}$ and denominator by $T_{ijq,B00}$.

Geometric aggregation targets proportional normalized effects \cite{fleming}. It is not a universal rule for averaging arbitrary quantities. For hypothetical ratios 2 and $1/2$, the geometric mean is 1 whereas the arithmetic mean is 1.25; reversing the two systems preserves the geometric reciprocal relation, but the arithmetic ratio average can favor both directions. If the question were total time saved over a deployment mixture, a separately specified weighted-total estimand would be needed. Nothing here converts the geometric summary into production throughput.

\subsection{Article-cluster bootstrap and interval scope}
The frozen code draws $n$ article indices with replacement per bootstrap replication $b=1,\ldots,B_{\mathrm{boot}}$, with $B_{\mathrm{boot}}=10{,}000$ and seed 20261203:
\begin{align}
I_{b1},\ldots,I_{bn}&\overset{\mathrm{iid}}\sim\mathrm{Uniform}\{1,\ldots,n\},\label{eq:indices}\\
\widehat\mu^*_{b,qv}&=\frac1n\sum_{a=1}^n\bar r_{I_{ba},qv},\qquad
\widehat S^*_{b,qv}=\exp(\widehat\mu^*_{b,qv}),\label{eq:bootstrap}\\
\mathrm{CI}_{.95}&=\left[Q_{.025}(\widehat S^*_{1:B,qv}),
Q_{.975}(\widehat S^*_{1:B,qv})\right].\label{eq:percentile}
\end{align}
Here $a$ indexes positions in a resampled article list, and $Q_p$ is the empirical quantile. All sessions and conditions of an article travel together. The same sampled-index matrix is reused across workloads and comparisons in the main summarizer, retaining their article-level relation. NumPy 2.4.2 uses its default linear quantile interpolation; Appendix~\ref{app:bootstrap} states the exact calculation.

Bootstrap is grounded in resampling the empirical distribution \cite{efron}; the algorithm here is the frozen project choice. Its uncertainty interpretation treats selected articles as approximately exchangeable, independent clusters conditional on the observed environment, with dependence retained within clusters. Deterministic corpus selection and common-session drift limit population generalization. Sessions are not resampled or treated as three independent devices/dates, and arbitrary dependence between articles is not resolved. With only six E2 articles, the empirical distribution is especially limited. Neither a general bootstrap citation nor a PASS code check proves actual 95\% coverage for this selected workload.

The 2,160 requests are not 2,160 independent clusters; likewise the 2,560 numerical position/path entries are correlated coverage. These intervals do not encompass all future thermal, scheduling, build or hardware uncertainty. They are percentile intervals, not posterior probabilities that a fixed parameter lies in the observed interval. Secondary intervals are exploratory and non-simultaneous; no multiplicity-adjusted discoveries or unperformed power calculation are claimed.

\subsection{Factorial interaction and session sensitivity}
For one matched cell, write the log-latency interaction
\begin{equation}\label{eq:interaction}
I_{ijq}=\log T_{ijq,11}-\log T_{ijq,10}-\log T_{ijq,01}+\log T_{ijq,00}
=\log\frac{T_{ijq,11}T_{ijq,00}}{T_{ijq,10}T_{ijq,01}}.
\end{equation}
Zero interaction is multiplicativity on the time scale. Average $I$ first across sessions then articles and bootstrap article means without exponentiating to report the log-latency interval. Negative $I$ means the combined latency is below the multiplicative prediction of the separate effects. Algebra yields
\begin{equation}\label{eq:interaction-speed}
\widehat S_{11}=\widehat S_{10}\widehat S_{01}\exp(-\widehat I).
\end{equation}
Thus a favorable interaction does not imply $S_{11}>1$ if individual effects are unfavorable. Appendix~\ref{app:interaction} supplies a counterexample and the observed calculation. Interaction is not inferred merely because one comparison crosses a threshold and another does not.

Session and leave-one-session-out (LOSO) summaries retain the same articles:
\begin{equation}\label{eq:loso}
\widehat S^{(j)}=\exp\left(\frac1n\sum_i r_{ijqv}\right),\qquad
\widehat S^{(-j)}=\exp\left(\frac1n\sum_i\frac1{J-1}\sum_{k\ne j}r_{ikqv}\right).
\end{equation}
These are sensitivity descriptions, not independent replications or confidence intervals for future sessions. A separately retained bootstrap seed 20261206 assesses Monte Carlo sensitivity only; it never replaces the frozen seed.

\section{Results and what they support}
\subsection{Primary and secondary performance}
\obs The accepted main ratios with 95\% percentile intervals are:
\begin{table}[htbp]\centering\scriptsize
\begin{tabular}{lrrr}\toprule
$L/O$ & B10/B00 & B01/B00 & B11/B00\\\midrule
@@MAIN@@
\bottomrule\end{tabular}
\caption{Speed ratio means baseline time divided by path time. Primary endpoint: B11/B00 at 128/128; other entries are exploratory and not simultaneous intervals.}
\end{table}
The negative primary finding is retained. Long-prompt gains cannot replace a prespecified endpoint after observing results. At L512/O32, the B11 ratio 1.285945 corresponds to approximately 22.236\% latency reduction; at L512/O128, 1.209564 corresponds to approximately 17.326\%. These are transformations of exploratory geometric estimates, not whole-workload elapsed savings. Exact transformations are reproducible from the source ratios.

\begin{figure}[htbp]\centering
\includegraphics[width=\linewidth]{../figures/main-formal/workload-speedups.png}
\caption{Original accepted main-study figure, unchanged. Thirty article clusters and three recorded sessions. The dotted line is the 1.05 speed-ratio practical reference.}
\end{figure}

\posthoc Existing phase fields yield the following B00/B11 geometric ratios using the same article/session averaging. No new intervals or hypothesis tests were added for this decomposition.
\begin{table}[htbp]\centering
\begin{tabular}{lrrr}\toprule
$L/O$ & Request ratio & Prefill-region ratio & Decode-region ratio\\\midrule
@@PHASE@@
\bottomrule\end{tabular}
\caption{Descriptive re-tabulation of accepted timings only; not a new prespecified analysis. Definitions follow the original timer boundaries, including selection overhead.}\label{tab:phases}
\end{table}
The table supports workload dependence in the recorded phases: long-prompt Prefill improves while Decode remains near one. It is compatible with the accepted $m=1$ fallback and phase dilution. It does not isolate allocation overhead or prove a cache/TLB mechanism. The primary workload has neither a clear Prefill improvement nor an overall gain. Reconstructing the request ratio requires request-level phase values, not adding the table's geometric means.

\begin{table}[htbp]\centering
\begin{tabular}{rrr}\toprule
Session & Primary ratio in session & Ratio excluding that session\\\midrule
@@SESSION@@
\bottomrule\end{tabular}
\caption{Observed main L128/O128 B11 sensitivity. Session3 used a reviewed keep-awake wrapper after the invalidated sleep attempt; excluding it does not demonstrate a primary gain.}
\end{table}
The primary interaction is $-0.0093172254$, interval $[-0.0170059834,-0.0017379789]$. It is compatible with less-than-multiplicative combined cost while the combined path remains slower in point estimate. For the exploratory L128/O32 interaction, the frozen-seed upper CI endpoint is approximately \mbox{$+9.974\times10^{-5}$}; the secondary-seed endpoint is approximately \mbox{$-1.4165\times10^{-4}$}. This near-zero sign crossing is disclosed as Monte Carlo sensitivity, not used to select a favorable seed or claim a robust sign.

\subsection{Strategy comparison and numerical evidence}
E2 gives B00-over-A ratios 26.678995 [26.535090, 26.834495] at L32/O32 and 39.249056 [38.925473, 39.531903] at L128/O32. A repeatedly computes the full prefix using per-token projections; B00 uses layer-major batched Prefill and cached Decode. Cache use and projection organization are confounded. These are end-to-end strategy ratios, not isolated causal KV-cache benefits, and not comparisons against vLLM or llama.cpp. All paired generated-token hashes agree. Four separately measured memory cells agree with Eq.~\eqref{eq:kv}.

The real-logit gate passed for 32 development fixture/path combinations under the unchanged mixed tolerance; the largest final-logit error was $8.0108642578125\times10^{-5}$. All 2,560 position/path entries matched top-1 and satisfied the sufficient condition derived next. Four original AI-assisted texts, two nested prefix lengths and four equal paths are overlapping coverage, not independently sampled accuracy examples.

\section{Numerical agreement and argmax stability}
\subsection{Elementwise tolerance is not token agreement}
Let $z_k$ be a reference output element and $\widehat z_k$ the C++ value, both finite. Absolute tolerance $a$ has output-value units and relative tolerance $r$ is dimensionless:
\begin{equation}\label{eq:tolerance}
|\widehat z_k-z_k|\leq a+r|z_k|\qquad\text{for every }k.
\end{equation}
Operator tests use $(a,r)=(10^{-5},10^{-4})$; real-model logits use $(10^{-4},10^{-3})$. Near zero, the absolute term prevents unstable relative comparisons; at larger magnitudes, the relative term permits scale-dependent error. For a hypothetical reference logit $z_k=0.01$, the real-logit threshold is $0.00011$; for $z_k=10$, it is $0.0101$. These are illustrative thresholds, not observed errors. Top-1 agreement cannot waive a failed elementwise gate.

The strict-FP32 path retained a failure including 47 discrepant logits at one position despite agreeing top-1. Changing linear arithmetic was a separate mode choice supported by development diagnostics, not permission to relax the tolerance. Earlier hidden-boundary error reached 0.0146484375; smaller final-logit discrepancy does not establish a small error at every layer. Floating-point non-associativity and batched/sliced differences are documented generally \cite{pytorch}; the pinned HF CPU FP32 reference is a comparator, not mathematical truth. Passing these tests does not imply that LLM inference inherently requires FP64.

\subsection{A sufficient argmax condition, with proof}
Let $z\in\R^V$ and $\widehat z\in\R^V$ be finite reference and actual logits at one position, $V$ the vocabulary size, and $k^*$ the \emph{unique} largest reference index. Define
\begin{equation}\label{eq:margin}
\epsilon=\max_{1\leq k\leq V}|\widehat z_k-z_k|,\qquad
\Delta=z_{k^*}-\max_{k\ne k^*}z_k>0.
\end{equation}
For any competitor $k\ne k^*$, triangle bounds give
\begin{align}
\widehat z_{k^*}&\geq z_{k^*}-\epsilon,\qquad
\widehat z_k\leq z_k+\epsilon,\\
\widehat z_{k^*}-\widehat z_k
&\geq (z_{k^*}-z_k)-2\epsilon
\geq\Delta-2\epsilon.\label{eq:margin-proof}
\end{align}
Hence $\Delta>2\epsilon$ implies a unique actual maximum at $k^*$ and matching argmax. Strict inequality matters: at equality the actual logits may tie. The converse is false: failing the sufficient inequality does not prove a token flip. This elementary bound is derived here, not claimed as a new theorem, and concerns the compared position only rather than every possible future generated prefix.

\obs In retained \texttt{library-32}, B00, position0, $\Delta=0.2495555878$ and $\epsilon=0.00006198883057$. Thus $2\epsilon=0.0001239776611<\Delta$ and both top-1 indices are 198. The diagnostic-wide minimum margin is 0.00025177001953125, but global minima/maxima do not replace the recorded per-position comparisons. All entries satisfy the bound; no first-divergence replay is fabricated when no flip was observed. Appendix~\ref{app:numerics} provides counterexamples for the converse and equality case.

\section{Limits, failures, contribution and reproducibility}
The original short tiled pilot gave a ratio about 0.566 (roughly 1.77 times the baseline latency). A 550-record microbenchmark showed that retained scratch alone did not resolve the one-row regression; the direct Decode fallback addressed that implementation path. The formal primary result still failed the practical target. Mechanism pilot v1 timed out at 300 seconds, and the independently accepted pre-result v1.3 amendment increased mechanism timeout to 1,200 seconds. An orphan pilot and the sleep-invalidated formal attempt are retained, not retroactively labelled successful.

One device, one model, one software thread, selected English articles, no core pinning, no calibrated temperature/frequency and common-session environment constrain interpretation. Confidence intervals do not model all these uncertainty sources. E2 has only six selected articles and known confounding. Memory has one process per cell and no inferential interval. The experiment does not establish downstream model quality, production concurrency, energy efficiency, SIMD/CUDA gains or industrial-library parity. Top-p and repetition penalty remain unimplemented; chat uses a Python tokenizer bridge and replays the full template across turns. Windows ASan checks (12 accepted combinations) are not Linux leak testing. Clean-machine rebuilding and user mastery remain unverified. Frozen runner sleep/plausibility detection and stale intermediate status labels remain documented post-study limitations.

Original numerical/source lineage, 74 final harness tests, frozen gates, independent recomputation of 192 main and 22 E2 numbers within $10^{-12}$ relative error, and exact same-machine analysis reproduction remain the accepted evidence. Historical build-manifest bytes were reconstructed from embedded JSON: 27 C++/header files and two CMake files, plus the trace binary, match the final build; harness/build metadata differ and are disclosed. The old report, raw data, code, formal estimates and signed 100-file manifest remain unchanged. This revision adds a separately reviewed explanatory script and document manifest; it does not rerun inference or the old test suite.

The contribution is an auditable engineering investigation of established mechanisms, not a new architecture or a published scientific result. The user set the objective and scope; Claude and Codex assisted design, implementation, execution, review and writing. A separate review agent checks this expansion. Agent review is not external peer review, and user independent implementation or oral-defense mastery is not established. Public GitHub release remains unauthorized. Source/converted model weights, full private corpus content and secrets must not be uploaded with the report.

\appendix
\section{Notation and dimensions}\label{app:notation}
\begin{longtable}{p{0.20\linewidth}p{0.69\linewidth}}
\toprule Symbol & Meaning and units\\\midrule\endhead
$L,O$ & Prompt and generated output lengths, in tokens. The accepted timings use fixed $O$.\\
$i,j,q,v$ & Article, session, workload $(L,O)$ and path indices; $v\in\{00,10,01,11\}$ for the main study.\\
$n,J$ & Number of article clusters and recorded sessions; main $(30,3)$, E2 $(6,3)$.\\
$T_{ijqv},T_0,T_v$ & Request latency, milliseconds, positive. $0$ denotes a matched baseline.\\
$S,D,A$ & Dimensionless baseline/variant speed ratio; latency reduction and increase, percent.\\
$f,s,\Delta_{\rm overhead}$ & Optimizable baseline time fraction, component speed factor, added overhead time (the text uses $\Delta$ only locally for that example). No allocation-time fraction is measured.\\
$R,P,D_{\rm dec},d_t$ & Setup, Prefill region, Decode region and conceptual step times, milliseconds.\\
$\alpha_R,\alpha_P,\alpha_D$ & Single-request baseline time shares summing to one.\\
$m,k,n_{\rm out},b$ & Matrix row count, input width, output width and stored bytes/value. Section2.3 uses local $n$ for output width, unrelated to article count.\\
$\mathcal I$ & Illustrative arithmetic intensity, operations/byte.\\
$B,N_\ell,H_{\rm KV},d_h,n_c$ & Batch size, layers, KV heads, values/head and cached positions. All are counts.\\
$M_{\rm active},c_{\rm KV}$ & Bytes of active KV and bytes per token. MiB uses $2^{20}$ bytes.\\
$r_{ijqv},\bar r_{iqv},\widehat\mu$ & Dimensionless log ratio, within-article average and across-article mean.\\
$B_{\rm boot},I_{ba},Q_p$ & Bootstrap replicate count, sampled article index and quantile operator. Bootstrap count is distinct from inference batch $B$.\\
$I_{ijq},\widehat I$ & Log-latency interaction and its averaged estimate. Distinct from bootstrap index $I_{ba}$.\\
$z_k,\widehat z_k,V,k^*$ & Reference/actual logit, vocabulary size and unique reference maximum index.\\
$a,r,\epsilon,\Delta$ & Absolute tolerance (logit units), relative tolerance, maximum absolute logit error and top-two gap. $r$ in this numerical section is not a paired log ratio.\\
\bottomrule
\end{longtable}

\section{Worked paired example and bootstrap implementation}\label{app:bootstrap}
\obs The first article in sorted ID order, \texttt{formal-00}, is used for illustration by a deterministic rule, not because its effect is favorable. At L128/O128:
\begin{center}\small
\begin{tabular}{rrrrr}\toprule Session & B00(ms) & B11(ms) & $T_{00}/T_{11}$ & $\log(T_{00}/T_{11})$\\\midrule
@@ARTICLE@@
\bottomrule\end{tabular}
\end{center}
Its mean log ratio is @@ARTICLELOG@@ and its geometric ratio is @@ARTICLEGEO@@. The formal primary estimate is obtained by averaging \emph{all 30 article mean logs}, not exponentiating this one article or pooling the raw elapsed times. Run IDs and all article mean logs are preserved in \texttt{evidence/report-v2/examples.json}.

The following pseudocode states the frozen computation rather than adding a new method:
\begin{verbatim}
article_log[i] = mean_j(log(T00[i,j] / T11[i,j]))
index = default_rng(20261203).integers(0, n, (10000,n))
boot[b] = exp(mean_a(article_log[index[b,a]]))
estimate = exp(mean_i(article_log[i]))
interval = quantile(boot, [0.025,0.975], method="linear")
\end{verbatim}
The existing main code computes a difference of logs; the explanatory script uses a log of the ratio. They agree to the verified floating-point tolerance rather than requiring identical intermediate arithmetic. A first seeded resampled article list can contain duplicates and omit other articles; the stored first-draw ratio is @@BOOTFIRST@@. It is one bootstrap draw, not an alternative estimate to select.

For sorted bootstrap ratios $s^*_{(1)}\leq\cdots\leq s^*_{(B)}$, default linear interpolation uses zero-based $h=(B-1)p$, $k=\lfloor h\rfloor$, $\gamma=h-k$ and
\begin{equation}\label{eq:quantile}
Q_p=(1-\gamma)s^*_{(k+1)}+\gamma s^*_{(k+2)},
\end{equation}
for the interior quantiles used here. With $B=10{,}000$, $p=.025$ gives $h=249.975$, so the 250th and 251st ordered values are interpolated; $p=.975$ gives $h=9749.025$, using the 9750th and 9751st. The code quantiles are taken on exponentiated bootstrap draws; quantile interpolation and exponentiation need not commute exactly at finite sample size. An explanation that silently replaces this step by exponentiated interpolated log quantiles would not exactly describe the frozen implementation.

The seed fixes Monte Carlo sampling for reproducibility; it does not remove sampling uncertainty. The extra seed is an existing robustness check, not a search for significance. Hypothetical normalized ratios $(2,1/2)$ yield $(2+1/2)/2=1.25$ arithmetically but $\exp[(\log2+\log(1/2))/2]=1$ geometrically. Both means answer well-defined but different questions; the frozen estimand is the latter.

\section{Interaction derivation and a counterexample}\label{app:interaction}
For one cell, $\log S_{10}=\log T_{00}-\log T_{10}$ and similarly for 01 and 11. Subtracting the first two from the third gives $\log S_{11}-\log S_{10}-\log S_{01}=-I$. Averaging balanced cells preserves this linear identity; exponentiation gives Eq.~\eqref{eq:interaction-speed}.

\illustration Let $(T_{00},T_{10},T_{01},T_{11})=(100,110,110,115)$ ms. The separate multiplicative prediction is $110\cdot110/100=121$ ms, so 115 ms is better than that prediction. Nevertheless $S_{11}=100/115=0.869565<1$: it is slower than baseline. The interaction $I=\log(11500/12100)\approx-0.050858$ is negative. This invented counterexample shows why ``favorable interaction'' is not synonymous with ``overall acceleration.''

\obs In the project primary cell, the aggregated ratios are $S_{10}=0.9925267335$, $S_{01}=0.9924877753$ and $I=-0.0093172254$. Substitution gives
\begin{equation}
0.9925267335\times0.9924877753\times e^{0.0093172254}
\approx0.9942916653<1.
\end{equation}
The inequality refers to the point estimate; the primary confidence interval still crosses one. LOSO retains the same article set, so it is a diagnostic for dependence on recorded sessions, not validation on an unseen machine or date.

\section{Numerical counterexamples and reference limits}\label{app:numerics}
\illustration For $z=(1,0.9)$ and $\widehat z=(1.1,1.0)$, the gap is $\Delta=0.1$ and maximum discrepancy $\epsilon=0.1$. The sufficient condition $0.1>0.2$ fails, yet both argmax indices are the first component. Failure of the bound is therefore inconclusive. At the boundary, $z=(1,0)$ and $\widehat z=(0.5,0.5)$ give $\Delta=1=2\epsilon$ and an actual tie, showing why the proof needs a strict inequality and a unique reference maximum.

Mixed absolute/relative elementwise tolerance and the uniform $\epsilon$ in Eq.~\eqref{eq:margin} serve different purposes. Passing a tolerance test does not imply top-1 stability if the reference gap is sufficiently small, while matching top-1 does not imply all logits meet tolerance. Development fixtures are fixed prefixes; the result does not guarantee stability for every free-running generation. FP64 linear arithmetic may reduce this implementation's discrepancies, but no global network error theorem or claim that every LLM needs FP64 follows.

\section{Evidence map, source scope and reproduction}
\small
\begin{longtable}{p{0.24\linewidth}p{0.65\linewidth}}
\toprule Claim or calculation & Relative path from repository root / scope\\\midrule\endhead
Formal main/E2 results & \texttt{results/derived/main-formal/report.json} and \texttt{results/derived/mechanism-formal/report.json}; unchanged estimates and intervals.\\
Accepted rows & The two \texttt{accepted\_sessions.json} maps in \texttt{results/*-formal-v1/}; whole invalidated attempt excluded.\\
Independent statistics & \texttt{evidence/verification/formal-analysis-recompute/comparison.json}; original seed and separately labelled sensitivity retained.\\
Post-hoc examples & \texttt{tools/report-v2/compute\_examples.py} and \texttt{evidence/report-v2/examples.json}; raw hashes, first-article pairs, phase ratios and arithmetic. No new CI/inference.\\
Memory & \texttt{results/mechanism-memory-v1/raw.jsonl}; four fresh-process descriptive records.\\
Numerical margins & \texttt{evidence/numerical-margin-kernel-v2/report.json}; existing per-position bounds and token indices.\\
Historical lineage & \texttt{evidence/verification/e3-margin-summary/report.json}; reconstructed historical manifest, compiled-source/binary matches and differing harness metadata.\\
Original acceptance & \texttt{evidence/final/manifest.json} and \texttt{docs/reviews/2026-12-06/final-delivery-acceptance.json}; old 100 files preserved, not re-signed under changed content.\\
New document acceptance & \texttt{evidence/report-v2/manifest.json} and \texttt{evidence/report-v2/review/}; separate mathematical/content/layout review.\\
Reproduction & \texttt{docs/report-v2/README.md}; LaTeX source plus build/check commands. Old engine reproduction guide remains unchanged.\\
\bottomrule\end{longtable}
\normalsize
Sources below establish background principles, not this project's measured benefits. Amdahl supports limited-benefit reasoning; Goto and van de Geijn motivate memory-aware matrix organization; Efron supplies general empirical resampling; Fleming and Wallace address normalized ratios; Kalibera and Jones motivate uncertainty/repetition levels. The HF documentation explains cache reuse, PyTorch numerical notes explain finite-precision caveats, and PagedAttention is contextual related work with a different serving target. The source-verification register records consulted URLs and support boundaries, including dynamic documentation access date 6 December 2026. Formula proofs and the KV byte arithmetic in this report are explicit derivations from stated assumptions and local dimensions, not claims copied from a paper.

\begin{thebibliography}{99}\small
\bibitem{amdahl} G. M. Amdahl. Validity of the single processor approach to achieving large scale computing capabilities. AFIPS Spring Joint Computer Conference, 1967, pp.483--485. \href{https://doi.org/10.1145/1465482.1465560}{doi:10.1145/1465482.1465560}.
\bibitem{goto} K. Goto and R. A. van de Geijn. Anatomy of high-performance matrix multiplication. ACM TOMS 34(3), Article12, 2008. \href{https://www.cs.utexas.edu/~pingali/CSE392/2011sp/lectures/a12-goto.pdf}{Author paper copy}.
\bibitem{kalibera} T. Kalibera and R. Jones. Rigorous Benchmarking in Reasonable Time. ISMM 2013. \href{https://kar.kent.ac.uk/33611/}{Kent repository record, noting corrected version}; \href{https://doi.org/10.1145/2464157.2464160}{doi:10.1145/2464157.2464160}.
\bibitem{efron} B. Efron. Bootstrap Methods: Another Look at the Jackknife. Annals of Statistics 7(1), 1--26, 1979. \href{https://doi.org/10.1214/aos/1176344552}{doi:10.1214/aos/1176344552}.
\bibitem{fleming} P. J. Fleming and J. J. Wallace. How Not To Lie With Statistics: The Correct Way To Summarize Benchmark Results. CACM 29(3), 218--221, 1986. \href{https://doi.org/10.1145/5666.5673}{doi:10.1145/5666.5673}.
\bibitem{hf} Hugging Face Transformers. How caching works. \url{https://huggingface.co/docs/transformers/main/cache_explanation}. Dynamic main-version documentation, consulted 6 December 2026; not the local reference-library version.
\bibitem{pytorch} PyTorch 2.8 documentation. Numerical accuracy. \url{https://docs.pytorch.org/docs/2.8/notes/numerical_accuracy.html}.
\bibitem{paged} W. Kwon et al. Efficient Memory Management for Large Language Model Serving with PagedAttention. SOSP 2023. \href{https://arxiv.org/abs/2309.06180}{arXiv:2309.06180}.
\bibitem{gqa} J. Ainslie et al. GQA: Training Generalized Multi-Query Transformer Models from Multi-Head Checkpoints. EMNLP 2023, 4895--4901. \url{https://aclanthology.org/2023.emnlp-main.298/}.
\bibitem{rope} J. Su et al. RoFormer: Enhanced Transformer with Rotary Position Embedding. \href{https://arxiv.org/abs/2104.09864}{arXiv:2104.09864}.
\bibitem{rms} B. Zhang and R. Sennrich. Root Mean Square Layer Normalization. NeurIPS 2019. \href{https://arxiv.org/abs/1910.07467}{arXiv:1910.07467}.
\bibitem{model} HuggingFaceTB. SmolLM2-135M-Instruct model card (Apache-2.0). \url{https://huggingface.co/HuggingFaceTB/SmolLM2-135M-Instruct}. Exact model revision: \texttt{5a33ba103645800d7b3790c4448546c1b73efc71}.
\end{thebibliography}
\end{document}
'''
for k,v in tables.items():text=text.replace('@@'+k+'@@',v)
text=text.replace('@@ARTICLELOG@@',f"${ex['first_article_mean_log']:.9f}$").replace('@@ARTICLEGEO@@',f"${ex['first_article_geometric_ratio']:.9f}$").replace('@@BOOTFIRST@@',f"${ex['first_bootstrap_draw_ratio']:.9f}$")
text=re.sub(r'\\texttt\{([^{}]*?/[^{}]*?)\}', lambda m: r'\path{'+m[1].replace(r'\_', '_')+'}', text)
assert '@@' not in text
(D/'report.tex').write_text(text,encoding='utf8')
print('WROTE versioned report.tex, original artifacts unchanged')
