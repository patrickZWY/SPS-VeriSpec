# When should search reopen?

**One challenge chosen to expose disagreement recovered 165 of 180 runs,
compared with 140 for a challenge chosen for input novelty.** All of the
gain came from tag serialization. Repeated challenges reached 178 recoveries
with either strategy when the repair library contained the correct rule.

**Reopening can reproduce the original failure.** With an inadequate repair
library, repeated challenges to the local rule still left 58 wrong agreements
after expansion. In an exploratory follow-up, spending the remaining budget
to test the proposed repair reduced that count to 9 by abstaining more often.
No strategy recovered the missing rule in that control.

The [rule revision follow-up](REVISION.md) tests whether synthesizing a new
operation and rechecking inherited assumptions can recover a changed format.

## Results

### The local language lacks a necessary operation

Each row covers the same 180 pools. Clean, wrong and split refer to independent
evaluation after the search made a decision. Split means implementations that
agreed on the 48 selectable inputs disagreed on held-out inputs. This is an
offline warning. The selector cannot detect these splits from the sampled pool.

| Policy | Local gaps found | Clean | Wrong | Split | Trusted answers | Pools consulting expansion | Pool predictions |
| --- | ---: | ---: | ---: | ---: | ---: | ---: | ---: |
| Novelty once | 142 | 140 | 38 | 2 | 380 | 142 | 570,912 |
| Rival once | 167 | 165 | 13 | 2 | 363 | 180 | 601,920 |
| Novelty repeated | 180 | 178 | 0 | 2 | 438 | 180 | 601,920 |
| Rival repeated | 180 | 178 | 0 | 2 | 376 | 180 | 601,920 |
| Wide from the start | 180 | 178 | 0 | 2 | 424 | 180 | 601,920 |

In the paired single-challenge comparison, 136 pools passed both ways, 29
only with rival selection and 4 only with novelty. Nine failed both ways and
two split both ways. The tasks explain why the aggregate gain is narrow.

- **Truncation.** All 60 gaps were visible before any question. The fixed
  long-suffix relation already rejected every local shortening operation.
  All arms recovered these runs without a local challenge.
- **Registration.** Both single-challenge policies found all 60 gaps.
  Fifty-eight repairs passed. On seeds 8 and 17, the 48 inputs could not
  distinguish full keys from suffix keys. Some surviving implementations
  behaved differently on unseen inputs.
- **Tag serialization.** The local rule escaped commas but left percent signs
  alone. A question without a percent sign can let this defect pass. Novelty
  exposed it 22 times and rival selection 47 times. A second rival challenge
  exposed all 13 remaining cases. This accounts for the 13 additional trusted
  answers between the first and repeated rival policies.

Total predicted outputs measure standalone work on sampled inputs, with
each consulted bank evaluated once per pool. They exclude initial screening
and offline evaluation. The runner shares cached predictions between arms.
The rival policies consult the wider library to select challenges even when
the local rule ultimately survives.

### Intact and inadequate libraries

With the original local language, **no policy declared a gap**. Every arm
passed 178 runs and split on the same two registration pools. The cost of
continued skepticism was visible here. Repeated rival challenges spent all
1,080 available answers. A single novelty challenge spent 478 without
consulting the extra library, and wide search used 424.

When the repair library also lacked a necessary operation, all policies
had zero clean recoveries. The following table separates wrong agreements
from empty candidate sets. An empty set stops the branch.

| Limited library | Wrong | Split | Empty | Trusted answers |
| --- | ---: | ---: | ---: | ---: |
| Novelty once | 96 | 2 | 82 | 283 |
| Rival once | 96 | 2 | 82 | 283 |
| Novelty repeated | 58 | 2 | 120 | 324 |
| Rival repeated | 58 | 2 | 120 | 324 |
| Wide from the start | 118 | 2 | 60 | 223 |
| Rival repeated plus repair checks (post hoc) | 9 | 0 | 171 | 452 |

### Post-hoc check of the repair itself

After inspecting the five original arms, we added `rival_recheck`. It follows
the repeated rival policy until the expanded candidates agree, then uses
remaining questions to cover new input features until the budget runs out
or the repair contradicts an answer. It never consults the held-out inputs.

