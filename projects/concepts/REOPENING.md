# When should search reopen?

## Protocol

The [previous control](PARTIAL_ORACLE.md) made the correct plan ineligible.
Here we remove operations from the language itself. We freeze the following
protocol before comparing policies. The tasks and earlier results are known,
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
