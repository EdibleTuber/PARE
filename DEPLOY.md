# Deploying PARE

This covers the PARE host (the daemon, and ArcticBase beside it) and the bench
Pi. Two workers also run on machines of their own. `pare-hardware-mcp` runs on
the bench Pi and is deployed by its own repo's `scripts/bench_deploy.sh`.
`pare-frida-mcp` runs on the laptop the Android device is attached to; see
[`docs/frida-quickstart.md`](docs/frida-quickstart.md#2-serve-the-worker-on-the-tailnet).
Nothing here is required to *run* PARE from a terminal — see
[`QUICKSTART.md`](QUICKSTART.md) for that.

## The daemon, as a user service

The unit that is actually deployed is
[`deploy/systemd/pare-daemon.service`](deploy/systemd/pare-daemon.service).
It expects the checkout at `~/Projects/PARE`. Install it unedited:

```bash
cp deploy/systemd/pare-daemon.service ~/.config/systemd/user/
systemctl --user daemon-reload
systemctl --user enable --now pare-daemon
loginctl enable-linger "$USER"    # so it starts at boot, not at first login
```

If the checkout is somewhere else, or a host needs its own settings, put the
difference in a drop-in instead of editing the unit, so the installed copy still
matches this repo:

```ini
# ~/.config/systemd/user/pare-daemon.service.d/checkout.conf
[Service]
WorkingDirectory=/path/to/PARE
# The empty line clears the unit's ExecStart before replacing it.
ExecStart=
ExecStart=/path/to/PARE/.venv/bin/python -m pare
```

Then run `systemctl --user daemon-reload` and restart the daemon.

Verify against the file rather than from memory — these two drift:

```bash
# The unit AND every drop-in, each under its own path comment. Use this, not
# `show -p FragmentPath`: FragmentPath names the main unit only, so a diff
# against it PASSES while being blind to any drop-in — and a drop-in is the
# usual reason the running daemon differs from this repo (the manager-token
# one, for instance). A verification step that reassures while missing the
# delta is worse than no step.
systemctl --user cat pare-daemon

# Then compare the main unit, and read the output above for any drop-in the
# repo does not account for.
diff "$(systemctl --user show -p FragmentPath --value pare-daemon)" \
     deploy/systemd/pare-daemon.service
systemctl --user show -p DropInPaths --value pare-daemon
```

`pare-cli` is run interactively in a terminal, not as a service.

## The bench Pi

The status server and kiosk units, the drive, and the by-hand bring-up that
proves each layer separately: [`bench/INSTALL.md`](bench/INSTALL.md) and
[`bench/KIOSK-UBUNTU.md`](bench/KIOSK-UBUNTU.md). Deploys are driven by
[`scripts/bench_deploy.sh`](scripts/bench_deploy.sh); diagnose with
[`scripts/bench_doctor.sh`](scripts/bench_doctor.sh).

Editing anything under `bench/` changes nothing at the bench until a deploy
runs — the units serving the screen are the installed copies under
`/etc/systemd/system/`, not the files in the repo. `/opt/pare/DEPLOYED_FROM`
records which commit is actually out there.

## Shutting the bench Pi down

The Pi 5 has an onboard power button beside the USB-C jack, and it is registered
as a real input device (`pwr_button`, `event0`) with logind's default
`HandlePowerKey=poweroff`. **In the bench enclosure it is not reachable**, which
is why there are two other routes.

### The touchscreen control

The status page carries a `SHUT DOWN` button: tap once to arm, tap again within
five seconds to confirm, and it reverts on its own if you walk away. It POSTs to
`/power/off` on the local status server.

Two properties make that endpoint safe, and **both must hold** — if you change
either, re-read the other:

- The status server binds `127.0.0.1:8080`, so only something on this Pi can
  reach it.
- It refuses cross-origin POSTs. The realistic attacker is not a person on the
  network but a workbench object rendered in the kiosk's iframe, which is a
  different origin.

Authorization is `deploy/polkit/50-pare-poweroff.rules`, which grants `pare`
power-off **only** — not reboot, suspend or hibernate — for both
`org.freedesktop.login1.power-off` and `…-power-off-multiple-sessions`. The
second matters because the kiosk holds a logind session, so it is usually the
one that fires.

Handoff to the workbench is a **button, not a timer**. It used to redirect after
2.5 seconds, which meant this page — the only screen with the shutdown control,
and the only one that still works when ArcticBase is down — was visible for two
and a half seconds at a time, with no way back under `--kiosk`.

### A physical button — use J2, not GPIO

Worth having, because it works when the screen is frozen, Chromium has died, the
network is down, or the Pi is already off — none of which a web page can do.

**On a Pi 5 the right connection is the J2 breakout**, a two-pad footprint
between the RTC battery connector and the board edge. Raspberry Pi's own
documentation: *"This breakout allows you to add your own power button to
Raspberry Pi 5 by adding a Normally Open (NO) momentary switch bridging the two
pads"*, performing *"the same actions as the onboard power button"*.

Solder a 2-pin header (or wires) to J2 and run a normally-open momentary switch
out through the enclosure. That is electrically the onboard button, so:

- no `config.txt` change, no device-tree overlay, no kernel involvement;
- no conflict with the Pi's own I2C pins;
- it works in **both** directions — clean shutdown while running, power-on from
  off — because the circuit is live in standby (the pads sit at ~3.3 V while the
  board is powered but off, pulled up through the PMIC).

That last property is the one that matters here: the touchscreen control above
can halt the bench but cannot start it, so without a physical button a clean
shutdown leaves you power-cycling at the USB-C end.

**Do not reach for `dtoverlay=gpio-shutdown` on a Pi 5.** It is the standard
answer for Pi 4 and earlier, where firmware wakes the board when GPIO3 is pulled
low. On Pi 5 the power path goes through the PMIC rather than the SoC, and
Raspberry Pi's power-button documentation does not mention GPIO3 or the overlay
at all. It may still *halt* the board, but wake-from-halt should not be assumed —
and halt-without-wake is the failure mode that leaves the bench unreachable.

(The overlay does ship with this image, at
`/boot/firmware/current/overlays/gpio-shutdown.dtbo` — note that path, not the
`/boot/firmware/overlays/` most Pi documentation names. If you ever use it on
another board, GPIO2/3 are the Pi's own I2C pins and `dtparam=i2c_arm=on` is set
here; the touchscreen is on bus 10, so bus 1 looks free, but check first.)

## ArcticBase

The workbench host, run under Docker on the inference server:
[`deploy/arcticbase/README.md`](deploy/arcticbase/README.md). The override in
that directory supplies the `build:` stanza the shipped compose file comments
out, and the upload cap — both load-bearing, for reasons that file records.
