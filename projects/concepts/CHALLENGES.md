# Challenging a consensus when the rule language is incomplete

**Adding more inputs made counterexamples easier to find in principle and
harder to select in practice.** On the first eight conditional formats,
expansion raised the number of wrong agreements with an available
counterexample from 174 to 369 out of 429. With four trusted answers,
the branch-focused selector caught **75 instead of 100**. The same pattern
recurred on six new formats, where detections fell from 84 to 44 out of 300.

A follow-up tried mixing several edits in each test input. This caught
333 of the first 429 errors but just 19 of 300 on the second panel. A
passed challenge provides weak evidence when the generator cannot exercise
the missing condition.

## What the learner missed

All 14 new variants implement the same short-string behavior. For longer
strings, they keep three characters at each end and use `..` in the middle.
Each variant changes the marker to `!!` under one extra condition. No rule
in the learner's splice grammar can express such a conditional marker.

| Formats | Runs | Wrong agreements | Clean agreements | Stopped earlier | Initial labels |
| --- | ---: | ---: | ---: | ---: | ---: |
| [First eight](challenge_targets.py) | 480 | 429 | 0 | 51 | 2,711 |
| [Six validation formats](validation_targets.py) | 360 | 300 | 0 | 60 | 1,920 |
| [Nine earlier formats](revision_eval.py) | 540 | 51 | 360 | 129 | 2,988 |

Each format uses 60 seeds. Earlier stops include empty, blocked and ambiguous
candidate sets. All 51 errors in the earlier formats came from the tab case.
Every challenge policy retained all 360 clean agreements. This is a check
on the synthetic controls, not an estimate of false rejection in deployment.

## Selection with a fixed label budget

At most four new trusted answers are available **after** the initial six.
Each cell gives cumulative detections after one, two and four additional
answers. A detection rules out every surviving candidate. It does not
supply a replacement.

| Pool and policy | First panel / 429 | Validation / 300 | Known tab case / 51 |
| --- | ---: | ---: | ---: |
| Sample, random | 14 / 25 / 46 | 6 / 12 / 23 | 3 / 7 / 11 |
| Sample, novelty | 0 / 0 / 1 | 0 / 0 / 0 | 0 / 0 / 1 |
| Sample, branch | 13 / 45 / 100 | 51 / 66 / 84 | 0 / 12 / 43 |
| Expanded, random | 11 / 21 / 44 | 6 / 11 / 19 | 1 / 4 / 8 |
| Expanded, novelty | 0 / 0 / 3 | 0 / 0 / 0 | 0 / 0 / 1 |
| Expanded, branch | 9 / 31 / 75 | 26 / 35 / 44 | 0 / 5 / 21 |

Within the first panel, branch selection on the expanded pool gained 18
detections and lost 43 relative to the original pool. Both caught 57 and
both missed 311. Expansion increased the number of challenge answers used
from 1,586 to 1,619 because fewer runs stopped early. On the validation
panel expansion gained 6 and lost 46. Reachability rose from 101 to 180.

The original sample left 42 or 44 unpaid inputs. Expansion offered 109 to
112. It made slash and interior-digit exceptions reachable on all 60 seeds
each, yet branch selection caught neither. The [input features](strategies.py)
include selected punctuation but have no flags for slash or digits and
cap string length at ten. Additional inputs also compete for the same four
questions. These observations suggest a selection bottleneck. They do not
isolate the effect of any individual feature.

## Do several edits per question help?

| Method at four answers | First panel / 429 | Validation / 300 | Known tab / 51 |
| --- | ---: | ---: | ---: |
| Single insertion | 75 | 10 | 9 |
| Repeated character, matched length | 129 | 10 | 9 |
| Packed insertion | 333 | 19 | 51 |
| Two sample-branch and two packed (retrospective) | 250 | 69 | 35 |

The first panel motivated the packed policy. It gained 204 detections over
length-matched repetition there and 9 in validation, with no losses in
either comparison. It used 1,041 and 1,169 trusted answers on the two
panels respectively. Combining edits can expose conditions such as an
internal newline, but a middle insertion leaves the first and last
characters untouched. On the validation panel, packed inputs exposed 17
case transitions and two dotted mail domains. They missed every initial
digit, terminal exclamation mark, parenthesized string and matching-end
condition. The separately authored validation panel changes the types of
conditions as well as the examples.

The last row counts the union of detections in the first two queries of
two independently frozen traces. It is a post-hoc comparison and gives
neither policy the other policy's answers. The split budget did not beat
the stronger individual policy on either panel.