All 58 wrong agreements under repeated rival selection in the limited
library were registration cases. The repair could strip whitespace and
uppercase a name but could not lowercase it. For example, uppercasing
merges `Straße` with `STRASSE`, while the intended lowercase rule keeps
them separate. Extra checks rejected 49 wrong agreements and both splits,
leaving 9 wrong decisions. With an adequate repair library these checks used
1,080 answers instead of 376 and left the same 178 clean and two split
outcomes. This trade-off needs testing on fresh tasks before choosing a
default policy.

## Protocol

The [previous control](PARTIAL_ORACLE.md) made the correct plan ineligible.
Here we remove operations from the language itself. We froze the following
protocol in commit `9aecf01` before comparing the five original policies. The tasks and earlier results are known,
so this is an exploratory experiment.

- **Missing operation.** Use the [transfer vocabulary](discovery.py) for the
  designated stage and the original choices for the other two. Start with
  27 plans. Reopening adds all ordered pairs from the shared 12-operation
  library at that stage, each with nine configurations of the other stages.
- **Intact control.** Start with all 27 original plans and the same expansion.
  Check for spurious declarations of a gap.
- **Limited repair control.** Start with the transfer vocabulary but expand
  only to ordered pairs of the three local primitives. The correct behavior
  is unavailable even after reopening. Measure incorrect decisions as well
  as abstentions.

Keep the [three fixed probes](relations.py) and common free example per task.
Pair the policies on 60 seeded samples of 48 inputs per task. Charge at most
six trusted answers in total, including challenges and repair. Preserve every
answer when reopening. Treat an empty local set after the initial screen as a
zero-query gap and report it separately. The truncation probes already reject
all three local transfer operations.

### Policies and measurements

A plan is a candidate implementation. A behavior is its output vector on
the sampled 48 inputs. Count each behavior once when scoring questions, but
retain every implementation for independent evaluation. When multiple local
behaviors remain, maximize pairwise disagreement. At local consensus compare
two ways to choose a challenge.

- **Novelty** maximizes coverage of previously unseen input features.
- **Rival** maximizes the number of distinct surviving expanded behaviors
  disagreeing with the local prediction on that input.

Use feature novelty and then seeded input order to break ties. Compare one
challenge each (primary comparison) and repeated challenges up to the cap.
A contradictory answer eliminates the local set and opens the expanded
search. Select by disagreement until consensus or exhaustion. A fifth arm
uses the union of both banks from the start. Report how often each arm
consults the expansion as well as its label cost. The designated stage is
given, and wider search consumes more candidate executions.

A local consensus without budget for a challenge stays unconfirmed. Empty
sets, unresolved disagreements and unconfirmed decisions are abstentions.
Score only after each trace is frozen. A recovery requires all surviving
implementations to pass every input outside the 48-input sample in the
original task pool plus the 12 fixed audit inputs. Record disagreement on
these unseen inputs separately. Never use those outputs to select a winner.

## Reproduce offline

From the repository root with Python 3.12, run the following commands.

```bash
out=$(mktemp -d)
python3 -m projects.concepts.reopening_eval --output "$out/reopening.csv"
diff -u projects/concepts/results/reopening.csv "$out/reopening.csv"
python3 -m unittest projects.concepts.tests.test_reopening projects.concepts.tests.test_reopening_models projects.concepts.tests.test_reopening_eval
```

The [CSV](results/reopening.csv) records six arms on three scenarios, three
tasks and 60 seeds, for 3,240 traces. Query indices are zero-based in the
seeded sample. The roles show what each paid answer was used for. The
`gap` column records the first phase that eliminated all local plans, even
in the wide arm. A blank means that at least one local plan survived.
`status` is visible during search. Only `outcome` uses held-out answers.

The [model builder](reopening_models.py) replaces the designated operation
before computing local predictions. The [selector](reopening.py) sees
candidate executions, features and a budgeted answer callback. The
[evaluator](reopening_eval.py) scores the frozen traces. The same three
synthetic tasks recur across seeds, so the counts measure sensitivity to
input sampling. They cannot estimate real-world error rates.
