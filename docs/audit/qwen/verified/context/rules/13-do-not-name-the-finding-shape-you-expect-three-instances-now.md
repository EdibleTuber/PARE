# REUSABLE — DO NOT NAME THE FINDING SHAPE YOU EXPECT. Three instances now.


My step-6a brief said: "A quoted phrase that is a paraphrase is a finding in this audit
— W9 recorded exactly that pattern." The reviewer duly produced one. It filed
`ARCHITECTURE.md:24` for quoting *"a coarse final backstop"* while `pare/agent.py:600`
reads "MAX_TOOL_ROUNDS stays only as a coarse final backstop", claiming the doc was
"missing the word 'as'". Measured: the doc's quoted fragment is a **verbatim substring**
of the code comment. There is nothing missing — a quotation need not begin at a
sentence boundary. The finding was manufactured to fit the shape I described.

This is the THIRD instance of one brief defect:

1. **Dispatch 48** — the brief called p4's label problem "a finding about the
   inventory"; the reviewer filed it `[D][Low]`.
2. **Dispatch 46** — the brief headlined "p4 `{"none": true}` is WRONG here, for the
   third time" and listed three established effects; the reviewer filed three
   `[Q][Low]` findings whose own bodies each said "Nothing beyond W5 is wrong".
3. **Step 6a** — the brief named the paraphrase-quote shape; the reviewer invented a
   paraphrase that is a verbatim substring.

RULE: a brief may say what to EXAMINE and may hand over verified facts, but it must
never say what KIND of finding to expect, name a precedent as a template, or frame
settled context as a discovery. Those three all read to a reviewer as "produce one of
these". Put precedents in the SETTLED block as things not to re-file, phrase every
question as a question with a genuinely available negative answer, and say explicitly
that a clean result stated precisely is worth more than a speculative finding.
