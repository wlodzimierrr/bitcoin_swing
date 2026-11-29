#!/bin/bash -p
# RBT-007A's only supported launch (review F3; the owner's choice of 2026-11-27).
#
# A copy of RBT-007's reviewed launcher, runner_launch.sh, with only this
# header and the entry's last two lines changed: the same privileged bash, the
# same fixed path and Git configuration, and Python started isolated (-I),
# without site (-S), writing no bytecode (-B) and reading an empty private
# bytecode cache, so no startup file, project import or cached bytecode runs
# before the diagnosis's own checks. The diagnosis refuses any other start and
# checks its environment exactly as the runner does. Started unprivileged
# (bash diagnosis_launch.sh or sh diagnosis_launch.sh), it refuses.
#
#   btc_predictor/research_backtest/diagnosis_launch.sh --store <clone at f36ad14> --out <private dir> --workers N
#
# RBT007_PYTHON names the interpreter; the default is this repository's .venv312.
case $- in
    *p*) ;;
    *)
        printf 'refused: start %s itself, so bash runs privileged (-p) from its first line\n' "$0" >&2
        exit 2
        ;;
esac
set -euo pipefail

repository="$(cd -- "$(command -p dirname -- "${BASH_SOURCE[0]}")/../.." && pwd -P)"
python="${RBT007_PYTHON:-$repository/.venv312/bin/python}"
fixed_path="$(command -p getconf PATH)"
cache="$(command -p mktemp -d "${TMPDIR:-/tmp}/rbt007-pycache-XXXXXXXX")"
trap 'command -p rm -rf -- "$cache"' EXIT

entry='import sys
from pathlib import Path
repository = sys.argv.pop(1)
environment = Path(sys.executable).parent.parent
sys.path[:0] = [repository]
sys.path.append(str(environment / "lib" / f"python{sys.version_info[0]}.{sys.version_info[1]}" / "site-packages"))
from btc_predictor.research_backtest import diagnosis
raise SystemExit(diagnosis.main(sys.argv[1:]))
'

variables=("PATH=$fixed_path" "GIT_CONFIG_NOSYSTEM=1" "GIT_CONFIG_GLOBAL=/dev/null" "RBT007_FRESH_PYCACHE=$cache")
for name in LANG LC_ALL TMPDIR; do
    if [[ -n "${!name+set}" ]]; then
        variables+=("$name=${!name}")
    fi
done
cd -- "$repository"
status=0
command -p env -i "${variables[@]}" "$python" -I -S -B -X "pycache_prefix=$cache" -c "$entry" "$repository" "$@" || status=$?
exit "$status"
