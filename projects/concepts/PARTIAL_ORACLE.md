# How much can we recover with a limited oracle?

**With the correct rule available, two trusted answers identified a plan
that passed the audit in 178 of 180 pools after relational filtering, up
from 64 without it.** With the correct rule ineligible, the same filter
produced a wrong unique plan in every pool. One extra trusted check still
let 131 of those 180 decisions through.

A metamorphic relation checks how two outputs should relate when an input
changes. It can rule out a candidate without knowing the correct value of
either output. These checks use hand-written knowledge of the task.

The [search reopening experiment](REOPENING.md) removes a required operation
and tests how to challenge an apparent consensus before and after repair.

## What can we detect without labels?

| Task | Initial faults flagged / 10 | Plans surviving / 27 | Prior regressions flagged |
| --- | ---: | ---: | ---: |
| Registration | 4 | 4 | 82 / 82 |
| Truncation | 2 | 3 | 19 / 25 |
| Tag serialization | 4 | 2 | No regressions |
| Total | 10 / 30 | 9 / 81 | 101 / 107 |

The probes flagged **172 of 307** prior proposals with audit errors and
**0 of 462** with zero audit errors. The 101 flagged regressions represent
only five distinct bad plans out of six. All six missed runs learned the
same truncation rule, plan `110`, from the byte-counting fault. The checks
cover whitespace and changes to a long suffix. They leave the threshold
ambiguous. With zero reference answers, no task had a unique survivor in
the full candidate space.

The [probe results](results/relation_checks.csv) record the violating
relations for each initial fault and plan. Screening all 81 plans costs
486 program executions, plus 180 executions to check the 30 initial faults.
The results are shared across seeds. The reference budgets below exclude
these executions and the cost of authoring the relations.

## Do relations reduce the need for trusted answers?

Each pair uses the same 48 inputs. Both arms select the next question with
`flat_hybrid`. The relations arm first removes plans that fail a probe.
A success requires a unique decision and zero audit errors. Each row uses
the first decision within the budget, before any extra check.

| Label cap | Both succeed | Only labels arm succeeds | Only relations arm succeeds | Neither | Previous regressions fixed, labels alone / with relations |
| ---: | ---: | ---: | ---: | ---: | ---: |
| 0 | 0 | 0 | 0 | 180 | 0 / 0 |
| 1 | 12 | 0 | 48 | 120 | 0 / 0 |
| 2 | 64 | 0 | 114 | 2 | 4 / 106 |
| 3 | 120 | 0 | 58 | 2 | 25 / 106 |
| 4–6 | 178 | 0 | 0 | 2 | 106 / 106 |

At two answers, **114 pools gained a decision and none lost one**. Of
the 307 previous proposals with audit errors, 30 recovered with labels alone
and 305 with relations. These conditional counts reuse the same decisions
across faults. They are separate from the 180 equally weighted pools. The
one-answer wins all came from serialization, which had no prior regressions.

At the six-answer cap, the two arms reached the same 178 decisions. The
remaining registration pools (seeds 8 and 17) each retained two plans.
Neither arm made a wrong decision or exhausted its candidates in the full
space. Total trusted answers before challenges fell from 528 to 308.
The correct plan satisfies every probe and all trusted answers by construction,
so this comparison measures the cost of identifying it.

## What if the correct rule cannot win?

The negative control vetoes the correct plan before selection. Predictions
and feature tables for all 27 plans remain fixed, including the vetoed plan's
contribution to public input features. Only eligible plans can survive or vote
on query disagreement. This isolates eligibility and does not model every way
a programming language could lack the right rule.

| Six-answer cap | Wrong unique | Empty | Ambiguous | Rejected by extra check | Wrong after check |
| --- | ---: | ---: | ---: | ---: | ---: |
| Labels alone | 146 | 34 | 0 | 28 | 118 |
| With relations | 180 | 0 | 0 | 49 | 131 |

The extra check buys one more answer on a previously unqueried input.
With a single survivor, disagreement scores tie, so the selector prioritizes
unseen attributes. The check can reject a proposal but cannot replace it.
The labels-only arm spent 409 answers on selection and 146 on checks. The
relations arm spent 120 and 180 respectively. All unique decisions here
had room for the check. For lower caps, a decision without room for a
required check stays unconfirmed.

