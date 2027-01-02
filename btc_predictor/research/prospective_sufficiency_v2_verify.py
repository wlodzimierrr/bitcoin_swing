"""POSTP1-003R3 stage 1b: the governance process's own verified launch (GD-2, GD-R1-1, GD-R2-3, GD-R3-2).

R1's verifier admits only R1's own launch: its launcher, its four commands and its closed
first-party set. The governance therefore has its own launcher and this verifier, which R1
never sees; R1's launcher and verifier stay unchanged. This file imports only the standard
library: the governance launcher loads it by its own file, after its Decimal pin and after it
has loaded R1's verifier the same way, so that nothing first-party runs before the guard below
stands first on the meta path.

It reuses R1's certified checks where they take only the tree's root (the bound files' digests
and drift, the closure census, the values, the Decimal default and owner contexts, the pins,
the runtime, the loaded tree), and states its own where R1's name R1's launch (the launch
command, the import guard, the process census), each under the same contract. The census has
three parts (GD-R2-3):

- **the module closure:** R1's closure and R1's modules, as R1's own census checks them, plus
  the governance module and this verifier; the governance module's first-party imports are
  enumerated mechanically from its source and must be exactly ``GOVERNANCE_IMPORTS``, and this
  file imports nothing first-party at all;
- **the standalone entry points:** the governance launcher, in its process, and R1's launcher,
  run in its own process for the parent restore; neither imports the other;
- **the material files:** R1's 132 bound files, by R1's own drift manifest, and the governance's
  three files, by their digests here; the carried V1 children are read as data by the
  governance module, each by its file digest.

After the replay, ``recheck_environment`` repeats every check R1 repeats (GD-R3-2): the launch
and guard, every bound file's digest, the Decimal default and owner contexts, the pins, the
runtime, the loaded tree and every loaded module's file. The values are verified once, at
launch, as R1 does.
"""

import ast
import dataclasses
import decimal
import hashlib
import importlib
import importlib.machinery
import json
import os
import shutil
import subprocess
import sys
import tempfile
import types
from pathlib import Path
from typing import Any

PACKAGE = "btc_predictor"
DRIFT_MODULE = "btc_predictor.research.prospective_r1_drift"
GOVERNANCE_MODULE = "btc_predictor.research.prospective_integration_evidence_sufficiency_v2"
VERIFIER_MODULE = "btc_predictor.research.prospective_sufficiency_v2_verify"
LAUNCHER_MODULE = "btc_predictor.research.prospective_sufficiency_v2_launch"
GOVERNANCE_MODULES = (GOVERNANCE_MODULE, VERIFIER_MODULE)
GOVERNANCE_FILES = (
    "btc_predictor/research/prospective_integration_evidence_sufficiency_v2.py",
    "btc_predictor/research/prospective_sufficiency_v2_launch.py",
    "btc_predictor/research/prospective_sufficiency_v2_verify.py",
)
# the governance module's first-party imports, as its source states them (mechanically checked)
GOVERNANCE_IMPORTS = (
    "btc_predictor",
    "btc_predictor.research",
    "btc_predictor.research.prospective_integration_corpus",
    "btc_predictor.research.prospective_r1_capture",
    "btc_predictor.research.prospective_r1_composition",
    "btc_predictor.research.prospective_r1_drift",
    "btc_predictor.research.prospective_r1_metrics",
    "btc_predictor.research.prospective_r1_reference",
)
LAUNCH_COMMANDS = {"parent": 0, "verify": 0}
NO_BYTECODE = "/dev/null/prospective-sufficiency-v2-no-bytecode"
MANIFEST_VERSION = "PROSPECTIVE_SUFFICIENCY_V2_ENVIRONMENT_MANIFEST_V1"
R1_LAUNCHER = "btc_predictor/research/prospective_r1_launch.py"
PARENT_RESTORE_TIMEOUT_SECONDS = 3000
PARENT_REFUSED = "PARENT_NOT_REPRODUCED"
# S1-1: the certified parent, anchored here as in the governance module (which must agree), so that
# R1's certified binding is verified before any R1 module is imported or R1's launcher is run
CERTIFIED_R1_CORPUS_SHA256 = "6ca0c63cf96edceca2a1e4f530e8bc43b6cecaa6bf33c22a97434f2b6be249fc"
CERTIFIED_R1_NAMESPACE = "prospective_evidence/prospective_integration_corpus_v2_r1"
BINDING_CHILD = "scientific_closure_binding"
BINDING_REFUSED = "R1_BINDING_NOT_REPRODUCED"
MATERIAL_REFUSED = "GOVERNANCE_MATERIAL_CHANGED"
# the data the governance reads, beyond its code: the V1 governance's 18 children, held to the
# governance module's frozen file digests, and the certified V1 and R1 children the semantic diff
# reads, each bound through its protocol
V1_GOVERNANCE_NAMESPACE = "prospective_evidence/prospective_integration_evidence_sufficiency_governance_v1"
V1_CORPUS_NAMESPACE = "prospective_evidence/prospective_integration_corpus_v1"
V1_CORPUS_FILES = ("decision_universe.json", "metric_evidence_contracts.json", "protocol_definition.json", "stage_b_evaluation_contract.json")
R1_NAMESPACE_FILES = ("metric_layer_contract.json", "protocol_definition.json", "scientific_closure_binding.json")

