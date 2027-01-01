# Revising a rule after the output format changes

**With six trusted answers, the fixed library recovered none of the six
changed formats expressible in the new grammar.** Inducing rules while keeping
all four old probes recovered 120 of 360 runs. Selective review recovered
300. Starting without the old probes recovered all 360 and made fewer errors
on a separate out-of-grammar control. These results favor a fresh start on
this small task when the old probes can safely be discarded.

The [consensus challenge experiment](CHALLENGES.md) tests whether extra
questions can expose a missing condition after the candidates agree.

## Results

Each cell below counts runs across 60 seeds. The original format accounts
for another 60 clean runs per policy at both caps. Both unsupported formats
are excluded from the recovery column and included in the wrong-decision
column. All wrong decisions came from the tab-dependent format.

| Policy | Changed formats recovered / 360 at 6 | At 10 | Wrong decisions / 120 at 6 | At 10 | Answers spent at 6 / 10 across all 540 runs |
| --- | ---: | ---: | ---: | ---: | ---: |
| Fixed library | 0 | 0 | 0 | 0 | 840 / 1,080 |
| Induce, keep old probes | 120 | 120 | 0 | 0 | 1,800 / 2,520 |
| Selectively review probes | 300 | 314 | 51 | 51 | 2,988 / 4,872 |
| Discard probes before selection | 360 | 360 | 46 | 46 | 2,968 / 4,832 |
| Prioritize frequent blockers (post hoc) | 300 | 360 | 51 | 51 | 2,988 / 4,872 |
| Also cover feature pairs (post hoc) | 300 | 360 | 51 | 51 | 2,988 / 4,872 |

**Recovering a previously unavailable operation can also introduce wrong
decisions.** At cap six the fixed policy stopped with no candidate in all
480 changed or unsupported runs. Induction alone recovered two prefix
formats, exhausted the candidates in 60 runs and left 300 blocked by old
probes. Selective review added three recovered formats, but also allowed
51 incorrect agreements. On the fourth, doubly blocked format, 58 runs
remained blocked and 2 still had competing predictions. The 69 empty sets
under review came from the reversed-tail format (60) and the tab format (9).

### How a blocked rule returns

For the format that keeps three characters at each end, the first long
example in seed 0 maps `abcdefghijk` to `abc..ijk`. The
[synthesizer](string_induction.py) enumerates the prefix and suffix lengths
consistent with that pair. It derives the intervening literal from the
output. This includes both the desired rule and alternatives such as a
constant output. Each gets paired with preprocessing and threshold choices.

The desired rule preserves the equality of the two old Aurora outputs
because both inputs end in `alis`. It violates the equality of the cobalt
outputs. Buying the new answers `cob..per` and `cob..int` directly falsifies
that equality. The [reviewer](revision.py) removes only that reason for
exclusion. A rule becomes eligible when every remaining probe permits it
and it fits all purchased examples. Reasons are tracked per candidate within
one run. There is no persistent or transitive dependency graph.

### Comparing policies on identical evidence

For the 540 selective-review traces at cap six, we also rescored the *same*
generated candidates and paid labels with different final probe sets.

| Final constraints | Clean including original | Wrong | Ambiguous | Blocked | Empty |
| --- | ---: | ---: | ---: | ---: | ---: |
| Restore every old probe | 180 | 0 | 0 | 291 | 69 |
| Retain probes that were not falsified | 360 | 51 | 2 | 58 | 69 |
| Ignore all probes at the end | 220 | 25 | 226 | 0 | 69 |

Restoring a falsified equality while keeping its two observed outputs
necessarily creates a contradiction. This is a consistency check. Dropping
all probes **after** selection leaves many proposals ambiguous because the
questions were chosen while the probes were active. Dropping them **before**
selection changes the questions, as in the main table.

### Two failure modes and exploratory follow-ups

- **Overlapping reasons for exclusion.** For the two-character prefix and
  five-character tail, both suffix probes are obsolete. The original reviewer
  prioritizes the probe whose removal alone would free the most candidates.
  When all scores tie, it uses declaration order and can waste four labels
  rechecking valid whitespace behavior. We added a tie-break by total number
  of blocked rules. At six answers it withdrew both stale probes in all 60
  runs but still left 60 ambiguous decisions. At ten it recovered 60 instead
  of 14. This tie-break counts program representations, so aliases can
  affect the ranking.
