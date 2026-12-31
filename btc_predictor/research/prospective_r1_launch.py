"""POSTP1-001V2R1 stage 4b: the corpus process's launch (RR9, S4B-1, S4B-6); stage 5b's commands.

Run as ``python -I -S <root>/btc_predictor/research/prospective_r1_launch.py <command>``
(``-B`` may be added), the command one of ``verify``, ``build``, ``freeze <dir>`` or
``restore <dir>``. Isolated mode ignores every ``PYTHON*`` variable and the script's own
directory; ``-S`` runs no site module, so no startup hook, ``.pth`` file or customizer runs:
before this file, only the interpreter's own modules run.

RR9 has the corpus process set ``decimal.DefaultContext`` to the frozen default before
any owner is imported. Importing any module of the package runs the package's own
``__init__``, which imports owners, so the pin cannot live inside an imported module.
This file is run as the main script instead, and imports only the standard library
until it has pinned:

1. ``pin()`` sets ``decimal.DefaultContext`` and the current context to the frozen
   parameters, and records that no first-party module was loaded when it did. A pin
   with any first-party module already loaded refuses.
2. Only then is the verifier loaded, by its own file (it imports only the standard library),
   and its import guard installed first on ``sys.meta_path``, once the runtime matches the
   frozen one: every later import, the package roots' included, is admitted only from a bound
   file.
3. ``verify_environment`` holds the process to its launch. ``__main__`` must be this
   file, its pin record must show nothing first-party loaded at the pin, and the
   parameters here must equal the verifier's frozen ones. Every loaded module must then
   come from a bound file.

Command ``verify`` prints the environment manifest as one JSON line and exits 0. The stage-5b
commands each verify the environment first, then run the census again after construction and
after replay (``recheck_environment``):
- ``build`` builds the corpus and prints its hash;
- ``freeze <dir>`` builds it, writes the namespace into the new directory ``<dir>``, restores
  it from there and prints its hash;
- ``restore <dir>`` restores the namespace in ``<dir>``, replaying its persisted acceptance
  graph, and prints its hash.

Each prints one JSON line and exits 0. A refusal prints ``{"refused": reason, "detail": ...}``
and exits 2.
"""

import sys

NO_BYTECODE = "/dev/null/prospective-r1-no-bytecode"  # a directory that cannot exist
# the very first statement (Q55, NR2-3): in the launched process, every module imported from
# here on, the launcher's own standard-library imports included, compiles from its source and
# never from a bytecode cache; imported as a module elsewhere, the launcher changes nothing
if __name__ == "__main__":
    sys.pycache_prefix = NO_BYTECODE

import decimal  # noqa: E402 - after the bytecode setting, deliberately
import importlib.util  # noqa: E402
import json  # noqa: E402
from pathlib import Path  # noqa: E402

PACKAGE = "btc_predictor"
EXIT_REFUSED = 2
PIN_TOO_LATE = "DECIMAL_PIN_AFTER_OWNER_IMPORT"  # the verifier's DECIMAL_PIN_TOO_LATE, restated likewise
PARENT = "btc_predictor.research.prospective_integration_corpus_v2_r1"
CORPUS_REFUSED = "CORPUS_REFUSED"
# each command and the number of arguments it takes: the verifier's LAUNCH_COMMANDS, restated because
# nothing first-party may load before the pin; check_launch refuses unless the two are equal
COMMANDS = {"build": 0, "freeze": 1, "restore": 1, "verify": 0}

# the verifier's FROZEN_DECIMAL_CONTEXT, restated because nothing first-party may load
# before the pin; verify_environment refuses unless the two are equal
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


def main(argv):
    try:
        pin()
    except LaunchRefused as refusal:
        print(json.dumps({"detail": str(refusal), "refused": PIN_TOO_LATE}, sort_keys=True))
        return EXIT_REFUSED
    here = Path(__file__).resolve()
    script_directory = here.parent
    # the script's own directory is never an import root; the tree's root is the first
    # the interpreter's own entries first, so no file in the tree can stand for a standard-library
    # module, then the tree's root, then the venv's site-packages
    sys.path[:] = [entry for entry in sys.path if Path(entry or ".").resolve() != script_directory]
    sys.path.append(str(here.parents[2]))
    # -S ran no site module, so the venv's own site-packages is added here, after the pin, with no
    # .pth file processed; the venv's directory holds the interpreter's link and pyvenv.cfg
    venv = Path(sys.executable).parent.parent
    version = sys.implementation.cache_tag.removeprefix("cpython-")
    sys.path.append(str(venv / "lib" / f"python{version[0]}.{version[1:]}" / "site-packages"))
    # NR1-3: the verifier imports only the standard library, so it is loaded by its own file,
    # under its own name, before any package root runs; its guard then stands first on the meta
    # path before anything first-party or third-party is imported
    name = "btc_predictor.research.prospective_r1_drift"
    spec = importlib.util.spec_from_file_location(name, here.parent / "prospective_r1_drift.py")
    D = importlib.util.module_from_spec(spec)
    sys.modules[name] = D
    spec.loader.exec_module(D)

    command = list(argv)
    if not command or command[0] not in COMMANDS or len(command) != 1 + COMMANDS[command[0]]:
        # S5B-5: typed, as every other refusal of the launch is
        detail = f"the command is one of {sorted(COMMANDS)} with exactly its arguments, not {command}"
        print(json.dumps({"detail": detail, "refused": D.LAUNCH_REQUIRED}, sort_keys=True))
        return EXIT_REFUSED
    try:
        D.install_import_guard()  # every later import is admitted only from a bound file (N7: inside the handler)
        manifest = D.verify_environment()
        if command[0] == "verify":
            print(json.dumps(manifest, sort_keys=True))
            return 0
        P = sys.modules[PARENT]  # verify_environment imported it through the guard, from its bound file
        try:
            if command[0] == "freeze":
                try:  # S5B-R1-6: a path that cannot be examined is a typed refusal too
                    present = Path(command[1]).exists() or Path(command[1]).is_symlink()
                except OSError as exc:
                    raise P.CorpusRefused(f"the namespace {command[1]} cannot be examined: {type(exc).__name__}: {exc}") from exc
                if present:
                    raise P.CorpusRefused(f"the namespace {command[1]} exists already; a frozen namespace is never overwritten")
            if command[0] == "restore":
                corpus = P.restore_corpus(Path(command[1]))
                D.recheck_environment()  # after replay
            else:
                corpus = P.build_corpus()
                D.recheck_environment()  # after construction
                if command[0] == "freeze":
                    P.write_corpus(corpus, Path(command[1]))
                    restored = P.restore_corpus(Path(command[1]))
                    D.recheck_environment()  # after replay
                    if restored.corpus_sha256 != corpus.corpus_sha256:
                        raise P.CorpusRefused("the written namespace restores to another corpus")
        except P.CorpusRefused as refusal:
            print(json.dumps({"detail": str(refusal), "refused": CORPUS_REFUSED}, sort_keys=True))
            return EXIT_REFUSED
    except D.DriftRefused as refusal:
        print(json.dumps({"detail": refusal.detail, "refused": refusal.reason}, sort_keys=True))
        return EXIT_REFUSED
    print(json.dumps({"command": command[0], "corpus_sha256": corpus.corpus_sha256,
                      "manifest_sha256": manifest["manifest_sha256"]}, sort_keys=True))
    return 0


if __name__ == "__main__":
    sys.exit(main(sys.argv[1:]))