_GUARD = None
_VERIFIED = None  # the launch snapshot (S1-2): what verify_environment verified, compared by every recheck


class MaterialRefused(Exception):
    """A bound material of the governance process is not what was certified or verified at launch."""

    def __init__(self, reason: str, detail: str) -> None:
        super().__init__(detail)
        self.reason = reason
        self.detail = detail


class ParentRefused(Exception):
    """R1's own restore of the committed namespace did not reproduce the anchored corpus hash."""

    def __init__(self, detail: str) -> None:
        super().__init__(detail)
        self.reason = PARENT_REFUSED
        self.detail = detail


def _drift():
    """R1's verifier, as the governance launcher loaded it by its own file."""

    drift = sys.modules.get(DRIFT_MODULE)
    expected = (Path(__file__).resolve().parent / "prospective_r1_drift.py").resolve()
    if drift is None or Path(getattr(drift, "__file__", "") or "").resolve() != expected:
        raise RuntimeError("R1's verifier is not loaded from its bound file")
    return drift


def package_root() -> Path:
    return Path(__file__).resolve().parents[2]


def _refused(reason: str, detail: str) -> Exception:
    return _drift().DriftRefused(reason, detail)


# ---------------------------------------------------------------------------
# The launch
# ---------------------------------------------------------------------------


def _launched_directly(argv: Any, launcher: Path) -> bool:
    """The command line runs the launcher file itself, isolated and without site, importing nothing first."""

    arguments = list(argv)[1:]
    position = next((index for index, argument in enumerate(arguments) if not argument.startswith("-")), None)
    if position is None or position + 1 >= len(arguments):
        return False
    command, rest = arguments[position + 1], arguments[position + 2:]
    if Path(arguments[position]).resolve() != launcher or command not in LAUNCH_COMMANDS or len(rest) != LAUNCH_COMMANDS[command]:
        return False
    letters: set[str] = set()
    for option in arguments[:position]:
        if not option.startswith("-") or option.startswith("--") or len(option) < 2:
            return False
        letters.update(option[1:])
    return letters <= frozenset("BIS") and frozenset("IS") <= letters


