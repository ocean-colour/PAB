#!/usr/bin/env bash
# The blue fits on Nautilus: the script both blue_check_job.yaml and
# blue_fit_job.yaml run (papers/bbp/prompts/bbp_fits_600nm.md, Blue fits
# prompt 4). It is read from the image, so the image tag pins it.
#
# Settings (environment):
#   V2        release store, read only          (/data/v2)
#   STAGED    staged database and selections    (/data/blue_fits)
#   OUT       where the results go              (/data/blue_fits, or a subfolder)
#   SEL, SEL_SHA, N_SEL   the selection file, its sha256, its number of rows
#   DB_SHA    sha256 of the staged database, checked when OUT has no blue fit yet
#   JOBS      number of workers
#   SCRATCH   working space, IN MEMORY           (/scratch)
#             On a node's disk the 300 MB snapshots made every commit take
#             ~10 s and locked the database for the fits (Q&A/Blue fits entry 4).
#   CKPT_EVERY, MIN_MBPS   seconds between checkpoints; slowest disk accepted
#
# Exit codes: 2 = refused before any fit (the job must not retry);
#             1 = failed later (a retry resumes from the last checkpoint).
set -uo pipefail
ulimit -n 65536 2>/dev/null || true
V2=${V2:-/data/v2}; STAGED=${STAGED:-/data/blue_fits}; OUT=${OUT:?}
SEL=${SEL:?}; SEL_SHA=${SEL_SHA:?}; N_SEL=${N_SEL:?}; DB_SHA=${DB_SHA:?}; JOBS=${JOBS:?}
SCRATCH=${SCRATCH:-/scratch}; CKPT_EVERY=${CKPT_EVERY:-120}; MIN_MBPS=${MIN_MBPS:-1}
VERSION=2.1-blue
HERE=$(cd "$(dirname "$0")" && pwd)
LOCAL=$SCRATCH/pab.db
export PAB_DATA_DIR=$SCRATCH/blue          # chain files go to the local disk
export V2 SEL N_SEL OUT LOCAL VERSION
LOG=$OUT/blue_fit.log

