## Results

Each configuration ran all 12 cases 3 times (36 runs) on the 11-file `sample_app`. Tokens, steps, and seconds are averages per run.

### Models and prompts (10-step budget)

| Model | Prompt | Correct | Avg steps | Input / output tokens | Avg seconds |
|---|---|---|---|---|---|
| Haiku | basic | 36/36 | 3.78 | 5,120 / 646 | 5.1 |
| Haiku | careful | 36/36 | 4.33 | 6,846 / 783 | 4.9 |
| Sonnet | basic | 36/36 | 3.44 | 4,224 / 449 | 5.8 |
| Sonnet | careful | 36/36 | 3.44 | 4,571 / 453 | 5.5 |

### Ablations (Haiku, basic prompt)

| Condition | Correct | Avg steps | Input / output tokens | Avg seconds |
|---|---|---|---|---|
| Baseline (all tools, 10 steps) | 36/36 (100%) | 3.78 | 5,120 / 646 | 5.1 |
| No `search_code` tool | 36/36 (100%) | 3.25 | 3,991 / 610 | 3.5 |
| 6-step limit | 35/36 (97%) | 3.60 | 4,762 / 621 | 3.9 |
| 5-step limit | 32/36 (89%) | 3.56 | 4,762 / 614 | 3.9 |
| 4-step limit | 30/36 (83%) | 3.33 | 4,321 / 591 | 3.8 |
| 3-step limit | 16/36 (44%) | 3.00 | 3,422 / 495 | 3.1 |

Averages for step-limited runs include only runs that submitted a diagnosis.

### What I found

- **Accuracy did not separate the configurations.** All four model and prompt combinations got every case right on every trial, so this benchmark is too easy to compare them on accuracy.
- **The step budget matters most.** Accuracy rose from 44% at 3 steps to 83% at 4, 89% at 5, 97% at 6, and 100% at 10, even though the unrestricted agent averages under 4 steps. Some cases need more steps than the average suggests.
- **Capped failures were budget exhaustion, not wrong answers.** At 3 steps, every failed run ended without submitting a diagnosis (no predicted file was recorded). I did not check the 4, 5, and 6 step runs this way.
- **Sonnet was more efficient than Haiku.** With the same prompt it used fewer steps and fewer tokens (for example, 4,224 vs 5,120 input tokens on the basic prompt). I compared tokens only, not dollar cost, because the models are priced differently.
- **The careful prompt cost more and did not help Haiku.** It added about 0.55 steps and about 34% more input tokens with no accuracy gain.
- **Removing `search_code` did not hurt here.** With only 11 files, listing and reading files was enough. This may not hold in a larger codebase, which I did not test.

## Limitations

- The benchmark is small: 12 seeded bugs in an 11-file codebase, 3 trials per case, one run per configuration. Differences are descriptive, not statistically tested.
- Scoring checks the file and function only, not whether the explanation or fix is correct.
- Latency differences under about a second are within run-to-run noise.
- The agent reads Python files only.