def check_launch(root: Path | None = None) -> None:
    """The process was started by the governance launcher, which pinned before any first-party import."""

    drift = _drift()
    root = root or package_root()
    main = sys.modules.get("__main__")
    expected = (root / "btc_predictor" / "research" / "prospective_sufficiency_v2_launch.py").resolve()
    file = getattr(main, "__file__", None)
    if not file or Path(file).resolve() != expected:
        raise _refused(drift.LAUNCH_REQUIRED, "the process was not started by the governance launcher")
    if not _launched_directly(sys.orig_argv, expected) or sys.flags.isolated != 1 or sys.flags.no_site != 1:
        raise _refused(drift.LAUNCH_REQUIRED, "the launch is not the isolated governance launcher itself (python -I -S <launcher> <command>)")
    if LAUNCHER_MODULE in sys.modules or drift.LAUNCHER_MODULE in sys.modules:
        raise _refused(drift.LAUNCH_REQUIRED, "a launcher was imported under its module name")
    if getattr(main, "COMMANDS", None) != LAUNCH_COMMANDS:
        raise _refused(drift.LAUNCH_REQUIRED, "the launcher's commands are not the verifier's")
    if getattr(main, "FROZEN_DECIMAL_CONTEXT", None) != drift.FROZEN_DECIMAL_CONTEXT:
        raise _refused(drift.LAUNCH_REQUIRED, "the launcher pins other Decimal parameters than R1's frozen ones")
    record = getattr(main, "PIN_RECORD", None)
    if not isinstance(record, dict) or record.get("first_party_loaded") != []:
        raise _refused(drift.DECIMAL_PIN_TOO_LATE, "the launcher's pin did not precede every first-party import")
    if sys.pycache_prefix != NO_BYTECODE or getattr(main, "NO_BYTECODE", None) != NO_BYTECODE:
        raise _refused(drift.LAUNCH_REQUIRED, "the launch reads bytecode caches; it must compile every module from source")
    for variable in drift.STARTUP_HOOK_ENVIRONMENT:
        if variable in os.environ:
            raise _refused(drift.LAUNCH_REQUIRED, f"{variable} is set, which a bound startup hook reads before the launcher")


# ---------------------------------------------------------------------------
# The import guard
# ---------------------------------------------------------------------------


def first_party_modules() -> frozenset[str]:
    """Every first-party module the governance process may load: R1's closure and modules, R1's
    launcher excepted, and the governance's own two modules."""

    drift = _drift()
    return frozenset((set(drift.CLOSURE_MODULES) | set(drift.R1_MODULES) | set(GOVERNANCE_MODULES)) - {drift.LAUNCHER_MODULE})


def _admit(fullname: str, spec: Any, *, root: Path, verified: frozenset) -> None:
    drift = _drift()
    if drift._first_party(fullname):
        origin = getattr(spec, "origin", None)
        location = Path(origin).resolve() if getattr(spec, "has_location", False) and isinstance(origin, str) else None
        path = drift._resolve(root, fullname) if fullname in first_party_modules() else None
        if path is None or location != (root / path).resolve():
            raise _refused(drift.UNBOUND_MODULE, f"the import of {fullname} is refused: a first-party module outside the governance's bound files")
        return
    drift._admit_spec(fullname, spec, root=root, verified=verified)  # R1's rules for everything else


@dataclasses.dataclass(frozen=True, slots=True)
class GovernanceImportGuard:
    """R1's guard's contract, over the governance's first-party set: an import is admitted only from
    a bound file, before any of its code runs; frozen and slotted, held by ``check_guard``."""

    root: Path
    verified: frozenset

    def find_spec(self, fullname: str, path: Any = None, target: Any = None) -> Any:
        spec = None
        for finder in list(sys.meta_path):
            if finder is self or not hasattr(finder, "find_spec"):
                continue
            spec = finder.find_spec(fullname, path, target)
            if spec is not None:
                break
        if spec is None:
            return None
        _admit(fullname, spec, root=self.root, verified=self.verified)
        return spec


_FIND_SPEC = vars(GovernanceImportGuard)["find_spec"]


def check_guard(verified: frozenset | None = None) -> None:
    drift = _drift()
    guard = _GUARD
    if guard is None or not sys.meta_path or sys.meta_path[0] is not guard or type(guard) is not GovernanceImportGuard:
        raise _refused(drift.LAUNCH_REQUIRED, "the governance import guard is not the first finder on the meta path")
    if vars(GovernanceImportGuard).get("find_spec") is not _FIND_SPEC:
        raise _refused(drift.LAUNCH_REQUIRED, "the governance import guard's method was replaced")
    if guard.root != package_root().resolve():
        raise _refused(drift.LAUNCH_REQUIRED, "the governance import guard admits another tree than this one")
    if verified is not None and guard.verified != verified:
        raise _refused(drift.LAUNCH_REQUIRED, "the governance import guard admits another set of files than the bound one")


