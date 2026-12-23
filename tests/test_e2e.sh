#!/usr/bin/env bash
# Runs lab/test-e2e.sh against tests/fake_conjur.py: right key, wrong key, and a
# server that answers 403 instead of 404 for a hidden variable.
set -uo pipefail
cd "$(dirname "$0")/.." || exit 1

pass=0; fail=0
server_pid=""
stop() { [ -n "$server_pid" ] && kill "$server_pid" 2>/dev/null; wait "$server_pid" 2>/dev/null; server_pid=""; }
trap stop EXIT

start() {   # port key [hidden status]
  python3 tests/fake_conjur.py "$@" &
  server_pid=$!
  for _ in $(seq 1 50); do
    curl -s -o /dev/null "http://127.0.0.1:$1/" && return 0
    sleep 0.1
  done
  echo "fake server did not start"; exit 1
}

check() {   # name, expected exit, expected text, actual exit, output
  if [ "$2" = "$4" ] && grep -q -- "$3" <<<"$5"; then
    echo "ok   $1"; pass=$((pass + 1))
  else
    echo "FAIL $1 (exit $4, expected $2)"; printf "     %s\n" "$5"; fail=$((fail + 1))
  fi
}

start 18081 right-key
out="$(CONJUR_URL=http://127.0.0.1:18081 HOST_API_KEY=right-key lab/test-e2e.sh 2>&1)"; rc=$?
check "right key: secret read, hidden variable gives 404" 0 "hidden, not forbidden" "$rc" "$out"

out="$(CONJUR_URL=http://127.0.0.1:18081 HOST_API_KEY=wrong-key lab/test-e2e.sh 2>&1)"; rc=$?
check "wrong key: stops at authentication" 22 "401" "$rc" "$out"
if grep -q "right-key\|wrong-key" <<<"$out"; then echo "FAIL the API key is printed"; fail=$((fail + 1)); else echo "ok   the API key is never printed"; pass=$((pass + 1)); fi
stop

start 18082 right-key 403
out="$(CONJUR_URL=http://127.0.0.1:18082 HOST_API_KEY=right-key lab/test-e2e.sh 2>&1)"; rc=$?
check "403 for a hidden variable is reported as a failure" 1 "expected 404" "$rc" "$out"
stop

echo "$pass passed, $fail failed"
[ "$fail" -eq 0 ]
