# Can bootstrapping from a faulty program amplify errors?

**Yes.** Of 1,800 runs, 769 produced exactly one first-generation rule. In 107
of those runs (13.9%), the rule made more errors than its teacher on a fixed
audit set. Later generations reproduced the same rule whenever they reached a
unique solution. We saw errors persist, with no further increase across generations.

**The choice of questions mattered during recovery.** After discarding the
teacher's labels, we allowed up to six trusted answers per run. Asking the
original questions again fixed 75 of the 107 regressions. Choosing questions
adaptively using trusted answers fixed 106. Both strategies used the same pool
of 48 inputs.

This experiment tests a possible failure mode of the proposed
[feedback loop](bidirectional-mutation-plan.md). The [original benchmark](run.py)
uses correct labels during selection and independently checks the recorded
answers during scoring. Here a faulty program supplies the labels. If exactly
one candidate survives, it teaches the next generation. We freeze the entire
chain before running the audit, independent replay or recovery experiments.

The [limited-oracle follow-up](PARTIAL_ORACLE.md) tests how much these
recoveries depend on trusted answers and on the correct rule being available.

## How a local bug became a general rule

In the [registration run with seed 2 and fault `ascii`](results/bootstrap.csv),
the initial program lowercased only ASCII letters. The first query after the
shared example was `("résumé", "bob", "RÉSUMÉ")`. The correct result was
`("RÉSUMÉ", "bob")`, but the faulty program kept all three entries.

That was the only incorrect answer among seven labels. The [selector](strategies.py)
kept only plans consistent with every label. The number of survivors fell from
27 to 6, 3, 2, 1, 1 and 1. The first query eliminated the correct plan.
The sole survivor, `000`, stripped surrounding whitespace and skipped all
lowercasing. Even `"Jim"` and `"jim"` became distinct users.

| Fixed audit set | Initial program (G0) | G1 | G2 | G3 |
| --- | ---: | ---: | ---: | ---: |
| Errors out of 12 | 1 | 7 | 7 | 7 |

## Three generations of feedback

The [experiment](bootstrap.py) covers three tasks, ten [seeded faults](evaluation.py)
per task and 60 random seeds. Each generation starts with all 27 plans and
one shared example. The `flat_hybrid` selector asks up to six questions from a
pool of 48 inputs. A run stops as soon as no plan survives or if several plans
remain at the end of a generation. For a starting seed `s`, the three generations
use `s`, `s + N` and `s + 2N`, where `N` is the value of `--seeds` (default 60).
Input samples can overlap across generations.

Each task has [12 fixed audit inputs](open_world.py) outside the query pool.
We compare G1 and G0 by counting disagreements with the reference answers.
Ties can hide differences in which inputs failed. Runs without a unique plan
have no error comparison.

| Task | No plan | Multiple plans | Improved | Tied | Regressed |
| --- | ---: | ---: | ---: | ---: | ---: |
| Registration | 218 | 9 | 138 | 153 | 82 |
| Truncation | 365 | 0 | 65 | 145 | 25 |
| Tag serialization | 439 | 0 | 126 | 35 | 0 |
| Total | 1,022 | 9 | 329 | 333 | 107 |

Eight distinct faults accounted for the 107 regressions. Repeated sampling
measures sensitivity to query selection for these faults. It cannot establish
a regression rate for real projects. The small audit set can also miss known bugs.

G2 produced 754 unique and 15 ambiguous results. G3 produced 745 unique and
9 ambiguous results, with 15 runs already stopped. Every unique result matched
G1. This follows from the fixed hypothesis space. No plan matches G0 on the
entire pool, but G1 belongs to the set of 27 plans. A deterministic plan always
survives its own labels, so any unique successor must be that same plan.
Whether errors accumulate when the space expands, programs mutate or labels
become noisy remains an open question.

## Detecting a regression and recovering from it

For the 769 unique G1 proposals, the existing `assess()` check replayed the
queried labels against an independently implemented correct plan. It blocked
307 runs, including all 107 regressions, 136 ties and 64 improvements.
An improvement can still contain incorrect labels. Applying this check to a
real project requires independent evidence about the expected behavior.

