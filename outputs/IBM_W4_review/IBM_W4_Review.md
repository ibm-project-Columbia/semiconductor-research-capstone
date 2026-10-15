# IBM W4 PPT review and slide-3 calculations

Reviewed 6 October 2026. Slide numbers below follow actual presentation playback order, not internal XML part filenames. Original deck remains a read-only source for this review.

## Main conclusions

- MU is in `revision_candidates_full.csv`: one InventoryNet context, fiscal end 2020-09-03, two values across five records. The underlying difference is a source-confirmed presentation reclassification, not a demonstrated accounting error correction.
- Slide 3's 25 plotted historical levels match the panel. Historical cross-company levels do not establish recent within-company deterioration.
- Slide 5's 147 -> 0 claim mixes metric sets. Four-field missingness is 62 -> 0; five-field missingness is 147 -> 78.
- Warn belongs to display slide 4. Its version rule must be tied to a fiscal period and an as_of date, and marked as a planned gate when describing product behavior.

## MU source confirmation

The 2020 10-K reports USD 5.607bn inventory at 2020-09-03. The 2021 Q2 10-Q presents USD 5.373bn for that same date and explicitly explains a USD 234m retrospective reclassification of equipment spare parts from inventory to other current assets. The amounts reconcile exactly. This is separate from the USD 133m FIFO costing change discussed in the same note. The new comparative value is not evidence that $234m of inventory disappeared in 2020.

