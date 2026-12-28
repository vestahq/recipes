#!/usr/bin/env bash
# ci/vesta.sh load BIN   BIN loads registry/ with no error (`vesta cookbook check` over an empty Cookbook)
# ci/vesta.sh allow BIN  prints BIN's default images.allow, one prefix per line, as `vesta doctor` reports it
# Both run BIN against a throwaway host.json in a temporary XDG home, never the caller's.
set -euo pipefail
mode=$1 bin=$(realpath "$2")
root=$(cd "$(dirname "$0")/.." && pwd)
home=$(mktemp -d)
trap 'rm -rf "$home"' EXIT
export XDG_CONFIG_HOME=$home/config XDG_DATA_HOME=$home/data XDG_STATE_HOME=$home/state
mkdir -p "$XDG_CONFIG_HOME/vesta"
git config --global user.name >/dev/null || export GIT_AUTHOR_NAME=ci GIT_AUTHOR_EMAIL=ci@localhost \
  GIT_COMMITTER_NAME=ci GIT_COMMITTER_EMAIL=ci@localhost
"$bin" cookbook init "$home/cookbook" >/dev/null
reg=$root/registry
[[ $mode == allow ]] && reg=$home/empty && mkdir -p "$reg" && echo '{"models":{}}' > "$reg/models.json" # the defaults alone
jq -n --arg cb "$home/cookbook" --arg reg "$reg" \
  '{name: "ci", cards: ["ci"], cookbook: $cb, registry: $reg, listen: ["127.0.0.1:7799"]}' \
  > "$XDG_CONFIG_HOME/vesta/host.json"
case $mode in
load)
  "$bin" --version 2>/dev/null || true
  "$bin" cookbook check ;;
allow)
  msg=$("$bin" doctor --json 2>/dev/null | jq -r '.. | objects | select(.check? == "images") | .message' || true)
  [[ $msg == *"(the default list)" ]] || { echo "vesta doctor did not report the default images.allow: $msg" >&2; exit 1; }
  msg=${msg#Registry recipes may run images from }
  msg=${msg% (the default list)}
  tr -d ' ' <<<"$msg" | tr ',' '\n' ;;
*) echo "usage: $0 load|allow BIN" >&2; exit 2 ;;
esac
