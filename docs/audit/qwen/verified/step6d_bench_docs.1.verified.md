# Verified: step 6d — the bench deployment documents

- Repo: PARE, `main`, HEAD `8ec08f3`.
- Reviewer: `reviewer-egpu` / `local/Qwen3.6-35B-A3B-UD-IQ4_NL_XL`, 434-line RETURN,
  exit 0, **795 seconds**.
- Read-receipt: `INDEX.md` `wc -l = 133` — **correct**.
- Reviewer outcome: **66 claims checked** (INSTALL.md 38, KIOSK-UBUNTU.md 28), two
  findings, an 18-item Pi hand-over list with a settle-command per item, and a
  per-command GNU-vs-uutils table.
- Synthesis outcome: **both findings real, both folded into W20 [Low]**. S4's question
  answered clean. The `uutils` lead came back clean on the half that was settleable.

## W20 — the finding is the hand-off, not the typo

`bench/KIOSK-UBUNTU.md:88-90`, under `## 4. Install the unit`:

```bash
sudo install -m 644 ~/pare-bench/systemd/pare-bench-kiosk.service \
    /etc/systemd/system/pare-bench-kiosk.service
```

`bench/INSTALL.md:51` creates the checkout at `~/PARE`, and the unit lives at
`bench/systemd/` inside it. The written path is wrong twice over — wrong root, and
the `bench/` segment missing — and **`pare-bench` is the Pi's hostname**, not a
directory: `workers.yaml:113` is the live comment "Networked hardware worker on
pare-bench (100.97.133.126)". Measured: no `pare-bench` tree exists on this disk.
Whether one exists on the Pi is a Pi measurement and is not claimed, but it cannot be
the tree INSTALL.md just told the operator to create.

**What makes it worth a row is three sentences earlier in the sibling document.**
`bench/INSTALL.md:139-143` sends the operator here in bold — "**Follow
`KIOSK-UBUNTU.md` instead of copying the unit straight in.**" — and says why: "I had
no access to the Pi and could not test any of it, so that file proves one layer at a
time — a failure tells you which layer instead of leaving you with a blank screen and
four candidates."

The method is sound and the honesty is real. It is also the map: the document exists
because it could not be tested, and the untested step is the one that fails. That is
now rule 34 — an admission of untestedness is a lead, not a caveat.

**Redundant as well as broken, which is what caps it at Low.**
`scripts/bench_deploy.sh:30-31` already installs both units from the repo, and
`INSTALL.md:53-54` runs that script. An operator following INSTALL.md **already has
the kiosk unit installed correctly** before reaching §4. So the failure is
`install: cannot stat ...` on an unnecessary step: loud, local, cheap to reverse.

**Second site, folded in rather than given its own row.** `KIOSK-UBUNTU.md:71` says
"The unit runs `setterm --blank 0 --powersave off`"; the unit (`:58`) runs
`ExecStartPre=-/usr/bin/setterm --blank 0 --powersave off --cursor off`. The quoted
command is a subset, so the paragraph's actual point — tty blanking — is correct.
**Wrong when written, not drift:** `git log -S` puts the doc sentence and the unit's
`--cursor off` in the same commit, `8263b50`. Second instance of the mechanism W13
established. The reviewer labelled it "not a false claim"; a claim that the unit runs
X, where the unit runs X plus Y, is false about the unit even when harmless — but its
consequence is near-nil, which is why it is a site inside W20 and not a row of its
own. The register's value is in what it would be reasonable to act on.

## S4's question, answered clean

The brief asked directly: do these documents add a fifth and sixth unpinned copy of
the loopback bind? **No.** Where they state the bind, the port or the origin, the
values agree with `bench/systemd/pare-bench-status.service` and with
`bench/status_server.py`. **S4's four copies remain four**, which is worth recording
because the finding's weight is precisely the number of places that must agree and
are never compared.

## The uutils lead — clean, and correctly halved