def install_import_guard(root: Path | None = None) -> None:
    global _GUARD
    drift = _drift()
    if _GUARD is not None:
        raise _refused(drift.LAUNCH_REQUIRED, "the governance import guard is already installed")
    check_launch(root)
    runtime, verified = drift._runtime_state()
    drift._check_runtime(runtime)  # admission rests on the frozen runtime, compared before anything is admitted
    _GUARD = GovernanceImportGuard(root=(root or package_root()).resolve(), verified=verified)
    sys.meta_path.insert(0, _GUARD)


# ---------------------------------------------------------------------------
# The census
# ---------------------------------------------------------------------------


def governance_imports(root: Path | None = None) -> tuple[str, ...]:
    """The governance module's first-party imports, read from its source by R1's own scanner, which
    refuses any import it cannot see; and none at all from this verifier."""

    drift = _drift()
    root = root or package_root()
    path, tree = drift._parse(root, GOVERNANCE_MODULE)
    found = tuple(sorted(drift._first_party_imports(root, GOVERNANCE_MODULE, path, tree)))
    own_path, own_tree = drift._parse(root, VERIFIER_MODULE)
    for node in ast.walk(own_tree):
        names = [alias.name for alias in node.names] if isinstance(node, ast.Import) else (
            [node.module or ""] if isinstance(node, ast.ImportFrom) else []
        )
        if any(drift._first_party(name) or (isinstance(node, ast.ImportFrom) and node.level) for name in names):
            raise _refused(drift.UNBOUND_MODULE, "the governance verifier imports a first-party module")
    return found


def check_governance_imports(root: Path | None = None) -> tuple[str, ...]:
    drift = _drift()
    found = governance_imports(root)
    if found != GOVERNANCE_IMPORTS:
        raise _refused(drift.CLOSURE_CHANGED, f"the governance module imports {list(found)}, not {list(GOVERNANCE_IMPORTS)}")
    outside = sorted(set(found) - first_party_modules())
    if outside:
        raise _refused(drift.UNBOUND_MODULE, f"the governance module imports modules outside the bound set: {outside}")
    return found


def governance_files(root: Path | None = None) -> dict[str, str]:
    """The governance's three material files, by their digests; the freeze binds them (stage 3)."""

    root = root or package_root()
    files = {}
    for path in GOVERNANCE_FILES:
        try:
            files[path] = hashlib.sha256((root / path).read_bytes()).hexdigest()
        except OSError as exc:
            raise _refused(_drift().FILE_MISSING, f"{path} cannot be read: {type(exc).__name__}") from exc
    return files


def check_governance_loaded(root: Path | None = None) -> None:
    """Each governance module loaded from its own bound source, as R1's loaded-tree check holds R1's."""

    drift = _drift()
    root = root or package_root()
    for name in GOVERNANCE_MODULES:
        module = sys.modules.get(name)
        expected = (root / "btc_predictor" / "research" / f"{name.rsplit('.', 1)[-1]}.py").resolve()
        spec = getattr(module, "__spec__", None)
        origin = getattr(spec, "origin", None)
        if (
            module is None
            or not isinstance(origin, str)
            or Path(origin).resolve() != expected
            or Path(getattr(module, "__file__", "") or "").resolve() != expected
            or type(getattr(spec, "loader", None)) is not importlib.machinery.SourceFileLoader
        ):
            raise _refused(drift.MODULE_ORIGIN, f"{name} was not loaded from its bound source")


def check_process(*, verified: frozenset, root: Path | None = None) -> None:
    """R1's process census over the governance's first-party set: every loaded module from a bound file."""

    drift = _drift()
    root = root or package_root()
    allowed = first_party_modules()
    stdlib = drift._stdlib_directory()
    for name, module in sorted(dict(sys.modules).items(), key=lambda item: item[0]):
        if name == "__main__":
            continue  # the governance launcher itself (check_launch)
        if drift._first_party(name):
            if name not in allowed:
                raise _refused(drift.UNBOUND_MODULE, f"{name} is a first-party module outside the governance's bound set")
            continue
        location = drift._module_location(name, module)
        if location is None:
            if not drift._fileless_admitted(name, module, stdlib, verified):
                raise _refused(drift.UNBOUND_MODULE, f"{name} is loaded from no bound file")
            continue
        drift._check_location(name, location, stdlib, verified)