We compared five policies on the same 769 proposals. A accepts every unique
proposal. B records observations and abstains without trusted evidence.
C, D and adaptive reselection discard the original labels, start with all
plans and request up to six additional reference answers. They stop at a
unique plan. All plans agree on the shared example, which costs no queries.

- **C. Confirm the proposal.** Repeat the G1 questions in order. Accept the
  original plan only if the reference answers alone uniquely identify it.
- **D. Recompute.** Use the same evidence as C and allow a different unique
  plan to replace the original. This policy retracts all labels and starts
  over. It does not implement full ATMS dependency tracking.
- **Adaptive reselection.** Rerun `flat_hybrid` on the same input pool using
  reference answers. Only the choice of the next question differs from D.

| Policy | Accepted | Unresolved | Accepted with errors | Recovered out of 307 | Regressions fixed out of 107 |
| --- | ---: | ---: | ---: | ---: | ---: |
| A. Accept directly | 769 | 0 | 307 | 0 | 0 |
| B. Record observations only | 0 | 769 | 0 | 0 | 0 |
| C. Confirm the proposal | 462 | 307 | 0 | 0 | 0 |
| D. Recompute | 669 | 100 | 0 | 207 | 75 |
| Adaptive reselection | 767 | 2 | 0 | 305 | 106 |

Recovery requires replacing a plan that failed the audit with an accepted
plan that passes all 12 inputs. Abstentions do not count. We simulate trusted
answers with `ask()`, which uses the fault-free branch of the same target
function. The correct plan is available and survives all trusted answers by
construction. This comparison measures how many queries suffice to identify
it. It leaves open how to obtain trustworthy labels for an unknown program.

| Extra query budget | 0 | 1 | 2 | 3 | 4 | 5 | 6 |
| --- | ---: | ---: | ---: | ---: | ---: | ---: | ---: |
| Regressions fixed by D out of 107 | 0 | 0 | 9 | 24 | 24 | 63 | 75 |
| Regressions fixed by reselection out of 107 | 0 | 0 | 4 | 25 | 106 | 106 | 106 |

Repeating questions fixed more regressions at a budget of two. Reselection
reached its best result on this sample at four. With a cap of six, D used
2,787 reference answers in total and reselection used 2,487. These comparisons
exclude the 1,031 runs that stopped without a unique G1 plan.

## Can a single wrong label cause the same problem?

A [separate control](label_noise.py) changes the truncation condition from
`> 8` to `>= 8`, a bug the hypothesis space can represent. All three arms share
an input pool per seed and select queries independently. The single-error arm
deliberately injects a wrong answer at the first disagreement between the two
programs, then returns correct answers. This targeted intervention cannot
estimate the risk of a randomly placed labeling error.

| Label source | Unique correct plan | Unique wrong plan | No plan |
| --- | ---: | ---: | ---: |
| Always correct | 60 | 0 | 0 |
| Wrong only at the first disagreement | 0 | 54 | 6 |
| Always the faulty program | 0 | 60 | 0 |

Every unique wrong result was plan `110`, which failed 3 of 12 audit cases.
In six single-error runs, later correct answers eliminated all surviving plans.
Independent replay blocked every completed trace with an incorrect label.
Adding correct labels alone cannot restore an eliminated plan.

## Reproduce offline

Run from the repository root with Python 3.12. No network access, models,
Soufflé installation or external checkouts are required.

```bash
out=$(mktemp -d)
python3 -m projects.concepts.bootstrap_eval --seeds 60 --output-dir "$out"
diff -u projects/concepts/results/bootstrap.csv "$out/bootstrap.csv"
diff -u projects/concepts/results/label_noise.csv "$out/label_noise.csv"
python3 -m unittest projects.concepts.tests.test_bootstrap projects.concepts.tests.test_label_noise
```

The [three-generation CSV](results/bootstrap.csv) contains one row per task,
seed and fault. Plan IDs concatenate the [three stage choices](domains.py)
and retain leading zeros. `empty` means no plan survived, `ambiguous` means
multiple plans survived and `stopped` means the run ended earlier. Blank error
counts indicate that no plan was available to score. The `review_*` columns
cover repeated questions and `fresh_*` covers adaptive reselection. Each
`cost` records the actual reference queries used. After six inconclusive
answers the plan field stays blank. In the [single-error CSV](results/label_noise.csv),
`mistakes` includes the final label even if it eliminated every remaining plan.
