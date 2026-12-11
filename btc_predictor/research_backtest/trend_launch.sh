#!/bin/bash -p
# RBT-105's only supported launch of the freeze, verify-freeze and the holdout
# commands of the trend runner (EPIC Y V2; the owner's ruling on RBT-105's
# code review 1, frozen sources with the guard aside; RBT-105 reviews N1, S1,
# S2, T1 and review 5). It follows RBT-007's runner_launch.sh.
#
# The shell: started by this first line, bash runs privileged (-p). It reads
# no BASH_ENV or ENV file, imports no function from the environment, and
# ignores SHELLOPTS, BASHOPTS, CDPATH and GLOBIGNORE, so nothing the caller's
# environment names runs before this script. Its helpers come from bash's
# fixed standard path (command -p), never the inherited PATH. Started
# unprivileged (bash trend_launch.sh or sh trend_launch.sh), it refuses;
# bash -p trend_launch.sh is the same privileged start. Dynamic-loader
# variables such as LD_PRELOAD act on any program before its first line; no
# launcher can control them.
#
# The working directory (review 5): Python starts in a new, empty directory
# made for this launch. The editable install's hook entry on the import path
# is a relative name, so a directory of that name in the caller's working
# directory could otherwise supply btc_predictor itself before any of the
# runner's checks; here there is nothing to read. Give the store as an
# absolute path.
#
# Python starts isolated (-I: no PYTHON* variable, user site or current
# directory on its path), writing no bytecode (-B) and reading a new, empty
# private bytecode cache (-X pycache_prefix), so no cached bytecode runs, and
# with its site, so that the environment's editable install imports the
# package. Only the fixed PATH, two git variables leaving git only the
# repository's own configuration, LANG, LC_ALL and TMPDIR reach it. The runner
# then checks all of this itself before it reads anything
# (trend_runner.require_source_execution).
#
#   btc_predictor/research_backtest/trend_launch.sh freeze --store ~/backtest_evidence_v2_runs --plan-id rbt105_freeze_v1 --ticket RBT-105
#   btc_predictor/research_backtest/trend_launch.sh verify-freeze --store ~/backtest_evidence_v2_runs --plan-id rbt105_freeze_v1 --ticket RBT-105
#
# TREND_PYTHON names the interpreter; the default is this repository's .venv312.
case $- in
    *p*) ;;
    *)
        printf 'refused: start %s itself, so bash runs privileged (-p) from its first line\n' "$0" >&2
        exit 2
        ;;
esac
set -euo pipefail

repository="$(cd -- "$(command -p dirname -- "${BASH_SOURCE[0]}")/../.." && pwd -P)"
python="${TREND_PYTHON:-$repository/.venv312/bin/python}"
fixed_path="$(command -p getconf PATH)"
# review L1: the directories are made under an absolute TMPDIR, since the launch changes directory
temporary="${TMPDIR:-/tmp}"
case "$temporary" in
    /*) ;;
    *)
        printf 'refused: TMPDIR must be an absolute path, since the launch changes directory\n' >&2
        exit 2
        ;;
esac
# review L2: the cleanup is registered before either directory is made, and removes whichever exists
work=""
cache=""
trap 'command -p rm -rf -- ${work:+"$work"} ${cache:+"$cache"}' EXIT
work="$(command -p mktemp -d "$temporary/trend-work-XXXXXXXX")"
cache="$(command -p mktemp -d "$temporary/trend-pycache-XXXXXXXX")"

variables=("PATH=$fixed_path" "GIT_CONFIG_NOSYSTEM=1" "GIT_CONFIG_GLOBAL=/dev/null")
for name in LANG LC_ALL TMPDIR; do
    if [[ -n "${!name+set}" ]]; then
        variables+=("$name=${!name}")
    fi
done
cd -- "$work"
status=0
command -p env -i "${variables[@]}" "$python" -I -B -X "pycache_prefix=$cache" -m btc_predictor.research_backtest.trend_runner "$@" || status=$?
exit "$status"
