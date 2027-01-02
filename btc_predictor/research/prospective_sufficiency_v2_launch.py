"""POSTP1-003R3 stage 1b: the governance process's launch (GD-2).

Run as ``python -I -S -B <root>/btc_predictor/research/prospective_sufficiency_v2_launch.py <command>``,
the command one of ``verify``, ``parent`` or ``acceptance <tier>``. It follows R1's launcher step for step (RR9, Q55),
under its own name, so that R1's launcher and verifier stay unchanged:

1. The bytecode cache is disabled as the very first statement, and only the standard library is
   imported until ``pin()`` has set ``decimal.DefaultContext`` and the current context to R1's
   frozen parameters, with no first-party module loaded.
2. R1's verifier is then loaded by its own file, under its own name, and the governance verifier
   the same way; both import only the standard library. The governance import guard is installed
   first on the meta path, once the runtime matches the frozen one.
3. ``verify_environment`` holds the process to its launch and returns the manifest.

Command ``verify`` prints the environment manifest as one JSON line and exits 0. Command ``parent``
also has R1's own launcher restore the committed R1 namespace in its own isolated process, from an
empty working directory, and holds it to the governance's anchored corpus hash; then it checks the
environment again and prints one JSON line. A refusal prints ``{"refused": reason, "detail": ...}``
and exits 2.
"""

import sys

NO_BYTECODE = "/dev/null/prospective-sufficiency-v2-no-bytecode"  # a directory that cannot exist
if __name__ == "__main__":
    sys.pycache_prefix = NO_BYTECODE

import builtins  # noqa: E402 - after the bytecode setting, deliberately
import contextlib  # noqa: E402
import decimal  # noqa: E402
import io  # noqa: E402
import importlib.util  # noqa: E402
import json  # noqa: E402
import os  # noqa: E402
from pathlib import Path  # noqa: E402

PACKAGE = "btc_predictor"
EXIT_REFUSED = 2
PIN_TOO_LATE = "DECIMAL_PIN_AFTER_OWNER_IMPORT"
SEALED_REPLAY_REFUSED = "SEALED_REPLAY_REFUSED"
GOVERNANCE = "btc_predictor.research.prospective_integration_evidence_sufficiency_v2"
# each command and its number of arguments: the verifier's LAUNCH_COMMANDS, restated because nothing
# first-party may load before the pin; check_launch refuses unless the two are equal
COMMANDS = {"acceptance": 1, "parent": 0, "verify": 0}
# R1's FROZEN_DECIMAL_CONTEXT, restated for the same reason; check_launch refuses unless equal
FROZEN_DECIMAL_CONTEXT = {
    "Emax": 999999,
    "Emin": -999999,
    "capitals": 1,
    "clamp": 0,
    "flags": (),
    "prec": 28,
    "rounding": "ROUND_HALF_EVEN",
    "traps": ("DivisionByZero", "InvalidOperation", "Overflow"),
}

PIN_RECORD = None


class LaunchRefused(RuntimeError):
    """The pin came after a first-party import."""


def _first_party_loaded():
    return sorted(name for name in sys.modules if name == PACKAGE or name.startswith(PACKAGE + "."))


def pin():
    """Pin the Decimal default and the current context before any first-party import."""

    global PIN_RECORD
    loaded = _first_party_loaded()
    if loaded:
        raise LaunchRefused(f"first-party modules were imported before the Decimal pin: {loaded[:5]}")
    frozen = FROZEN_DECIMAL_CONTEXT
    traps = [getattr(decimal, name) for name in frozen["traps"]]
    default = decimal.DefaultContext
    default.prec = frozen["prec"]
    default.rounding = frozen["rounding"]
    default.Emin = frozen["Emin"]
    default.Emax = frozen["Emax"]
    default.capitals = frozen["capitals"]
    default.clamp = frozen["clamp"]
    default.clear_flags()
    default.clear_traps()
    for trap in traps:
        default.traps[trap] = True
    decimal.setcontext(
        decimal.Context(
            prec=frozen["prec"],
            rounding=frozen["rounding"],
            Emin=frozen["Emin"],
            Emax=frozen["Emax"],
            capitals=frozen["capitals"],
            clamp=frozen["clamp"],
            flags=[],
            traps=traps,
        )
    )
    PIN_RECORD = {"first_party_loaded": loaded}
    return PIN_RECORD


def _load_by_file(name, path):
    spec = importlib.util.spec_from_file_location(name, path)
    module = importlib.util.module_from_spec(spec)
    sys.modules[name] = module
    spec.loader.exec_module(module)
    return module


UNLISTED_REFUSAL = "UNLISTED_REFUSAL"
UNLISTED_FAILURE = "UNLISTED_FAILURE"


def _failure_code(failure, G, V, D):
    """S2A-R1-4: a failure's code from a closed vocabulary only: R1's refusal reasons and the verifier's
    own, for the refusal classes that carry one; the governance's refusal class by its name; a built-in
    exception by its class's name; anything else a fixed fallback. No message or value is ever read."""

    reasons = set(D.REFUSAL_REASONS) | {V.BINDING_REFUSED, V.MATERIAL_REFUSED, V.PARENT_REFUSED}
    if type(failure) in (D.DriftRefused, V.MaterialRefused, V.ParentRefused):
        reason = getattr(failure, "reason", None)
        return reason if type(reason) is str and reason in reasons else UNLISTED_REFUSAL
    if type(failure) is G.SufficiencyGovernanceV2Refused:
        return "SufficiencyGovernanceV2Refused"
    kind = type(failure)
    if getattr(builtins, kind.__name__, None) is kind:  # exactly the interpreter's own exception class
        return kind.__name__
    return UNLISTED_FAILURE