**Example.** The serialization probes leave `000` and `010`. Vetoing `000`
leaves `010` before any label is purchased, the same wrong decision across
60 seeds. It escapes commas but leaves percent signs untouched. At seed 0,
the extra check asks about `("", "b,", "")`. Both plans return `b%2C`.
The wrong plan passes that check and fails 6 of 12 audit inputs. Across
serialization pools, the extra check rejected this plan 36 times and missed
it 24 times.

Use these probes to flag contradictions and help choose questions. When
the candidate space may be incomplete, keep a unique survivor provisional.
A check on an unrelated input can miss exactly the behavior that needs review.

## Experiment protocol

The [bootstrap experiment](BOOTSTRAP.md) found 107 regressions among 769 unique
first-generation proposals. It used up to six trusted answers per recovery.
This follow-up asks whether hand-written metamorphic relations can detect bad
proposals without reference answers and reduce the number of answers needed to
recover. We use the same synthetic tasks and faults, so the comparison is
exploratory. We froze the protocol and probes in commit `0b00f9c` before scoring the faults.

1. **Detection without reference answers.** Use the three [fixed input pairs](relations.py)
   for each task. Each probe compares two executions of the same program.
   Count any violation as a flag. Score the 30 initial faulty programs and the
   769 unique proposals separately. Report flags for the 307 proposals that
   failed at least one audit input, the 107 regressions and the proposals with
   zero audit errors. A pass supplies no proof of correctness.
2. **Limited reference answers.** Discard all teacher labels. Compare adaptive
   reselection from [PR #1](https://github.com/patrickZWY/SPS-VeriSpec/pull/1)
   with the same selector after removing plans that violate a probe. Use
   budgets 0 through 6, and report the paired outcome at two answers as the
   primary low-budget comparison. A successful decision requires a unique plan
   with zero errors on the same 12 held-out inputs. Report wrong decisions,
   ambiguous sets and exhausted sets separately. No plan gets credit for
   abstention. Charge each additional trusted answer, including a contradiction.
3. **Missing correct plan.** Repeat both arms with the known correct plan
   ineligible from the start. Hold the public feature table fixed across arms.
   Count wrong singleton decisions and test whether one more trusted answer
   rejects them. The extra query uses the same selector and counts against
   the same cap. Report how many wrong decisions would still pass the check.

Each task has 60 seeded draws of 48 inputs from its pool. After
retraction, faults sharing a task and seed have identical evidence. Run each
arm once per pool, then join with the previous proposals for the conditional
analysis. All labels used to select inputs come from the budgeted callback.
Score frozen decisions offline. Probe inputs, query pools and audit sets are
pairwise disjoint within a task.

## Offline reproduction

From the repository root with Python 3.12, run the following commands.
The evaluator uses the [frozen bootstrap rows](results/bootstrap.csv) from
PR #1 and checks the original adaptive decisions and costs before reporting.

```bash
out=$(mktemp -d)
python3 -m projects.concepts.partial_eval --output-dir "$out"
diff -u projects/concepts/results/relation_checks.csv "$out/relation_checks.csv"
diff -u projects/concepts/results/partial_oracle.csv "$out/partial_oracle.csv"
python3 -m unittest projects.concepts.tests.test_relations projects.concepts.tests.test_partial_oracle projects.concepts.tests.test_partial_eval
```

The [decision CSV](results/partial_oracle.csv) has one row per task, seed,
eligibility condition and arm. `queries` lists indices into the seeded pool,
numbered 1 through 48. Index 0 is the common example on which all plans agree.
`remaining` includes the initial candidate count. `cost` counts queries up to
the first decision or stop. A nonempty `check_index` costs one additional
answer. An empty `errors` field means there was no plan to audit.

The runner records the six-answer traces and scores shorter budgets from
their prefixes. An answer obtained beyond a cap cannot change the decision
at that cap. Zero-label detection compares outputs without using the reference
function. Offline evaluation still uses reference answers to score outcomes.
The tests rerun every budget directly for seed 0 in each task and arm.
