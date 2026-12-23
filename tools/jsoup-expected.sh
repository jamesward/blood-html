#!/usr/bin/env sh
# Writes <dir>/expected/<file>.txt: jsoup 1.24.1's Document.text() of each file in
# <dir>/corpus, for fixtures/ and, when there, fixtures/local/.
set -eu
here=$(cd "$(dirname "$0")/.." && pwd)
for dir in "$here/fixtures" "$here/fixtures/local"; do
  [ -d "$dir/corpus" ] || continue
  ctx=$(mktemp -d)
  cp "$here/tools/jsoup/Main.java" "$here/tools/jsoup/Dockerfile" "$ctx/"
  cp -r "$dir/corpus" "$ctx/corpus"
  docker build -q -t blood-html-jsoup-tool "$ctx" >/dev/null
  rm -rf "$ctx"
  mkdir -p "$dir/expected"
  docker run --rm blood-html-jsoup-tool | while read -r name b64; do
    printf '%s' "$b64" | base64 -d > "$dir/expected/$name.txt"
  done
  echo "$dir: $(ls "$dir/expected" | wc -l) files"
done