# nothing may be written under the release store: check before the first write
for p in "$OUT" "$LOCAL" "$PAB_DATA_DIR"; do
  case "$(realpath -m "$p")/" in
    "$(realpath -m "$V2")"/*) echo "ABORT: $p is under $V2"; exit 2;;
  esac
done
if [ -w "$V2" ] || [ -w "$V2/pab.db" ]; then echo "ABORT: $V2 is writable; mount it read-only"; exit 2; fi
mkdir -p "$OUT/fit_chains" "$PAB_DATA_DIR/fit_chains" || exit 2

say() { echo "$*" | tee -a "$LOG"; }
log() { say "=== $1 $(date -Is) ==="; }
abort() { log "ABORT: $1"; exit 2; }
ckpt() { python "$HERE/blue_checkpoint.py" --db "$LOCAL" --chains "$PAB_DATA_DIR/fit_chains" \
           --out "$OUT" --version "$VERSION" 2>&1 | tee -a "$LOG"; }
counts() { python - "$1" <<'PY' 2>&1 | tee -a "$LOG"
import sqlite3, sys
c = sqlite3.connect(f"file:{sys.argv[1]}?mode=ro", uri=True)
print("fits by (algorithm, version, wave_max):", c.execute(
    "SELECT algorithm, pab_version, wave_max, COUNT(*) FROM fits GROUP BY 1,2,3").fetchall())
PY
}
v2state() { { stat -c '%s %y %n' "$V2/pab.db" "$V2/fit_chains"; sha256sum "$V2/pab.db"
              echo "v2 chain files: $(ls "$V2/fit_chains" | wc -l)"; } | tee "$SCRATCH/v2_$1" | tee -a "$LOG"; }

log "PROVENANCE (attempt on $(hostname), node ${NODE_NAME:-?}, $JOBS workers)"
python -c "import json; from pab.config import package_versions; pv=package_versions(); print('pab', pv['pab'], 'git_sha', json.dumps(pv['git_sha']))" 2>&1 | tee -a "$LOG"
grep -m1 'model name' /proc/cpuinfo | tee -a "$LOG"

log "PRE-FLIGHT"
echo "$SEL_SHA  $SEL" | sha256sum -c - 2>&1 | tee -a "$LOG" || abort "selection sha"
python - <<'PY' 2>&1 | tee -a "$LOG" || abort "selection / replay chain files"
import csv, os, sys
ids = [r["fit_id_v2_0"] for r in csv.DictReader(open(os.environ["SEL"]))]
have = set(os.listdir(os.environ["V2"] + "/fit_chains"))
miss = [i for i in ids if i + ".npz" not in have]
print("selection", len(ids), "| replay chain files missing:", len(miss), miss[:3])
sys.exit(bool(miss) or len(ids) != int(os.environ["N_SEL"]))
PY
python - "$MIN_MBPS" <<'PY' 2>&1 | tee -a "$LOG" || abort "the write test"
import os, sys, time
path, block = os.environ["OUT"] + "/.write_test", os.urandom(1 << 20)
limit, n = float(sys.argv[1]), 0
t0 = time.monotonic()
try:
    with open(path, "wb") as f:
        # give up once 100 MB can no longer make the limit
        while n < 100 and time.monotonic() - t0 < 105 / limit:
            f.write(block); f.flush(); os.fsync(f.fileno()); n += 1
finally:
    os.path.exists(path) and os.remove(path)
speed = n * 1.048576 / (time.monotonic() - t0)
print(f"write test: {n} MiB at {speed:.2f} MB/s (limit {limit:g})")
if n < 100 or speed < limit:
    sys.exit("the PVC is too slow for the checkpoints; try again later or on another node")
PY
log "V2 BEFORE"; v2state before

# start from the last checkpoint if there is one, else from the staged database
START=$OUT/pab.db; [ -f "$START" ] || START=$STAGED/pab.db
cp "$START" "$LOCAL" || abort "copy of $START"
python - "$(sha256sum "$LOCAL" | cut -d' ' -f1)" "$DB_SHA" <<'PY' 2>&1 | tee -a "$LOG" || abort "the starting database"
import os, sqlite3, sys
sha, want = sys.argv[1:]
c = sqlite3.connect(f"file:{os.environ['LOCAL']}?mode=ro", uri=True)
ids = [r[0] for r in c.execute("SELECT fit_id FROM fits WHERE pab_version=?", (os.environ["VERSION"],))]
empty = c.execute("SELECT COUNT(*) FROM fits WHERE pab_version=? AND fit_id NOT IN (SELECT fit_id FROM fit_results)", (os.environ["VERSION"],)).fetchone()[0]
ok = c.execute("PRAGMA quick_check").fetchone()[0]
have = set(os.listdir(os.environ["OUT"] + "/fit_chains"))
lost = [i for i in ids if i + ".npz" not in have]
print(f"starting database: sha256 {sha}, quick_check {ok}, {len(ids)} blue fits, {len(lost)} without a chain file, {empty} without results")
if ok != "ok" or lost or empty:
    sys.exit("damaged database, or incomplete fits")
if not ids and sha != want:
    sys.exit("a fresh run must start from the staged database")
PY
# WAL: a snapshot in progress does not lock out the process that writes the fits
python -c "import sqlite3; c=sqlite3.connect('$LOCAL'); print('journal mode:', c.execute('PRAGMA journal_mode = WAL').fetchone()[0])" 2>&1 | tee -a "$LOG"
log "BEFORE (from $START)"; counts "$LOCAL"

( while true; do sleep "$CKPT_EVERY"; ckpt; done ) & CKPT_PID=$!
( while true; do
    echo "MEMSAMPLE $(date -Is) cgroup_bytes=$(cat /sys/fs/cgroup/memory.current 2>/dev/null)" >> "$LOG"; sleep 300
  done ) & MEM_PID=$!

log "BLUE FIT start (--wave-max 600, --jobs $JOBS)"
pab --db "$LOCAL" --outdir "$PAB_DATA_DIR/pipeline" --stage fit --jobs "$JOBS" \
    --matchups-csv "$SEL" --replay-chains "$V2/fit_chains" \
    --wave-max 600 --fit-version "$VERSION" 2>&1 | stdbuf -oL cut -c1-2000 | tee -a "$LOG"
RC=$?
log "BLUE FIT end rc=$RC"
kill $CKPT_PID $MEM_PID 2>/dev/null
# a checkpoint still running finishes first: the lock makes this one wait for it
SYNC=1; for i in 1 2 3; do ckpt && { SYNC=0; break; }; sleep 10; done
[ $SYNC = 0 ] || { log "FAILED: final checkpoint"; exit 1; }

log "AFTER"; counts "$OUT/pab.db"
python - "$LOG" <<'PY' 2>&1 | tee -a "$LOG"; GATES=$?
import csv, os, re, sqlite3, statistics as st, sys
c = sqlite3.connect(f"file:{os.environ['LOCAL']}?mode=ro", uri=True)
v = os.environ["VERSION"]
rows = c.execute("SELECT fit_id, matchup_id, wave_max, rrs_source FROM fits WHERE pab_version=?", (v,)).fetchall()
want = {r["matchup_id"] for r in csv.DictReader(open(os.environ["SEL"]))}
have = set(os.listdir(os.environ["OUT"] + "/fit_chains"))
missing = want - {r[1] for r in rows}
bad = [r[0] for r in rows if r[2] != 600 or ":replay:" not in (r[3] or "")]
lost = [r[0] for r in rows if r[0] + ".npz" not in have]
# every fit needs the 12 results of a release fit, all of them numbers
full = dict(c.execute("SELECT r.fit_id, COUNT(r.value) FROM fit_results r JOIN fits f USING (fit_id) WHERE f.pab_version=? GROUP BY 1", (v,)))
short = [r[0] for r in rows if full.get(r[0]) != 12]
errors = open(sys.argv[1]).read().count("ERROR pab.fit: fit failed")
print(f"fits without their 12 results: {len(short)}; 'fit failed' lines in the log, all attempts: {errors}")
print(f"blue fits {len(rows)} of {len(want)}; not fitted {len(missing)} {sorted(missing)[:5]}")
print(f"wrong window or not replayed: {len(bad)}; without a chain file on the PVC: {len(lost)}; integrity: "
      + c.execute("PRAGMA integrity_check").fetchone()[0])
t = [(float(a), int(b)) for a, b in re.findall(r"fit time: ([\d.]+) s in the worker \(its fit no\. (\d+)\)", open(sys.argv[1]).read())]
for name, x in (("first fit of a worker", [a for a, b in t if b == 1]), ("later fits", [a for a, b in t if b > 1])):
    if x:
        print(f"seconds per fit, {name}: median {st.median(x):.1f}, {min(x):.1f}-{max(x):.1f}, n={len(x)}")
sys.exit(bool(missing or bad or lost or short))
PY
echo "memory peak (GB): $(awk '{printf "%.1f", $1/2^30}' /sys/fs/cgroup/memory.peak 2>/dev/null)" | tee -a "$LOG"
log "V2 AFTER"; v2state after
cmp -s "$SCRATCH/v2_before" "$SCRATCH/v2_after" && say "v2 unchanged: yes" || say "v2 unchanged: NO"
log "BLUE_FIT_DONE rc=$RC gates=$GATES"
[ "$RC" = 0 ] && [ "$GATES" = 0 ] || exit 1
