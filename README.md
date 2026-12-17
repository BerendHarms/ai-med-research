# Do "business reasons" hide drugs that worked?

When a company stops a clinical trial "for business reasons", did the drug work? This project reads the posted results of 1,714 terminated trials to find out. Language models make the reading judgments, scripts do all the statistics, and the rules were fixed before the results were read.

## Answer

**On average, there is no clear sign of it.** Business-stopped trials do show a positive result twice as often as trials that stopped for slow enrollment. But they are also larger, and trial size explains most of the gap.

| | Stopped for business or funding | Stopped for slow enrollment |
|---|---|---|
| Trials | 857 | 857 |
| With a testable primary result | 475 | 362 |
| Positive | 76 (**16.0%**) | 29 (**8.0%**) |
| Median enrollment (testable trials) | 74 | 27 |

- **Main test:** +8.0 percentage points (95% CI +3.5 to +12.3), Fisher p = 0.0005. By the pre-registered wording, this alone counts as support for "hidden cures".
- **Pre-registered adjusted model** (phase, sponsor type and enrollment): odds ratio **1.29 (95% CI 0.77 to 2.17), p = 0.34**. The difference is no longer significant. A modest effect is still possible.

The study assumed that both groups lose statistical power in a similar way. They do not. That is a warning for anyone who compares trials by their stop reason.

Full report: [main/REPORT.md](main/REPORT.md). Rules and every change to them: [PREREGISTRATION.md](PREREGISTRATION.md).

## How it works

```
ClinicalTrials.gov ─► snapshot ─► masked extract ─► agent A (Sonnet) ─┐
  7,109 terminated     (frozen,     (drug names and   agent B (Opus) ──┼─► verifier ─► adjudicator ─► rule.py ─► analysis.py
  phase 2/3 trials      hashed)      results hidden)                   ┘   (quotes      (Opus, on      (tests)     (statistics)
                                                                            checked)     disagreement)
```

The design keeps the models away from anything they could bias:

- **Models judge, scripts calculate.** The agents decide questions such as "which group is the control?" and "is a higher value better?". They never calculate or see a result value.
- **Masked input.** The extract hides result values and replaces registered drug names, so a model cannot easily use what it knows about a drug.
- **Two independent models.** A third pass settles disagreements. Agreement between A and B was κ 0.88 to 0.99 on every judgment in the main run.
- **Checked quotes.** Each judgment cites a field and a quote. A script confirms that the quote exists. All 1,021 final judgments pass.
- **Rules first.** The rules were committed before the results were read, and each later change is dated, with its reason.

## Reproduce it

Python 3, standard library only. The judgments and per-trial results are in the repository, so this needs no API key:

```bash
python3 -m unittest discover -s tests
python3 scripts/analysis.py main/sample_full.csv main/results /tmp/analysis.json
```

The output matches [main/analysis.json](main/analysis.json), apart from rounding in the last decimals.

## What to be careful with

- **The human check is still open.** The plan includes 10 trials that a person reads by hand and compares with the pipeline. Nobody has done this yet.
- **The pilot missed two of its own criteria:** the share of testable trials (27%, limit 30%) and the projected cost. The main run went ahead with randomized trials only, and the pre-registration records that decision.
- **The freeze record is the git history,** not a public registry such as OSF. The repository was private during the study.
- **The adjudicator uses the same model as agent B.** It sided with B on 81% of the disagreements.
- **Some names leaked** through the mask, mostly code names and synonyms.
- **The list of 26 leads is a script screen,** not a finding. Nobody has checked the drugs one by one.

**This is not medical advice.** A lead is one significant result from one trial that stopped early. Some of these results are chance.

## Where things are

| Path | What |
|---|---|
| `PREREGISTRATION.md` | Question, rules, statistics and dated amendments |
| `main/` | Main run: report, judgments, results and [leads](main/shortlist/SHORTLIST.md) |
| `pilot/`, `dryrun/` | Pilot (30 trials) and dry run (40 completed trials outside the study) |
| `scripts/`, `tests/` | Pipeline, statistics and tests |
| `prompts/` | The exact prompts for the agents |
| `data/snapshot/` | The frozen list of trials, with its SHA-256 |
| `PLAN.md` | The original plan and the options that were rejected |

## Data and license

Trial data comes from [ClinicalTrials.gov](https://clinicaltrials.gov) (U.S. National Library of Medicine), snapshot of 17 October 2026. This project processed the data, and the library does not endorse it. The code has an [MIT license](LICENSE).

By Berend Harms, with Claude (Anthropic) as research assistant and as the judging models.