Original source: [2020 10-K](https://www.sec.gov/Archives/edgar/data/723125/000072312520000082/mu-20200903.htm). Later source: [2021 Q2 10-Q, Inventories note](https://www.sec.gov/Archives/edgar/data/723125/000072312521000032/mu-20210304.htm).

The local records first show the new inventory value in a filing dated 1 April 2021. This is an observed SEC Company Facts filing date, not a certification of the earliest public disclosure. For an illustrative 15 January 2021 cutoff, the available filing version is USD 5.607bn. Do not apply this warning indiscriminately to every current MU question.

Suggested slide-4 Warn line:

> Timing: MU FY2020 inventory was later reclassified; cutoff-based version selection is planned.

Optional concrete example:

> As of 15 Jan 2021: FY2020 inventory $5.607bn. Later presentation: $5.373bn.

## Slide-3 supplement: historical level versus recent change

MU historical median intensity = 0.9751x across 26 fiscal periods (2020-02-27 to 2026-05-28). The comparison line = median of 25 company historical medians = 0.7197x. It is not the pooled median of all 650 observations.

| Metric | 29 May 2025 | 28 May 2026 | YoY change |
|---|---:|---:|---:|
| Inventory | USD 8.727bn | USD 8.567bn | -1.8% |
| Quarterly revenue | USD 9.301bn | USD 41.456bn | +345.7% |
| Inventory / quarterly revenue | 0.9383x | 0.2067x | -78.0% |

Both revenue figures are reported quarters (starts 2025-02-28 and 2026-02-27), not annual or nine-month cumulative revenue. Revenue source accessions: 0000723125-25-000021 and 0000723125-26-000015. The fiscal-end comparison spans 364 days. Use the approved 5 October 2026 snapshot rather than silently refreshing for this chart.

Formulas: intensity = inventory / quarterly revenue; YoY = latest / prior - 1. The intensity's absolute change is -0.7316x. Its -78.0% relative change is not -78.0 percentage points. Identity: (1 + inventory growth) / (1 + revenue growth) - 1 = intensity growth.

Suggested narration: "Micron's historical median intensity is high, but that does not mean it recently deteriorated. In the latest comparable fiscal quarter in our snapshot, inventory decreased slightly while revenue increased strongly, and intensity fell from 0.94x to 0.21x. We need to separate levels from changes and inspect the denominator." This descriptive result does not establish causality, efficient inventory management or future returns.

## Missingness correction

The earlier report's use of the term "core" for all 147 cells was imprecise. Old missing cells: revenue 6, inventory 5, operating income 32 and OCF 19 = 62, plus strict capex 85 = 147. Current: four-field gaps 0, strict capex gaps 78. Correct the slide and its speaker notes consistently.

## Detailed slide findings

### Slide 1: Source date (Clarify)

Existing: EDA report (6 Oct 2026)

Suggested: Workshop prepared 6 Oct 2026. EDA snapshot: 5 Oct 2026.

Reason: The approved EDA cutoff is 5 October; the 6 October monitor did not rebuild it.

### Slide 2: Counts and speaker notes (Required)

Existing: 99 values ... and 69 ... were later revised

Suggested: 99 broader contexts and 69 core-tag contexts contain differing reported values; they are review candidates.

Reason: Counts refer to grouped ticker/tag/start/end contexts, not 99 separate error corrections or proven restatements.

### Slide 2: Largest revision example (Clarify)

Existing: Worked example from the largest revision candidate

Suggested: A source-confirmed MU inventory reclassification example

Reason: MU is not established as the largest candidate. No need to rank candidates by unlike units or scopes.

### Slide 2: Narrative evidence (Clarify)

Existing: 189 failed filings demonstrate explanation has no support

Suggested: 189/692 downloads failed on one mirror route; source coverage remains partial.

Reason: A failed route does not prove the source does not exist or that an actual generated claim hallucinated.

### Slide 3: Chart numbers (Verified)

Existing: 25 historical company medians and dashed 0.72 benchmark

Suggested: Keep the existing numbers. Label the benchmark as the median of 25 company historical medians.

Reason: All 25 literal values match to 4-decimal rounding; benchmark 0.7197324880. It is not the median of all 650 rows.

### Slide 3: Level versus change (Required)

Existing: MU 0.98 ... did inventory get worse?

Suggested: MU historical median intensity is 0.98x. Current within-company change requires a separate comparison.

Reason: A cross-company historical level cannot establish recent deterioration, causal inventory quality or tested predictive relevance.

### Slide 3: Peer claim (Clarify)

Existing: Business model determines the answer

Suggested: Business model, fiscal alignment and metric scope are proposed comparison rules to test.

Reason: MU vs KLAC/AMAT level proximity does not establish a valid peer group or quantify the effect of peer selection.

### Slide 4: Warn row (Required)

Existing: Timing: revision candidate flagged; only the pre-cutoff value is used

Suggested: Timing: MU FY2020 inventory was later reclassified; cutoff-based version selection is planned.

Reason: MU has one InventoryNet candidate at 2020-09-03. The date and requested period must make that version difference relevant. The live gate is not implemented.

### Slide 4: Worked Warn example (Suggested)

Existing: Undated timing warning in an illustrative Micron brief

Suggested: As of 15 Jan 2021: FY2020 inventory $5.607bn. Later presentation: $5.373bn.

Reason: This is a source-backed historical illustration, not a live generated brief. The $234m change is a spare-parts reclassification, not a proven error correction.

### Slide 4: Refusal wording (Clarify)

Existing: LRCX has no strict capex data

Suggested: Our normalized panel has 0/26 LRCX strict PP&E capex values. The tool cannot substitute broader productive-asset spending.

Reason: Do not imply Lam reports no capital spending. The missing field is a narrowly defined concept in this panel.

### Slide 5: Missingness comparison (Required)

Existing: 147 -> 0 missing core cells

Suggested: 62 -> 0 missing cells across four core fields

Reason: The 147 old cells include 85 strict capex gaps and 62 four-field gaps. For all five fields the correct comparison is 147 -> 78.

### Slide 5: Prototype status (Clarify)

Existing: Research prototype: ready

Suggested: Data foundation supports a bounded prototype

Reason: The backend tools, dated brief and IBM integration are future stages; avoid implying a working prototype exists.

### Slide 5: Licensed data timing (Required)

Existing: Licensed data comes only after demand is shown

Suggested: SEC-only discovery can begin now. Confirm permissions before any pilot displays or exports third-party prices/documents.

Reason: A deferred purchase does not defer source-use obligations. Public reachability and mirror downloads do not establish commercial rights.

### Slide 6: Platform capabilities (Clarify)

Existing: Orchestrate routes only to approved tools; one audit record per answer

Suggested: We will configure approved tools and verify per-answer traces in the IBM tenant.

Reason: Tool approval, unified application audit records and hard gate enforcement are application configuration requirements, not automatic guarantees.

### Slide 6: Benchmark design (Clarify)

Existing: A: LLM alone, B: LLM + gates, C: agents + gates

Suggested: Give all arms comparable data/retrieval, model, task set and token budget; vary gates and routing explicitly.

Reason: Otherwise a C-over-B gain may arise from unequal data access, more tokens or retrieval, rather than multiple agents.

### Slide 7: Buyer classification (Required)

Existing: The buyer is the team that must approve AI output

Suggested: Hypothesis: a research/business owner funds the tool; compliance/model risk approve use.

Reason: An approver is not necessarily the budget owner or economic buyer. Validate each role in interviews.

### Slide 7: Competitor claim (Required)

Existing: Neither decides which evidence is allowed

Suggested: Differentiation to test: explicit fiscal-period, version and metric-scope controls for semiconductor research.

Reason: FactSet publicly discusses permissioned data, provenance and governed agent/tool access. The categorical claim about all vendors/search tools is unsupported.

### Slide 7: Demand claim in notes (Required)

Existing: Many firms ... compliance will not release their answers

Suggested: We hypothesize some teams need more defensible AI research output; interviews will test this.

Reason: No customer discovery evidence in the current project establishes that widespread buying trigger.

### Slide 8: Phase 1 completion (Clarify)

Existing: Phase 1 DONE: data EDA and validation

Suggested: Snapshot EDA completed; outstanding scope/version/source reviews remain tracked.

Reason: Completion of this work package is not completion of all commercial validation.

### Slide 8: Unfilled target fields (Required)

Existing: WEEKS [__-__], refusal >= [__]%, citation >= [__]%

Suggested: Confirm relative weeks and mark proposed targets: >=95% correct gap handling, >=95% supported material claims.

Reason: Suggested targets come from the operating plan; they are proposed acceptance criteria, not achieved results. Do not invent a committed deadline.

### Slide 8: Source permissions (Required)

Existing: Licensed market data only after demand

Suggested: Licensing decision follows scope. Restrict early discovery to sources and uses already permitted.

Reason: Same correction as slide 5.

### Slide 9: Deadline placeholder (Required)

Existing: Can we get access by [date]?

Suggested: Can we agree an access date and name the IBM contact today?

Reason: The team has not supplied a real committed date. This replacement asks for one without inventing it.

### Slide 10: Architecture status (Verified)

Existing: Proposed service boundaries, not deployed

Suggested: Keep proposed status and backend-owned gate boundaries.

Reason: The diagram clearly separates inference from numeric/evidence services. Do not call the backend an error-free truth oracle.

## Competitor evidence

The assertion that financial vendors and AI search tools do not govern permitted evidence is too broad. FactSet discusses entitlements, provenance and controlled agent/tool access in its own materials. Use a testable, narrower differentiation claim. [FactSet official article](https://insight.factset.com/convincing-is-not-the-same-as-accurate-what-financial-institutions-must-demand-from-ai).

## Files

`IBM_W4_Slide3_Level_vs_Change_Final.pptx` contains one editable supplementary slide with two native charts. It is not a replacement for the ten-slide source deck. Data: `slide3_MU_level_vs_change.csv`, `slide3_historical_levels_25_companies.csv`, `slide3_MU_fiscal_time_series.csv`; reproducible computation: `calculate_slide3.py`. Review findings: `PPT_review_findings.csv`; original-version proof: `MU_inventory_revision_source_versions.csv`; source-backed classification: `MU_inventory_review.json`. Full-resolution CSV values are preserved; editable chart literals are rounded to eight decimal places for workbook compatibility.