- **Unseen interactions.** All 60 pools contained a long input with an
  internal tab. With six answers, selective review reached such an input in
  only nine runs. The other 51 accepted the ordinary middle cut. Adding
  pairwise feature coverage after consensus changed no aggregate recovery
  or error count at either cap. The reversed-tail control exhausted the
  candidates in all 60 runs. Neither unsupported format was recovered.

The two additional policies were designed after inspecting the original
four. The counts above are in-sample comparisons on nine synthetic formats.
Seeds change input pools and ordering, so they do not add independent tasks.
Trusted answers simulate external decisions about the new specification.
An observed change in an untrusted implementation alone cannot establish
that a contract has expired.

## Protocol

This follow-up to [search reopening](REOPENING.md) simulates a new program
version. The earlier version truncated strings to five characters plus three
dots. It supplied provisional relations, which may no longer hold after an
update. Only a fresh contradiction on the relation's own pair permits
selective retraction. Reviewed labels are never withdrawn.

### Cases and budget

Use truncation only. Keep all three preprocessing choices and three threshold
choices. Hide the long-string operation from the learner. The reference strips
surrounding whitespace and changes strings longer than eight characters.
Commit `777146b` fixed these nine formats before scoring. The middle literal is shown between
the numbers of retained characters at the left and right ends.

- Unchanged control: (5, `...`, 0).
- Earlier [parameter controls](novel_clip.py): (6, `!!`, 0), (4, ` ...`, 0),
  (7, `…`, 0).
- Middle cuts: (3, `..`, 3), (2, `~`, 5), (4, `*`, 3).
- Outside the new grammar: (3, `..`, 3) with the retained tail reversed,
  and (3, `..`, 3) with `!!` replacing `..` only for internal tabs.

Pair 60 seeded draws of 48 candidate inputs per format. Compare caps of six
(primary) and ten trusted answers. The common short example is free. Each
relation review costs two answers, both reused as ordinary evidence. The
four pairs are disjoint from the selectable inputs and the audit. Use the
[three previous pairs](relations.py) plus a second suffix change from
`cobalt-paper` to `cobalt-flint`. The old pair shares four trailing characters
and may remain valid even for a middle cut. Both pairs test output equality.

### Comparisons

1. **Fixed.** Search the original two-operation library under all four probes.
2. **Induce.** When no eligible fixed candidate remains, infer a prefix,
   literal and suffix from the first purchased long example. Keep the probes.
3. **Review.** Also allow a probe to be retired if all label-consistent
   candidates are blocked and the new version violates that pair. Retain
   every other blocker. Compare with restoring all probes on exactly the
   same final evidence to isolate retraction from the value of extra inputs.
4. **Discard.** Ignore all inherited probes from the outset and allow induction.

Start with a diverse input long enough to trigger every candidate threshold.
Then maximize disagreement between distinct predictions on the sampled pool,
breaking ties by novel input features and seeded order. Keep querying under
consensus within the cap to look for unsupported behavior. Do not use target
IDs, expected parameters or audit answers for selection. All decisions must
account for every paid answer.

Score only frozen decisions. Count full recovery only when all surviving
implementations agree on the sampled pool and match the entire remaining
task pool and the 12 audit inputs. Also check the sampled predictions against
the reference during offline scoring. Report wrong agreements, hidden splits,
abstentions, actual trusted-answer cost and retractions. The grammar is
provided by hand. The experiment measures automatic construction of new
programs in that grammar, not invention of an unrestricted language.

## Reproduce offline

Run from the repository root with Python 3.12. The experiment needs no model
or external target checkout.

```bash
out=$(mktemp -d)
python3 -m projects.concepts.revision_eval --output "$out/revision.csv"
diff -u projects/concepts/results/revision.csv "$out/revision.csv"
python3 -m unittest projects.concepts.tests.test_string_induction projects.concepts.tests.test_revision projects.concepts.tests.test_revision_eval
```

The [6,480 traces](results/revision.csv) cover nine formats, 60 seeds, two
caps and six policies. Numeric query IDs index the seeded sample from zero.
A probe's `.a` and `.b` IDs name its two paid inputs. No charge is made for
running candidate code. `generated` counts proposed programs before filtering.
`reviews` lists the checked pairs and `retired` lists the falsified ones.

The [evaluator](revision_eval.py) reports `empty` if no generated candidate
fits all trusted labels, `blocked` if some fit but probes exclude them all,
and `ambiguous` if survivors differ on sampled inputs. A `split` records
disagreement visible only on held-out inputs. For a unanimous prediction,
`clean` means zero reference errors and `wrong` means at least one.
`locked` and `relaxed` are the same-label controls for review policies.
