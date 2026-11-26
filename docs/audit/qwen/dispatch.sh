#!/usr/bin/env bash
# Run one reviewer dispatch with a watchdog, serially.
#
# WHY. Three dispatches have hung silently: d46 for 6h32m, step 7b for ~1h,
# step 7b-i for 1h14m -- about 8h45m of wall clock, each found only because
# synthesis eventually went to look. The hangs share one signature: the return
# file stays at ZERO BYTES while the process sleeps at 0% CPU holding no
# socket, not even to opencode's own daemon on 127.0.0.1:49374. `opencode run`
# streams, so a live dispatch grows its return file continuously.
#
# Measured: run alone it works (a trivial probe returned in 37s, exit 0); every
# hang began when a second `opencode run` was launched while another was
# active. So this script enforces serial execution AND bounds the loss.
#
# Usage: dispatch.sh <agent> <model> <brief-file> <return-file> [label]
set -uo pipefail

AGENT=${1:?agent}; MODEL=${2:?model}; BRIEF=${3:?brief file}; OUT=${4:?return file}
LABEL=${5:-$(basename "$BRIEF" .md)}

FIRST_BYTE_TIMEOUT=${FIRST_BYTE_TIMEOUT:-360}   # 0 bytes this long  -> dead
STALL_TIMEOUT=${STALL_TIMEOUT:-1200}            # no growth this long -> dead
MAX_ATTEMPTS=${MAX_ATTEMPTS:-2}
LOG="${OUT%.txt}.dispatch.log"

say() { printf '[%s] %s\n' "$(date '+%H:%M:%S')" "$*" | tee -a "$LOG"; }

[ -r "$BRIEF" ] || { say "FATAL: brief not readable: $BRIEF"; exit 2; }

# --- serial guard: never launch beside another run -----------------------
# Match the REAL opencode process by its command name, never by `pgrep -f` on
# the args: a harness wrapper's own `bash -c` command line contains this
# script's text, including the string "opencode run --agent", so an args match
# finds the launcher that is asking and refuses itself. Observed.
live_runs() {
  ps -eo pid=,comm=,args= 2>/dev/null \
    | awk '$2 == "opencode" && $0 ~ / run / && $0 ~ /--agent/ {print}'
}
if [ -n "$(live_runs)" ]; then
  say "REFUSING: another 'opencode run' is active. This is the condition every"
  say "          hang started under. Wait for it, or stop it, then retry."
  live_runs | cut -c1-100 | tee -a "$LOG"
  exit 3
fi

attempt=1
while [ "$attempt" -le "$MAX_ATTEMPTS" ]; do
  : > "$OUT"
  say "$LABEL attempt $attempt/$MAX_ATTEMPTS: $AGENT / $MODEL ($(wc -c <"$BRIEF") byte brief)"

  opencode run --agent "$AGENT" -m "$MODEL" --auto "$(cat "$BRIEF")" > "$OUT" 2>&1 &
  pid=$!

  started=$(date +%s); last_size=0; last_change=$started; verdict=""
  while kill -0 "$pid" 2>/dev/null; do
    sleep 15
    now=$(date +%s); size=$(stat -c%s "$OUT" 2>/dev/null || echo 0)
    if [ "$size" -ne "$last_size" ]; then last_size=$size; last_change=$now; fi

    if [ "$size" -eq 0 ] && [ $((now - started)) -ge "$FIRST_BYTE_TIMEOUT" ]; then
      verdict="DEAD: zero bytes after $((now - started))s"
      break
    fi
    if [ "$size" -gt 0 ] && [ $((now - last_change)) -ge "$STALL_TIMEOUT" ]; then
      verdict="STALLED: $size bytes, no growth for $((now - last_change))s"
      break
    fi
  done

  if [ -n "$verdict" ]; then
    # Record the evidence BEFORE killing, so the diagnosis survives.
    { echo "--- watchdog evidence for $LABEL attempt $attempt ---"
      ps -o pid,etime,pcpu,stat,wchan:20 -p "$pid" 2>/dev/null
      echo "sockets held: $(ss -tnp 2>/dev/null | grep -c "pid=$pid")"
      curl -s -m 4 http://127.0.0.1:8084/slots 2>/dev/null | head -c 300; echo
    } >> "$LOG"
    say "$verdict -- killing pid $pid"
    kill "$pid" 2>/dev/null; sleep 3; kill -9 "$pid" 2>/dev/null
    wait "$pid" 2>/dev/null
    attempt=$((attempt + 1))
    [ "$attempt" -le "$MAX_ATTEMPTS" ] && say "retrying after 10s" && sleep 10
    continue
  fi

  wait "$pid"; rc=$?
  bytes=$(stat -c%s "$OUT" 2>/dev/null || echo 0)
  say "$LABEL finished: exit=$rc bytes=$bytes elapsed=$(( $(date +%s) - started ))s"
  [ "$bytes" -eq 0 ] && { say "WARNING: exit $rc but ZERO bytes -- treat as failed"; exit 4; }
  exit "$rc"
done

say "$LABEL GAVE UP after $MAX_ATTEMPTS attempts -- see $LOG"
exit 5