def _sealed_acceptance(G, V, D, tier, manifest):
    """Stage 2a (S2A-4): the sealed synthetic acceptance replay of one of R1's tiers. Everything from the
    replay on, the post-replay checks and the response's own check and serialization included, runs
    inside one boundary: stdout and stderr are taken into sinks that are never printed, and any failure
    whatever, R1's BaseException refusals included, prints only a fixed code with its fixed reason or
    the failure's kind, never a message, a value or a traceback (G3, G7, GD-4). Only the checked
    closed response leaves the process."""

    sys.stdout.flush()
    sys.stderr.flush()
    # the process's own descriptors 1 and 2 go to the null device for the whole boundary, so even a
    # write below Python's streams reaches neither; they are restored before anything is printed
    held = (os.dup(1), os.dup(2))
    null = os.open(os.devnull, os.O_WRONLY)
    text = failure_kind = None
    try:
        os.dup2(null, 1)
        os.dup2(null, 2)
        try:
            with contextlib.redirect_stdout(io.StringIO()), contextlib.redirect_stderr(io.StringIO()):
                replay = G.sealed_acceptance_replay(tier)
                V.recheck_environment()  # after the replay
                response = G.check_sealed_response({"command": "acceptance", "manifest_sha256": manifest["manifest_sha256"], **replay},
                                               tier=tier, manifest_sha256=manifest["manifest_sha256"])
                text = json.dumps(response, sort_keys=True)
        except BaseException as failure:  # noqa: BLE001 - the seal covers every failure, by design
            failure_kind = _failure_code(failure, G, V, D)
    finally:
        sys.stdout.flush()
        sys.stderr.flush()
        os.dup2(held[0], 1)
        os.dup2(held[1], 2)
        for descriptor in (*held, null):
            os.close(descriptor)
    if failure_kind is not None or text is None:
        print(json.dumps({"detail": failure_kind or "NO_RESPONSE", "refused": SEALED_REPLAY_REFUSED}, sort_keys=True))
        return EXIT_REFUSED
    print(text)
    return 0


def main(argv):
    try:
        pin()
    except LaunchRefused as refusal:
        print(json.dumps({"detail": str(refusal), "refused": PIN_TOO_LATE}, sort_keys=True))
        return EXIT_REFUSED
    here = Path(__file__).resolve()
    script_directory = here.parent
    # as R1's launcher: the script's own directory is never an import root; the interpreter's own
    # entries first, then the tree's root, then the venv's site-packages, with no .pth file processed
    sys.path[:] = [entry for entry in sys.path if Path(entry or ".").resolve() != script_directory]
    sys.path.append(str(here.parents[2]))
    venv = Path(sys.executable).parent.parent
    version = sys.implementation.cache_tag.removeprefix("cpython-")
    sys.path.append(str(venv / "lib" / f"python{version[0]}.{version[1:]}" / "site-packages"))
    D = _load_by_file("btc_predictor.research.prospective_r1_drift", here.parent / "prospective_r1_drift.py")
    V = _load_by_file("btc_predictor.research.prospective_sufficiency_v2_verify", here.parent / "prospective_sufficiency_v2_verify.py")

    command = list(argv)
    if not command or command[0] not in COMMANDS or len(command) != 1 + COMMANDS[command[0]]:
        detail = f"the command is one of {sorted(COMMANDS)} with exactly its arguments, not {command}"
        print(json.dumps({"detail": detail, "refused": D.LAUNCH_REQUIRED}, sort_keys=True))
        return EXIT_REFUSED
    try:
        V.install_import_guard()
        manifest = V.verify_environment()
        if command[0] == "verify":
            print(json.dumps(manifest, sort_keys=True))
            return 0
        G = sys.modules[GOVERNANCE]  # verify_environment imported it through the guard, from its bound file
        if command[0] == "acceptance":
            return _sealed_acceptance(G, V, D, command[1], manifest)
        parent = V.verify_parent(G.CERTIFIED_R1_CORPUS_SHA256, G.CERTIFIED_R1_NAMESPACE)
        V.recheck_environment()
    except (V.ParentRefused, V.MaterialRefused) as refusal:
        print(json.dumps({"detail": refusal.detail, "refused": refusal.reason}, sort_keys=True))
        return EXIT_REFUSED
    except D.DriftRefused as refusal:
        print(json.dumps({"detail": refusal.detail, "refused": refusal.reason}, sort_keys=True))
        return EXIT_REFUSED
    print(json.dumps({"command": command[0], "corpus_sha256": parent["corpus_sha256"],
                      "manifest_sha256": manifest["manifest_sha256"],
                      "parent_manifest_sha256": parent["manifest_sha256"]}, sort_keys=True))
    return 0


if __name__ == "__main__":
    sys.exit(main(sys.argv[1:]))
