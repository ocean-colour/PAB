#!/usr/bin/env bash
# Build pab:2.1.0-blue3 from the COMMITTED PAB tree on top of pab:2.1.0-blue
# (see Dockerfile.blue2). Never touches :latest.
#   bash nautilus/build_blue2.sh           # build and compare the packages
#   bash nautilus/build_blue2.sh --push    # and push
set -euo pipefail
I=gitlab-registry.nrp-nautilus.io/profx/pab
TAG=${TAG:-2.1.0-blue3}
cd "$(dirname "$0")/.."
if [ -n "$(git status --porcelain -- pab nautilus setup.py)" ]; then
  echo "FATAL: uncommitted changes in pab/, nautilus/ or setup.py"; exit 1
fi
STAGE=$(mktemp -d); trap 'rm -rf "$STAGE"' EXIT
mkdir "$STAGE/PAB"
git archive HEAD -- pab nautilus versions setup.py README.md Dockerfile | tar -x -C "$STAGE/PAB"
# the base image's commits, with PAB's replaced
SHAS=$(docker run --rm --entrypoint printenv $I:2.1.0-blue PAB_GIT_SHAS |
  python3 -c "import json,sys; d=json.load(sys.stdin); d['PAB']=sys.argv[1]; print(json.dumps(d,separators=(',',':')))" "$(git rev-parse --short HEAD)")
echo "== PAB_GIT_SHAS=$SHAS"
docker build -f nautilus/Dockerfile.blue2 --build-arg "PAB_GIT_SHAS=$SHAS" -t $I:$TAG "$STAGE"
echo "== packages that differ from 2.1.0-blue (none expected):"
diff <(docker run --rm --entrypoint pip $I:2.1.0-blue freeze) <(docker run --rm --entrypoint pip $I:$TAG freeze) && echo none
if [[ "${1:-}" == "--push" ]]; then docker push $I:$TAG; fi
