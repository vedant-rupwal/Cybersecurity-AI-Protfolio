#!/usr/bin/env bash
set -euo pipefail

cd "$(dirname "$0")"
mkdir -p trivy-cache
image="${1:-zero-trust-cloud-architecture-api:latest}"
report="${2:-image-scan-latest.json}"
trap 'rm -f api-image-scan-temp.tar' EXIT
docker save --output api-image-scan-temp.tar "$image"

docker run --rm \
  --mount "type=bind,source=$PWD/api-image-scan-temp.tar,target=/scan/image.tar,readonly" \
  --mount "type=bind,source=$PWD/trivy-cache,target=/cache" \
  --mount "type=bind,source=$PWD,target=/reports" \
  --env TMPDIR=/cache \
  aquasec/trivy@sha256:7cced7cae583819fc7806d4cbc0dbbc7cad18b99f7d3e235192e6da8c091045c image \
  --input /scan/image.tar \
  --cache-dir /cache \
  --format json \
  --output "/reports/$report" \
  --scanners vuln \
  --severity HIGH,CRITICAL \
  --exit-code 1