def _canonical(value: Any) -> bytes:
    return json.dumps(value, sort_keys=True, separators=(",", ":"), ensure_ascii=True, allow_nan=False).encode("ascii")


def _sha256(value: Any) -> str:
    return hashlib.sha256(_canonical(value)).hexdigest()


def _read_record(path: Path, what: str) -> dict:
    try:
        record = json.loads(path.read_bytes())
    except (OSError, ValueError) as exc:
        raise MaterialRefused(BINDING_REFUSED, f"{what} cannot be read: {type(exc).__name__}") from exc
    if type(record) is not dict or record.get("record_sha256") != _sha256({k: v for k, v in record.items() if k != "record_sha256"}):
        raise MaterialRefused(BINDING_REFUSED, f"{what} does not carry its own record digest")
    return record


def certified_binding(root: Path | None = None) -> dict:
    """S1-1: R1's certified scientific-closure binding, anchored through the certified parent hash: the
    committed protocol must be the anchored corpus, and the binding the child it binds."""

    root = root or package_root()
    base = root / CERTIFIED_R1_NAMESPACE
    protocol = _read_record(base / "protocol_definition.json", "the R1 protocol")
    if protocol["record_sha256"] != CERTIFIED_R1_CORPUS_SHA256:
        raise MaterialRefused(BINDING_REFUSED, f"the committed R1 protocol is {protocol['record_sha256']}, not the anchored corpus")
    binding = _read_record(base / f"{BINDING_CHILD}.json", "R1's scientific-closure binding")
    if _sha256(binding) != protocol.get("child_sha256", {}).get(BINDING_CHILD):
        raise MaterialRefused(BINDING_REFUSED, "R1's scientific-closure binding is not the child the certified protocol binds")
    return binding


def check_r1_binding(drift_manifest: dict, binding: dict) -> None:
    """Every one of R1's 132 files, R1's own 15 included, against the certified binding (S1-1)."""

    for key in ("baseline_commit", "bound_files", "drift_table_sha256", "r1_files"):
        if drift_manifest.get(key) != binding.get(key):
            found = sorted(path for path in set(drift_manifest.get(key) or {}) | set(binding.get(key) or {})
                           if (drift_manifest.get(key) or {}).get(path) != (binding.get(key) or {}).get(path)) if isinstance(binding.get(key), dict) else []
            raise MaterialRefused(BINDING_REFUSED, f"R1's {key} differs from its certified binding: {found[:5]}")


# the one runtime field that names where this checkout's interpreter lives, not what it is
RUNTIME_LOCATION_FIELDS = frozenset({"interpreter_path"})


def check_runtime_binding(runtime: dict, binding: dict) -> None:
    """The runtime R1 was certified under, every field but the interpreter's location (S1-1)."""

    certified = binding.get("runtime") or {}
    moved = sorted(key for key in set(runtime) | set(certified)
                   if key not in RUNTIME_LOCATION_FIELDS and json.loads(_canonical(runtime.get(key))) != certified.get(key))
    if moved:
        raise MaterialRefused(BINDING_REFUSED, f"the runtime differs from R1's certified runtime in {moved}")


def data_files(root: Path | None = None, v1_children: dict | None = None) -> dict[str, str]:
    """The data the governance reads, by their file digests (S1-2). The V1 governance's children are
    held to the governance module's own frozen digests when given."""

    root = root or package_root()
    paths = [f"{V1_GOVERNANCE_NAMESPACE}/{name}" for name in sorted(v1_children or {})]
    paths += [f"{V1_CORPUS_NAMESPACE}/{name}" for name in V1_CORPUS_FILES]
    paths += [f"{CERTIFIED_R1_NAMESPACE}/{name}" for name in R1_NAMESPACE_FILES]
    files = {}
    for path in paths:
        try:
            files[path] = hashlib.sha256((root / path).read_bytes()).hexdigest()
        except OSError as exc:
            raise MaterialRefused(MATERIAL_REFUSED, f"{path} cannot be read: {type(exc).__name__}") from exc
    for name, expected in (v1_children or {}).items():
        if files[f"{V1_GOVERNANCE_NAMESPACE}/{name}"] != expected:
            raise MaterialRefused(MATERIAL_REFUSED, f"the V1 child {name} is not the frozen file")
    return files


