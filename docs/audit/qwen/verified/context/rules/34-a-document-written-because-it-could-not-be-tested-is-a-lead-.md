# REUSABLE — a document written because it could not be tested is a lead, not a caveat


When a document says in its own words that its procedure was never run, that
sentence is the highest-value line in the file. It tells you the author's
confidence is derived rather than measured, and it marks every step below it as
unverified. Treat it as a pointer to walk the procedure against the repo
step by step, not as a disclaimer that excuses what follows.

**Measured instance (step 6d, 2026-11-26).** `bench/INSTALL.md:139-143` sends
the operator to a sibling document in bold — "**Follow `KIOSK-UBUNTU.md`
instead of copying the unit straight in.**" — and gives the reason plainly: "I
had no access to the Pi and could not test any of it, so that file proves one
layer at a time — a failure tells you which layer instead of leaving you with a
blank screen and four candidates."

The method described there is good, and the document is honest. It is also
where W20 lives: §4, "Install the unit," points at `~/pare-bench/systemd/`,
which is the Pi's HOSTNAME rather than the `~/PARE` checkout the sibling
document creates four sections earlier. The untested step is the one that
fails, and the author said in advance which steps those were.

**The habit.** Grep the operator docs for the admission — "untested",
"could not test", "I had no access", "should work", "in theory", "not verified
on" — and walk every procedure under it against the repo. A caveat is a map of
where the defects are.

**Related and distinct from rule 19.** A documented accepted risk is not a
finding. "I could not test this" is not an accepted risk; it is an unmeasured
claim, and unmeasured is exactly what this audit exists to measure.

**Facts for later steps (step 6d).** `bench/INSTALL.md` (221 lines) and
`bench/KIOSK-UBUNTU.md` (141) had no prior coverage; 66 claims checked, one
finding (W20). The bench deploy path is `scripts/bench_deploy.sh`, which
installs BOTH units from the repo (`:30-31`,
`bench/systemd/pare-bench-{status,kiosk}.service` -> `/etc/systemd/system/`) and
is invoked by `INSTALL.md:53-54`; it is the tested path and the kiosk document's
manual `install` block is redundant to it. The checkout on the Pi is `~/PARE`
(`INSTALL.md:51`); `pare-bench` is the HOSTNAME (`workers.yaml:113`), not a
directory. **Neither bench document adds a copy of the loopback bind** — S4's
four copies remain four. **Neither document contains a `dd` or raw-device
command**, so the recorded `uutils` hazard (the Pi's coreutils are the Rust
implementations, whose failures "look like disk errors") has no site in these
files; that note is recorded project knowledge and was NOT re-measured, since
the Pi is down. The only GNU-style flags in either file are `head -12` and
`head -c 400`, both supported by `uutils`; `curl` is not a coreutil at all.
