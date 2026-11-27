# REUSABLE — verifying the hard half of a claim is not verifying the claim


T6 of the agent.py recovery sub-audit: synthesis checked the difficult,
cross-package half of a claim, got it right, and never read the three
consecutive lines in the open file that falsified the rest of it.

The claim (`pare/agent.py:871-872`): "The content is the descriptor's **eight
fields as-is plus a retrieval command**" — i.e. a 9-key object.

**What I verified, correctly and at some effort.** That "eight" is right:
`ARTIFACT_DESCRIPTOR_FIELDS` (`agent_core/workers/artifacts.py:27`) is seven,
its docstring explains that `produced_by` is "the eighth field of the object
that gets published, added by the daemon AFTER validation", and
`risk_pool.py:684-687` builds the descriptor from exactly those seven plus
`produced_by`. Two files in an installed dependency, and the count is subtle
enough that a reviewer who "corrects" 8 to 7 has misread which object is
counted.

**What I did not read.** `:906-908`, three consecutive lines in the function
already open: `content = dict(descriptor)` (8), `content["retrieval"] = ...`
(9), `content["produced_at_project"] = slug` (**10**). The docstring omits a
field. W26.

**The failure mode has a shape worth recognising.** A claim with a hard part
and an easy part attracts all the effort to the hard part, and the easy part
gets credited by association — "I checked the count, the count is right, R5 is
right." Verifying a hard sub-claim produces the FEELING of having verified the
claim, which is exactly when to re-read the sentence and ask what else it
asserts.

**The procedure:** after settling the difficult half, re-read the claim as a
sentence and list every assertion in it separately. Here: (a) the content
includes the descriptor's fields, (b) there are eight of them, (c) as-is,
(d) plus a retrieval command, (e) and nothing else. (e) is the one nobody
checks, because it is implied rather than stated — and an enumeration always
implies it.

**Second finding from the same dispatch, a different class.**
`tests/test_publish_artifact_descriptor.py:68` is
`EXPECTED_RETRIEVAL = f"scp {DESCRIPTOR['host']}:{DESCRIPTOR['path']} ."` — the
expectation is built by the same f-string, from the same dict, as the code under
test. With respect to quoting it is a tautology: green for any path value,
before a fix and after. So the test that appears to cover the retrieval line
cannot detect X7's injection vector, and X7's regression test must be NEW, must
pin a LITERAL string containing metacharacters, and must be verified failing
against pre-fix code. **When a test's expected value is computed the same way
as the actual value, it pins the shape and tests nothing about the
transformation.** That is the second instrument in this audit unable to see
what it appears to measure, after `sweep_rejects.py`.