# the process's own state, set by the launch itself, and so no value of the module's source
_PROCESS_STATE = frozenset({"_GUARD", "_VERIFIED"})


def _value_form(value: Any, depth: int = 0) -> Any:
    """A constant's canonical form: JSON scalars, sequences, text-keyed mappings and sets; anything
    else has none and refuses, so no value escapes the comparison by being unrepresentable."""

    if depth > 32:
        raise MaterialRefused(MATERIAL_REFUSED, "a governance value nests too deeply")
    kind = type(value)
    if value is None or kind in (str, int, bool, float):
        return value
    if kind in (tuple, list):
        return [_value_form(item, depth + 1) for item in value]
    if kind is dict:
        if any(type(key) is not str for key in value):
            raise MaterialRefused(MATERIAL_REFUSED, "a governance mapping has a key that is not text")
        return {key: _value_form(item, depth + 1) for key, item in value.items()}
    if kind in (frozenset, set):
        return {"set": sorted(_canonical(_value_form(item, depth + 1)).decode() for item in value)}
    raise MaterialRefused(MATERIAL_REFUSED, f"a governance value of type {kind.__name__} has no canonical form")


def governance_values(root: Path | None = None) -> dict[str, str]:
    """Q54 extended to the governance's modules (S1-2): every module-level constant, and every function's
    defaults, by value. Code is bound by the files' digests; imported modules, classes and callables
    are their own modules' values; the process's own state is excluded by name."""

    values = {}
    for name in GOVERNANCE_MODULES:
        module = sys.modules.get(name)
        if module is None:
            raise MaterialRefused(MATERIAL_REFUSED, f"{name} is not loaded")
        form = {}
        for key, value in sorted(vars(module).items()):
            if key.startswith("__") or key in _PROCESS_STATE or type(value).__module__ == "__future__":
                continue
            if isinstance(value, (types.ModuleType, type)):
                continue
            if callable(value):
                target = getattr(value, "__wrapped__", value)
                if getattr(target, "__module__", None) != name:
                    continue
                form[key] = {"defaults": _value_form(list(getattr(target, "__defaults__", None) or ())),
                             "kwdefaults": _value_form(dict(getattr(target, "__kwdefaults__", None) or {}))}
                continue
            form[key] = _value_form(value)
        values[name] = hashlib.sha256(_canonical(form)).hexdigest()
    return values


def check_governance_pins_and_contexts(root: Path | None = None) -> None:
    """R1's pinning rule over the governance module's public callables, and no Decimal context of its
    own (S1-2); the verifier, like R1's, is outside the pinning rule."""

    drift = _drift()
    root = root or package_root()
    module = sys.modules.get(GOVERNANCE_MODULE)
    tree = drift._parse(root, GOVERNANCE_MODULE)[1]
    for node in tree.body:
        targets = []
        if isinstance(node, ast.FunctionDef) and drift._pinnable(node):
            targets.append((node.name, getattr(module, node.name, None)))
        elif isinstance(node, ast.ClassDef):
            owner = getattr(module, node.name, None)
            targets += [(f"{node.name}.{member.name}", vars(owner).get(member.name) if isinstance(owner, type) else None)
                        for member in node.body if isinstance(member, ast.FunctionDef) and drift._pinnable(member)]
        elif isinstance(node, ast.AsyncFunctionDef):
            raise _refused(drift.DECIMAL_UNPINNED, f"{GOVERNANCE_MODULE}.{node.name} is a coroutine, which no scope can pin")
        for name, target in targets:
            if getattr(target, "__r1_decimal_pinned__", False) is not True:
                raise _refused(drift.DECIMAL_UNPINNED, f"{GOVERNANCE_MODULE}.{name} does not run inside the frozen Decimal context")
    for name in GOVERNANCE_MODULES:
        held = [key for key, value in vars(sys.modules[name]).items() if isinstance(value, decimal.Context)]
        if held:
            raise _refused(drift.DECIMAL_UNPINNED, f"{name} holds a Decimal context of its own: {held}")


