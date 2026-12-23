#!/usr/bin/env bash
# End-to-end check as an application would do it: authenticate as the host
# lab-app/web01 with its API key, read a secret it may read, then ask for one
# it may not see.
#
#   CONJUR_URL=http://127.0.0.1:8080 CONJUR_ACCOUNT=myConjurAccount ./test-e2e.sh
#
# The API key is asked at a hidden prompt, or read from the HOST_API_KEY
# environment variable. It is never taken from the command line.
set -euo pipefail

CONJUR_URL="${CONJUR_URL:-http://127.0.0.1:8080}"
CONJUR_ACCOUNT="${CONJUR_ACCOUNT:-myConjurAccount}"
HOST_ID="${HOST_ID:-host/lab-app/web01}"
ALLOWED="${ALLOWED:-lab-app/db/password}"
HIDDEN="${HIDDEN:-lab-app/db/does-not-exist}"

urlencode() { printf '%s' "$1" | sed 's|/|%2F|g'; }

if [ -z "${HOST_API_KEY:-}" ]; then
  read -rsp "API key of ${HOST_ID}: " HOST_API_KEY
  echo
fi

token="$(curl -fsS -X POST --data-binary @- \
  "${CONJUR_URL}/authn/${CONJUR_ACCOUNT}/$(urlencode "$HOST_ID")/authenticate" \
  <<<"$HOST_API_KEY" | base64 | tr -d '\n')"
echo "ok: access token received (valid for a few minutes)"

status() {
  curl -s -o /dev/null -w '%{http_code}' \
    -H "Authorization: Token token=\"${token}\"" \
    "${CONJUR_URL}/secrets/${CONJUR_ACCOUNT}/variable/$(urlencode "$1")"
}

fail=0
got="$(status "$ALLOWED")"
if [ "$got" = "200" ]; then echo "ok: ${ALLOWED} -> 200"; else echo "FAIL: ${ALLOWED} -> ${got}, expected 200"; fail=1; fi

got="$(status "$HIDDEN")"
if [ "$got" = "404" ]; then echo "ok: ${HIDDEN} -> 404 (hidden, not forbidden)"; else echo "FAIL: ${HIDDEN} -> ${got}, expected 404"; fail=1; fi

exit "$fail"
