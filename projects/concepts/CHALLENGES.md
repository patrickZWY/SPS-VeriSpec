# Challenging a consensus when the rule language is incomplete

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

Stop on the first contradiction that eliminates every survivor. The primary
follow-up compares packed and repeated at four answers. We evaluate these
policies on the known tasks and a second, separately authored panel of six
conditional formats. We fixed the edit policies before inspecting the second
panel. Report those results separately. Answer counts measure calls only.
A packed question may be harder for a human to answer.