def verify_environment() -> dict[str, Any]:
    """In the launched governance process, verify everything and return the manifest, in R1's order:
    the launch and its guard; R1's certified binding, and all 132 of R1's files against it, before any
    of them runs (S1-1); the governance's files and imports; the closure imported and its values
    against the binding; R1 and the governance imported; the governance's anchor and data; the Decimal
    default, the owner contexts and the pins, the governance's included; the runtime; the loaded tree;
    every loaded module's file; and the guard again. The manifest is kept as the launch snapshot."""

    global _VERIFIED
    drift = _drift()
    root = package_root()
    check_launch(root)
    check_guard()
    binding = certified_binding(root)
    drift_manifest = drift.drift_manifest(root)
    check_r1_binding(drift_manifest, binding)
    files = governance_files(root)
    imports = check_governance_imports(root)
    for name in drift.CLOSURE_MODULES:
        importlib.import_module(name)
    values = drift.check_values(root)  # before any R1 or governance module is imported or invokes an owner
    if values != binding["values_sha256_verified_at_launch"]:
        raise MaterialRefused(BINDING_REFUSED, "the closure's values differ from those R1's certified binding records")
    for name in drift.R1_MODULES:
        if name != drift.LAUNCHER_MODULE:
            importlib.import_module(name)
    governance = importlib.import_module(GOVERNANCE_MODULE)
    if (governance.CERTIFIED_R1_CORPUS_SHA256, governance.CERTIFIED_R1_NAMESPACE) != (CERTIFIED_R1_CORPUS_SHA256, CERTIFIED_R1_NAMESPACE):
        raise MaterialRefused(BINDING_REFUSED, "the governance module anchors another parent than its verifier")
    data = data_files(root, dict(governance.V1_CHILD_FILE_SHA256))
    drift.check_decimal()
    drift.check_module_contexts()
    drift.check_pins(root)
    check_governance_pins_and_contexts(root)
    runtime, verified = drift._runtime_state()
    drift._check_runtime(runtime)
    check_runtime_binding(runtime, binding)
    drift.check_loaded_tree(root)
    check_governance_loaded(root)
    check_process(verified=verified, root=root)
    check_guard(verified)
    manifest = {
        "certified_binding_sha256": _sha256(binding),
        "data_files": data,
        "drift": drift_manifest,
        "governance_files": files,
        "governance_imports": list(imports),
        "governance_values": governance_values(root),
        "runtime": runtime,
        "schema_version": MANIFEST_VERSION,
        "values": values,
    }
    manifest = {**manifest, "manifest_sha256": _sha256(manifest)}
    _VERIFIED = json.loads(_canonical(manifest))
    return manifest


def _snapshot() -> dict:
    if _VERIFIED is None:
        raise _refused(_drift().LAUNCH_REQUIRED, "the environment was not verified in this process")
    return _VERIFIED


def _same_as_launch(key: str, found: Any) -> None:
    if json.loads(_canonical(found)) != _snapshot()[key]:
        raise MaterialRefused(MATERIAL_REFUSED, f"the {key} differ from what the launch verified")


