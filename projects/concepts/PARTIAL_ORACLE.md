# How much can we recover with a limited oracle?

## Experiment protocol

The [bootstrap experiment](BOOTSTRAP.md) found 107 regressions among 769 unique
first-generation proposals. It used up to six trusted answers per recovery.
This follow-up asks whether hand-written metamorphic relations can detect bad
proposals without reference answers and reduce the number of answers needed to
recover. We use the same synthetic tasks and faults, so the comparison is
exploratory. We freeze these choices before evaluating the new probes on faults.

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

Each task has 60 independently seeded draws of 48 inputs from its pool. After
retraction, faults sharing a task and seed have identical evidence. Run each
arm once per pool, then join with the previous proposals for the conditional
analysis. All labels used to select inputs come from the budgeted callback.
Score frozen decisions offline. Probe inputs, query pools and audit sets are
pairwise disjoint within a task.
