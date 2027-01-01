# Revising a rule after the output format changes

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
Freeze these nine formats before scoring. The middle literal is shown between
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
task pool and the 12 audit inputs. Report wrong agreements, hidden splits,
abstentions, actual trusted-answer cost and retractions. The grammar is
provided by hand. The experiment measures automatic construction of new
programs in that grammar, not invention of an unrestricted language.
