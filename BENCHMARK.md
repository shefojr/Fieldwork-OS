# Fieldwork OS | Live research benchmark

28 December 2026 · One run per question · 10 questions

All ten runs completed without a recorded exception. Median pipeline time was **37.85 seconds**. The pipeline collected 116 source entries and returned a verdict for each of 95 claims. The verifier marked 89 claims supported (93.68%), five partially supported and one unsupported. These labels describe model judgments against retrieved excerpts. Independent factual accuracy was not evaluated.

## Per-question results

The question order follows the bundled evaluation script. Counts of sources are summed per run and may include the same source across different questions.

| Case | Research question | Sources | Supported | Partial | Unsupported | Follow-up | Conflicts | Warnings | Seconds |
|---:|---|---:|---:|---:|---:|:---:|---:|---:|---:|
| 1 | How does AI affect employment, productivity, wages, job creation, and workforce skills across industries? | 12 | 8 | 1 | 0 | Yes | 0 | 6 | 37.53 |
| 2 | How do wind and solar compare in terms of cost, environmental impact, and reliability? | 12 | 11 | 0 | 0 | Yes | 1 | 4 | 41.61 |
| 3 | Compare local and cloud AI in terms of privacy, latency, and cost. | 12 | 6 | 1 | 1 | Yes | 0 | 6 | 33.82 |
| 4 | How does remote work affect productivity and employee retention? | 12 | 10 | 1 | 0 | Yes | 0 | 5 | 42.65 |
| 5 | Compare RAG and fine-tuning in terms of cost, accuracy, and latency. | 12 | 8 | 1 | 0 | Yes | 0 | 6 | 39.99 |
| 6 | Compare electric and gasoline vehicles in terms of lifetime costs and emissions. | 12 | 9 | 0 | 0 | Yes | 0 | 8 | 43.04 |
| 7 | How does irrigation affect crop yields and water consumption? | 11 | 8 | 1 | 0 | Yes | 0 | 7 | 34.30 |
| 8 | How does automation affect warehouse safety and productivity? | 12 | 11 | 0 | 0 | Yes | 0 | 6 | 36.18 |
| 9 | Compare online and classroom education in terms of engagement and completion rates. | 9 | 7 | 0 | 0 | No | 0 | 2 | 23.48 |
| 10 | How does battery storage affect grid reliability and energy costs? | 12 | 11 | 0 | 0 | Yes | 0 | 5 | 38.16 |

## Performance

The five measured stages took 370.75 seconds in total, including pipeline overhead. The mean was 37.07 seconds per question. Individual runs ranged from 23.48 to 43.04 seconds. Timing excludes the on-demand writer, PDF rendering and dashboard interactions.

| Stage | Mean seconds per question |
|---|---:|
| Planning | 3.24 |
| Web research | 7.85 |
| Analysis | 8.31 |
| Verification | 8.25 |
| Conflict detection | 9.35 |

## Interpretation

Nine runs triggered follow-up research. Only case 9 skipped it, so differences in runtime cannot isolate the cost of a retry. The log records 55 warnings without their descriptions. Case 2 flagged one conflict. Case 3 produced the only unsupported verdict. Review the underlying excerpts and warning text before adjusting thresholds.

For a follow-up evaluation, record supported claim counts and uncovered topics before and after each retry. Track search requests and elapsed time alongside the change in coverage. Use fixed excerpts and independent human labels for a separate verification accuracy test.

## Reproduce the run

From the project root on Windows, with Ollama running and Tavily configured, run the following command. Live searches consume credits and results can change over time.

```powershell
.\.venv\Scripts\python.exe -m evaluations.fieldwork_benchmark --live --count 10
```

Input log for this summary was `evaluation-20261228-180851-128007.jsonl`. Each case number occurred once and each verdict breakdown matched its recorded claim count.
