# REUSABLE — enumerating destinations caps the search at your enumeration


Step 3a's brief asked a reviewer to trace one object "to each of these three
destinations" and name every line that copies or mutates it. It did exactly that,
correctly, and reported the three consistent — which they are. The defect was in a
**fourth** consumer, in a different package, that the enumeration excluded by
implication. Synthesis found it by reading the caller; the reviewer never looked
there, because it had been told how many places to look.

The rule: a question that lists the places to check converts a census into a
checklist. Where the point is coverage — every consumer, every call site, every
construction, every writer of a field — **ask for the census and say the count is
unknown to you**: "list every consumer of this object anywhere in the repo or its
installed dependencies, including ones outside this package; state how many you
found." Keep enumerations for when the list genuinely IS the scope, and say so.

Corollary, learned the same way: when a brief asks for a trace of a mutable object,
ask explicitly **who else holds a reference to it**. The three destinations in step
3a were all deep copies; the only consumer holding the live object was the one not
asked about.
