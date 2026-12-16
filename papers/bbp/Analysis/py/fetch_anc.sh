#!/usr/bin/env bash
# Fetch the MERRA-2 ancillary files NASA used for the l2gen pair 3902641/33-32
# (papers/bbp/prompts/atmospheric_corrections.md, prompt 7).
#
# Run on a machine that can reach oceandata.sci.gsfc.nasa.gov (it times out
# from Japan). Needs Earthdata credentials in ~/.netrc
# (machine urs.earthdata.nasa.gov login ... password ...).
#
#   bash fetch_anc.sh [outdir]          # default: ./anc_files
#
# Then copy outdir/* to $PAB_DATA_DIR/scrutinize/anc_files/ on the laptop
# and run:  python l2gen_run.py nasaanc 3902641 33   (and 32).
# The CMC SST files are already there (fetched from PO.DAAC).

set -euo pipefail
out=${1:-anc_files}
mkdir -p "$out"
files=(
  # cycle 33: PACE_OCI.20250622T112257
  GMAO_MERRA2.20250622T110000.MET.nc
  GMAO_MERRA2.20250622T120000.MET.nc
  GMAO_MERRA2.20250622T090000.PROFILE.nc
  GMAO_MERRA2.20250622T120000.PROFILE.nc
  GMAO_MERRA2.20250622T110000.AER.nc
  GMAO_MERRA2.20250622T120000.AER.nc
  # cycle 32: PACE_OCI.20250621T104744
  GMAO_MERRA2.20250621T100000.MET.nc
  GMAO_MERRA2.20250621T110000.MET.nc
  GMAO_MERRA2.20250621T090000.PROFILE.nc
  GMAO_MERRA2.20250621T120000.PROFILE.nc
  GMAO_MERRA2.20250621T100000.AER.nc
  GMAO_MERRA2.20250621T110000.AER.nc
)
cookies=$(mktemp)
for f in "${files[@]}"; do
  if [[ -s "$out/$f" ]]; then echo "have $f"; continue; fi
  echo "fetching $f"
  curl -fL --netrc -b "$cookies" -c "$cookies" -o "$out/$f" \
    "https://oceandata.sci.gsfc.nasa.gov/getfile/$f"
done
rm -f "$cookies"
ls -l "$out"