The brief handed over recorded project knowledge, flagged as a hypothesis with a
timestamp: the Pi's coreutils are the Rust `uutils`, whose failures "look like disk
errors." It asked for only the settleable half — whether the documents' commands use
GNU-only flags.

That is exactly what came back: every shell command in both files tabulated, with a
GNU-specific column and a "settled from" column. **No `dd`, `truncate`, `losetup` or
raw-device command appears in either document at all**, so the recorded hazard has no
site here. The only GNU-style flags are `head -12` and `head -c 400`, both supported
by `uutils`, and the reviewer correctly noted that `curl` is not a coreutil. Whether
the Pi's coreutils actually are `uutils` remains unmeasured — the host is down
(re-pinged at filing: 100% packet loss) — and is not claimed.

## Rule 33 held on its first test

The 6c brief's measurement instruction had overshot into deferring readable facts.
This brief carried the two-sided form, and the reviewer deferred nothing that was
readable: every command row names where the claim was settled, and the Pi-only claims
are in a separate list from the findings, as asked. The failure mode that produced
F4 and F5 in 6c did not recur.

## The Pi hand-over, 18 items with settle-commands

Kept here in full because it is a deliverable of the step and is what the next
operator with physical access should run. It ADDS to 7c-ii's ten, overlapping on the
`pare` user and group membership, so the two do not simply sum.

1. `pare` user exists, uid 1000, `/home/pare`, `/bin/bash` (INSTALL:77,
   KIOSK:16-17) — `id pare`
2. `pare` in `video`, `render`, `input` (INSTALL:88, KIOSK:20-21) — `id`
3. `pare` is tailscale operator (INSTALL:82) — `tailscale status --json` as `pare`
4. DSI ribbon connected (KIOSK:27) — `cat /sys/class/drm/card1-DSI-1/status`
5. `cage` at `/usr/bin/cage` (KIOSK:41) — `command -v cage`
6. `chromium` at `/snap/bin/chromium` (KIOSK:42) — `command -v chromium`
7. `pare-bench-status` enabled and active (INSTALL:123) — `systemctl is-enabled`
8. `pare-bench-kiosk` enabled and active (KIOSK:92) — `systemctl is-enabled`
9. `setterm --blank 0 --powersave off` effective (KIOSK:71) — `setterm --blank`
10. `consoleblank=0` in kernel cmdline (KIOSK:77) — `cat /boot/firmware/cmdline.txt`
11. `getty@tty1` enabled but inactive (KIOSK:107) — `systemctl is-enabled getty@tty1`
12. Artifact drive mounted at `/mnt/bench-store`, ownership correct (INSTALL:155) —
    `ls -la /mnt/bench-store`
13. `/mnt/bench-store/.bench-store-id` holds the UUID `workers.yaml` pins
    (INSTALL:158) — `cat` it
14. ArcticBase reachable (INSTALL:43) — `curl -m3 http://100.82.222.92:2929/api/health`
15. `bench_deploy.sh --check` returns 0 (INSTALL:53)
16. `cage -- chromium --kiosk ... http://127.0.0.1:8080/` works from tty1 (KIOSK:52)
17. The iptables REJECT drill shows "FIRST FAILURE: ARCTICBASE" (KIOSK:123-128)
18. Stopping the status unit shows "LOCAL STATUS SERVICE NOT ANSWERING" (KIOSK:137-141)

Items 17 and 18 are deliberate failure drills the document builds in — the kiosk is
designed so a failure names its own layer, which is the same reasoning
`INSTALL.md:139-143` gives for the layered procedure. Worth running together, since
they are the test of that design.

## Not claimed

Whether the Pi has any `pare-bench` directory (W20 does not need it: the path still
disagrees with the checkout INSTALL.md creates). Whether the Pi's coreutils are
`uutils`. Whether `bench_deploy.sh --check` currently reports drift — the script
exists and its unit list is correct in the repo, but running it needs the Pi.