def recheck_environment() -> None:
    """After construction and after replay (GD-R3-2, S1-2): every check R1 repeats, over the
    governance's whole closure, each compared with the launch snapshot and R1's certified binding;
    R1's closure values stay as verified at launch, as in R1, and the governance's own are compared."""

    drift = _drift()
    root = package_root()
    check_launch(root)
    check_guard()
    _snapshot()
    binding = certified_binding(root)
    drift_manifest = drift.drift_manifest(root)
    check_r1_binding(drift_manifest, binding)
    _same_as_launch("drift", drift_manifest)
    _same_as_launch("governance_files", governance_files(root))
    _same_as_launch("governance_imports", list(check_governance_imports(root)))
    governance = sys.modules[GOVERNANCE_MODULE]
    _same_as_launch("data_files", data_files(root, dict(governance.V1_CHILD_FILE_SHA256)))
    _same_as_launch("governance_values", governance_values(root))
    drift.check_decimal()
    drift.check_module_contexts()
    drift.check_pins(root)
    check_governance_pins_and_contexts(root)
    runtime, verified = drift._runtime_state()
    drift._check_runtime(runtime)
    _same_as_launch("runtime", runtime)
    drift.check_loaded_tree(root)
    check_governance_loaded(root)
    check_process(verified=verified, root=root)
    check_guard(verified)


# ---------------------------------------------------------------------------
# The parent, reproduced by R1's own launcher in its own process
# ---------------------------------------------------------------------------


PARENT_RESULT_FIELDS = frozenset({"command", "corpus_sha256", "manifest_sha256"})


def _is_digest(value: Any) -> bool:
    return isinstance(value, str) and len(value) == 64 and all(char in "0123456789abcdef" for char in value)


def parent_result(returncode: int, stdout: str, anchor: str) -> dict[str, Any]:
    """R1's restore prints exactly one JSON record: its command, the corpus hash and its environment
    manifest's digest (S1-7). It must have exited 0 with exactly that record and the anchored hash."""

    if returncode != 0:
        raise ParentRefused(f"R1's restore exited {returncode}: {stdout.strip()[-300:]}")
    lines = stdout.splitlines()
    if len(lines) != 1 or not lines[0].strip():
        raise ParentRefused(f"R1's restore did not print exactly one record ({len(lines)} lines)")
    try:
        result = json.loads(lines[0])
    except ValueError:
        raise ParentRefused(f"R1's restore printed no JSON record: {lines[0][:300]}") from None
    if type(result) is not dict or set(result) != PARENT_RESULT_FIELDS or result["command"] != "restore":
        raise ParentRefused(f"R1's restore printed another record than its restore result: {lines[0][:300]}")
    if not _is_digest(result["corpus_sha256"]) or not _is_digest(result["manifest_sha256"]):
        raise ParentRefused("R1's restore result carries a digest that is not a SHA-256")
    if result["corpus_sha256"] != anchor:
        raise ParentRefused(f"R1's restore reproduced {result['corpus_sha256']}, not the anchored {anchor}")
    return result


def verify_parent(anchor: str, namespace: str, root: Path | None = None) -> dict[str, Any]:
    """Launch R1's own restore of the committed R1 namespace, isolated, from an empty working
    directory, and hold it to the governance's anchored hash. R1's launcher runs unchanged."""

    root = root or package_root()
    if (anchor, namespace) != (CERTIFIED_R1_CORPUS_SHA256, CERTIFIED_R1_NAMESPACE):
        raise ParentRefused("the parent to restore is not the verifier's anchored one")
    # S1-1: the R1 launcher about to run, and the namespace it restores, against the certified binding
    binding = certified_binding(root)
    launcher = hashlib.sha256((root / R1_LAUNCHER).read_bytes()).hexdigest()
    if launcher != binding["r1_files"].get(R1_LAUNCHER):
        raise ParentRefused("R1's launcher is not the file R1's certified binding records")
    environment = {key: value for key, value in os.environ.items() if not key.startswith(("PYTHON", "COVERAGE"))}
    directory = Path(tempfile.mkdtemp(prefix="sufficiency-v2-parent-"))
    try:
        completed = subprocess.run(
            [sys.executable, "-I", "-S", "-B", str(root / R1_LAUNCHER), "restore", str(root / namespace)],
            cwd=directory, env=environment, capture_output=True, text=True, timeout=PARENT_RESTORE_TIMEOUT_SECONDS,
        )
        left = sorted(item.name for item in directory.iterdir())
    finally:
        shutil.rmtree(directory, ignore_errors=True)
    if left:
        raise ParentRefused(f"R1's restore wrote into its working directory: {left[:5]}")
    return parent_result(completed.returncode, completed.stdout, anchor)
