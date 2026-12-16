#!/usr/bin/env bash
# Fetch the MERRA-2 ancillary files NASA used for the l2gen pairs 3902641/33-32
# and 3902641/41-40 (papers/bbp/prompts/atmospheric_corrections.md, prompts
# 7 and 9). Files already in outdir are skipped.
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
  # pair 2 (prompt 9), cycle 41: PACE_OCI.20250630T110938
  GMAO_MERRA2.20250630T110000.MET.nc
  GMAO_MERRA2.20250630T120000.MET.nc
  GMAO_MERRA2.20250630T090000.PROFILE.nc
  GMAO_MERRA2.20250630T120000.PROFILE.nc
  GMAO_MERRA2.20250630T110000.AER.nc
  GMAO_MERRA2.20250630T120000.AER.nc
  # pair 2 (prompt 9), cycle 40: PACE_OCI.20250629T103426
  GMAO_MERRA2.20250629T100000.MET.nc
  GMAO_MERRA2.20250629T110000.MET.nc
  GMAO_MERRA2.20250629T090000.PROFILE.nc
  GMAO_MERRA2.20250629T120000.PROFILE.nc
  GMAO_MERRA2.20250629T100000.AER.nc
  GMAO_MERRA2.20250629T110000.AER.nc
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