### Scope

These experiments exercise one clipping grammar on synthetic tasks with
trusted answers. The 60 seeds vary inputs and order, not the number of
independent specifications. The first policy comparison was fixed in
`a8d1536` before inspecting the eight conditions. Commit `d10bff4` fixed
the insertion methods before inspecting the six validation conditions.
The known tab case motivated the work and belongs to neither new panel.

## Protocol

The [revision experiment](REVISION.md) missed a conditional marker change in
51 of 60 tab-sensitive runs. Here the question is whether active challenges
can expose a missing condition after all surviving rules agree. Detection
requires a paid counterexample that eliminates the last surviving candidate.
The experiment makes no attempt to repair the conditional rule.

Freeze the following policies before inspecting the eight new conditional
formats. A separate fixture author designs those formats and their witnesses
without running the selector. Treat the previous tab-sensitive format as a
known case and report it separately. Reuse all previous controls.

- Run the original `review` policy with cap six on the same 60 seeded draws
  of 48 inputs. Freeze each trace. Only a nonempty set of rules agreeing on
  all 48 inputs proceeds to the challenge. Earlier abstentions receive no
  detection credit.
- **Sample** uses the remaining unpaid inputs. **Expanded** adds a fixed
  family of insertions and transformations of the first purchased long
  string. Deduplicate, remove paid inputs and shuffle by seed. Record input
  counts separately from trusted-answer costs.
- Compare uniform random order, greedy coverage of new input features and
  coverage focused on the long branch. The latter prioritizes inputs all
  survivors send to that branch, and measures novelty against previous
  examples on that branch. Break ties by the same shuffled order.
- Give every policy up to four new answers. Stop on contradiction. Compare
  detection after one, two and four answers. The primary comparison is
  branch-focused selection with and without expansion at four answers on
  the new cases. Also report paired wins and losses, reachable failures,
  per-format results and erroneous rejection on supported formats.
- Keep target IDs and witness inputs outside the selector. Score the initial
  consensus offline on the original task pool, fixed audit and independent
  witnesses. Separate sound, wrong and mixed sets. A wrong set has no member
  matching all evaluation inputs. Report challenge outcomes separately from
  the cost of finding the initial agreement.

## Follow-up protocol

After observing the first eight formats, we added three ways to concentrate
mutations in four inputs. Shuffle the same 21 insertion tokens by seed and
partition them round-robin into four groups. Insert one group at the middle
of the first long example. Compare the following inputs in the same order.

- **Single** uses only each group's first token.
- **Repeated** repeats its first character to match the group's full length.
- **Packed** inserts the whole group.

The space and double-space tokens can produce identical repeated inputs.
If that happens, move the later group's first token to its end in all
three arms. This preserves group membership and insertion lengths for
the packed and repeated arms. The first collision occurs at seed 93,
outside the reported seeds 0–59.

Stop on the first contradiction that eliminates every survivor. The primary
follow-up compares packed and repeated at four answers. We evaluate these
policies on the known tasks and a second, separately authored panel of six
conditional formats. We fixed the edit policies before inspecting the second
panel. Report those results separately. Answer counts measure calls only.
A packed question may be harder for a human to answer.

## Reproduce offline

Run from the repository root with Python 3.12.

```bash
out=$(mktemp -d)
python3 -m projects.concepts.challenge_eval --output-dir "$out"
diff -u projects/concepts/results/consensus.csv "$out/consensus.csv"
diff -u projects/concepts/results/challenges.csv "$out/challenges.csv"
python3 -m unittest projects.concepts.tests.test_challenges projects.concepts.tests.test_challenge_eval projects.concepts.tests.test_challenge_targets projects.concepts.tests.test_validation_targets
```

The [evaluator](challenge_eval.py) checks the ordered queries, outcomes and
costs of all 540 earlier runs against the committed revision results.
[Initial states](results/consensus.csv)
cover 1,380 runs. [Challenge traces](results/challenges.csv) cover 1,140
eligible agreements under nine strategies. Query indices refer to the
zero-based list for that pool, as built by [the selector](challenges.py).
For the insertion arms the list is already in query order.

`reachable` records whether exhaustively checking the available inputs
would eliminate all survivors. It is computed offline, after selection.
`cost` counts paid challenge queries only. `survivors` is the number of
rules left at the end of the trace. A zero means a contradiction. Scoring
shorter budgets uses only the prefix within the cap. Neither audit inputs
nor held-out witnesses enter the challenge pools.
