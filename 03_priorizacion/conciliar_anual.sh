#!/usr/bin/env bash
set -euo pipefail
year=$1
src=$2
out=$3
mkdir -p "$out"
g++ -std=c++17 -O2 "$(dirname "$0")/conciliar.cpp" -o "$out/conciliar"
{ for f in "$src"/*.csv; do if [[ "$(basename "$f")" != *det* ]]; then echo @CAB; iconv -f UTF-16 -t UTF-8 "$f"; echo; fi; done
  for f in "$src"/*det*.csv; do echo @DET; iconv -f UTF-16 -t UTF-8 "$f"; echo; done; } | "$out/conciliar" "$year" "$out" /dev/null
