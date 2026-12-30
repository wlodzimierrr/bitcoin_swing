"""POSTP1-001V2R1 stage 4b: the drift inventory, the runtime binding and Decimal pinning.

Sections:
A. the reference inventory (R2-7)
B. the closure (Q4, RR7)
C. the baseline, the drift table and the mutation controls (R2-7, RR7)
D. the loaded tree
E. the acceptance trace (R2-7)
F. Decimal (DR8, RR9)
G. the runtime (R3-7)
H. the manifest and the contract
"""

from __future__ import annotations

import ast
import contextlib
import decimal
import hashlib
import importlib
import importlib.machinery
import json
import os
import shutil
import subprocess
import sys
import textwrap
from decimal import Decimal
from pathlib import Path

import pytest

from btc_predictor.features import flow as flow_owner
from btc_predictor.research import prospective_integration_corpus as v1
from btc_predictor.research import prospective_r1_capture as C
from btc_predictor.research import prospective_r1_chronology as X
from btc_predictor.research import prospective_r1_drift as D
from btc_predictor.research import prospective_r1_etf as E
from btc_predictor.research import prospective_source_integrity as source_integrity
from btc_predictor.signals import trim as trim_owner
from btc_predictor.tests import test_prospective_r1_stage3 as T3S
from btc_predictor.tests import test_prospective_r1_stage4 as T4S

ROOT = D.package_root()
T2_NAMESPACE = "prospective_evidence/us_equity_market_closure_table_v2"


def _refused(reason: str, fn, *args, **kwargs) -> D.DriftRefused:
    with pytest.raises(D.DriftRefused) as info:
        fn(*args, **kwargs)
    assert info.value.reason == reason, info.value
    return info.value


def _sha256(data: bytes) -> str:
    return hashlib.sha256(data).hexdigest()


def _bound_tree(tmp_path: Path) -> Path:
    """A fresh root holding a copy of every bound file and every R1 module."""

    root = tmp_path / "root"
    for path in [*D.bound_paths(), *(D._resolve(ROOT, name) for name in D.R1_MODULES)]:
        target = root / path
        target.parent.mkdir(parents=True, exist_ok=True)
        shutil.copyfile(ROOT / path, target)
    return root


def _package_copy(tmp_path: Path) -> Path:
    """A whole importable copy of the package and T2's tables, without the tests."""

    root = tmp_path / "package"
    shutil.copytree(ROOT / "btc_predictor", root / "btc_predictor", ignore=shutil.ignore_patterns("tests", "__pycache__"))
    shutil.copytree(ROOT / T2_NAMESPACE, root / T2_NAMESPACE)
    return root


def _edit(root: Path, path: str, old: str, new: str) -> None:
    target = root / path
    text = target.read_text()
    assert text.count(old) == 1, (path, old)
    target.write_text(text.replace(old, new))


def _append(root: Path, path: str, text: str) -> None:
    target = root / path
    target.write_text(target.read_text() + "\n" + textwrap.dedent(text))


def _python(code: str, *, cwd: Path) -> subprocess.CompletedProcess[str]:
    """A fresh interpreter importing the package found from ``cwd``."""

    env = {key: value for key, value in os.environ.items() if not key.startswith(("PYTHON", "COVERAGE"))}
    return subprocess.run(
        [sys.executable, "-c", textwrap.dedent(code)], cwd=cwd, env=env, capture_output=True, text=True, timeout=600
    )


def _json_out(result: subprocess.CompletedProcess[str]):
    assert result.returncode == 0, result.stderr
    return json.loads(result.stdout.strip().splitlines()[-1])


LAUNCHER = "btc_predictor/research/prospective_r1_launch.py"


def _launch(root: Path, *, flags: tuple[str, ...] = ("-I", "-S"), env: dict[str, str] | None = None, before: str | None = None):
    """The corpus process's launch, ``verify``: its exit code and its last JSON line.

    ``before`` is code a wrapper runs before handing the process to the launcher.
    """

    clean = {key: value for key, value in os.environ.items() if not key.startswith(("PYTHON", "COVERAGE"))}
    clean.update(env or {})
    launcher = str(root / LAUNCHER)
    if before is None:
        command = [sys.executable, *flags, launcher, "verify"]
    else:
        program = textwrap.dedent(before) + f"\nimport runpy, sys\nsys.argv = ['launch', 'verify']\nrunpy.run_path({launcher!r}, run_name='__main__')\n"
        command = [sys.executable, *flags, "-c", program]
    result = subprocess.run(command, cwd=root, env=clean, capture_output=True, text=True, timeout=600)
    lines = result.stdout.strip().splitlines()
    assert lines, result.stderr
    return result.returncode, json.loads(lines[-1])


# --------------------------------------------------------------------------- #
# A. The reference inventory (R2-7)
# --------------------------------------------------------------------------- #


def test_the_scan_of_r1s_modules_finds_exactly_the_frozen_inventory() -> None:
    D.check_r1_modules()
    assert D.scan_references() == D.REFERENCE_INVENTORY
    D.check_inventory()
    assert sorted(D.REFERENCE_INVENTORY) == list(D.REFERENCE_INVENTORY)
    assert all(names == tuple(sorted(set(names))) for names in D.REFERENCE_INVENTORY.values())
    # the owners named in the design are inventory entry points
    assert "trim_rules_from_results" in D.REFERENCE_INVENTORY["btc_predictor.signals.trim"]
    assert "select_contiguous_cvd_window" in D.REFERENCE_INVENTORY["btc_predictor.research.prospective_integration_corpus"]
    assert "FIVE_DAY_ETF_FLOW_WINDOW_DAYS" in D.REFERENCE_INVENTORY["btc_predictor.features.flow"]
    assert "initial_position_size_for_trade" in D.REFERENCE_INVENTORY["btc_predictor.risk.sizing"]
    # no EPIC Y module, no test module and no R1 module is an owner
    assert not [module for module in D.REFERENCE_INVENTORY if module.startswith(("btc_predictor.research_backtest", "btc_predictor.tests", D.R1_PREFIX))]


def test_an_r1_module_added_or_removed_refuses(tmp_path: Path) -> None:
    root = _bound_tree(tmp_path)
    (root / "btc_predictor/research/prospective_r1_extra.py").write_text('"""An unlisted R1 module."""\n')
    _refused(D.R1_MODULE_SET_CHANGED, D.scan_references, root)
    (root / "btc_predictor/research/prospective_r1_extra.py").unlink()
    (root / "btc_predictor/research/prospective_r1_sql.py").unlink()
    _refused(D.R1_MODULE_SET_CHANGED, D.check_r1_modules, root)


UNSUPPORTED_FORMS = {
    "a plain import": ("import btc_predictor.features.flow\n", "a plain import of"),
    "a relative import": ("from . import prospective_r1_sql as _again\n", "a relative import"),
    "a star import": ("from btc_predictor.features.flow import *\n", "a star import from"),
    "an owner module passed as a value": ("_HELD = _flow\n", "used other than by attribute"),
    "an owner module read by getattr": ("def _probe():\n    return getattr(_flow, 'calculate_flow_score')\n", "used other than by attribute"),
    "an owner attribute written": ("def _probe():\n    _flow.FIVE_DAY_ETF_FLOW_WINDOW_DAYS = 6\n", "a write into imported state"),
    "an owner module reached through another R1 module": ("def _probe():\n    return C._v1.DECISION_DELAY\n", "a module reached through"),
    "dynamic code": ("def _probe():\n    return eval('1')\n", "used outside its frozen sites"),
    "a dynamic import outside the frozen site": ("import importlib\n\ndef _probe():\n    return importlib.import_module('btc_predictor.features.flow')\n", "used outside its frozen sites"),
    "a module looked up by name": ("import sys\n\ndef _probe():\n    return sys.modules['btc_predictor.features.flow']\n", "used outside its frozen sites"),
    # S4B-2: the import machinery under another name, and modules re-exported through R1
    "the import machinery from-imported under another name": ("from importlib import import_module as _load\n", "from-imported from the import machinery"),
    "importlib under an alias": ("import importlib as _machinery\n", "the import machinery imported as importlib under"),
    "sys under an alias": ("import sys as _system\n", "the import machinery imported as sys under"),
    "a name from-imported from sys": ("from sys import modules as _loaded\n", "from-imported from the import machinery"),
    "the import machinery passed as a value": ("import sys\n_HELD = sys\n", "the module sys used other than by its attributes"),
    "sys read by getattr": ("import sys\n\ndef _probe():\n    return getattr(sys, 'modules')\n", "the module sys used other than by its attributes"),
    "a frame read through sys": ("import sys\n\ndef _probe():\n    return sys._getframe(1).f_globals\n", "used outside its frozen sites"),
    "the namespace of sys": ("import sys\n\ndef _probe():\n    return sys.__dict__['modules']\n", "used outside its frozen sites"),
    "the builtins reached by name": ("def _probe():\n    return __builtins__\n", "the builtins reached by name"),
    "an owner module re-exported from another R1 module": ("from btc_predictor.research.prospective_r1_capture import _v1 as _again\n", "a module re-exported from"),
    "an R1 module passed as a value": ("_HELD = C\n", "used other than by attribute"),
    "a machinery module the sites never name": ("import runpy\n", "the import machinery imported as runpy"),
    # S4B-R1-3: dynamic builtins taken as values, and reflection
    "__import__ taken as a value": ("_load = __import__\n\ndef _probe():\n    return _load('btc_predictor.quant.arrays')\n", "__import__ used as a value"),
    "__import__ passed as an argument": ("def _probe(call=__import__):\n    return call('btc_predictor.quant.arrays')\n", "__import__ used as a value"),
    "an owner reached through a function's globals": ("def _probe():\n    return S.select_family.__globals__['_raw']\n", "used outside its frozen sites"),
    "getattr by a reflective name": ("def _probe():\n    return getattr(S.select_family, '__globals__')\n", "used outside its frozen sites"),
    "getattr by a computed name": ("def _probe(holder, name):\n    return getattr(holder, name)\n", "used outside its frozen sites"),
    "a pin bypassed through its wrapped function": ("def _probe():\n    return S.select_family.__wrapped__\n", "used outside its frozen sites"),
    "an attribute getter": ("import operator\n\ndef _probe(holder):\n    return operator.attrgetter('_raw')(holder)\n", "used outside its frozen sites"),
    # S4B-R1-1: R1 may not write a Decimal context
    "a context writer imported by name": ("from decimal import setcontext\n", "setcontext imported by name"),
    # each R1 module's own imports are frozen, and reflective modules are machinery
    # S4B-R2-2, S4B-R2-3: machinery through another R1 module, and setters
    "the import machinery through another R1 module": ("def _probe():\n    return D.importlib\n", "the import machinery reached as an attribute"),
    "a module another R1 module imports": ("def _probe():\n    return C.json.dumps({})\n", "a module reached through"),
    "a context field set by setattr": ("def _probe(context):\n    setattr(context, 'prec', 6)\n", "used outside its frozen sites"),
    "a field set through object": ("def _probe(context):\n    object.__setattr__(context, 'prec', 6)\n", "used outside its frozen sites"),
    "an object re-initialised": ("def _probe(context):\n    context.__init__(prec=6)\n", "used outside its frozen sites"),
    # writes into another module's state, at any depth
    "the verifier's guard replaced": ("def _probe():\n    D._GUARD = None\n", "a write into imported state"),
    "the verifier's guard's method replaced": ("def _probe():\n    D._GUARD.find_spec = None\n", "a write into imported state"),
    "an owner's state written deep": ("def _probe():\n    _flow.FIVE_DAY_ETF_FLOW_WINDOW_DAYS.real = 6\n", "a write into imported state"),
    "a standard-library module's state written": ("def _probe():\n    json.dumps = None\n", "a write into imported state"),
    "an item of another R1 module written": ("def _probe():\n    C.COMPANION_MODULES['x'] = 'y'\n", "a write into imported state"),
    # NS2-3: a write rooted at an object imported by name, from an owner or from the standard library
    "an owner's object imported by name written": (
        "from btc_predictor.config.strategy import DEFAULT_STRATEGY_CONFIG_PATH as _default\n\ndef _probe():\n    _default.anchor = None\n",
        "a write into imported state",
    ),
    "a standard-library class imported by name written": (
        "from fractions import Fraction\n\ndef _probe():\n    Fraction.limit_denominator = None\n", "a write into imported state",
    ),
    "a new standard-library import": ("import struct\n", "imports outside its frozen imports"),
    "a reflective module": ("import pickle\n", "the import machinery imported as pickle"),
    "a function made from code": ("from types import FunctionType\n", "from-imported from the import machinery"),
}


@pytest.mark.parametrize("form", sorted(UNSUPPORTED_FORMS))
def test_a_reference_the_scan_cannot_enumerate_refuses(tmp_path: Path, monkeypatch, form: str) -> None:
    source, reason = UNSUPPORTED_FORMS[form]
    root = _bound_tree(tmp_path)
    _append(root, "btc_predictor/research/prospective_r1_etf.py", source)
    if reason != "imports outside its frozen imports":
        # NS2-5: the module's new imports are admitted to its frozen imports, so only the rule this case
        # names can refuse, and the refusal must be that rule's
        module = "btc_predictor.research.prospective_r1_etf"
        monkeypatch.setitem(D.R1_IMPORTS, module, D.module_imports(D._parse(root, module)[1]))
    info = _refused(D.REFERENCE_FORM_UNSUPPORTED, D.scan_references, root)
    assert reason in info.detail


DECIMAL_WRITES = {
    "a context replaced": "def _probe():\n    decimal.setcontext(decimal.Context(prec=6))\n",
    "a context field written": "def _probe():\n    decimal.getcontext().prec = 6\n",
    "a flag written": "def _probe():\n    decimal.getcontext().flags[decimal.Inexact] = True\n",
    "a trap written": "def _probe():\n    decimal.getcontext().traps[decimal.Inexact] = True\n",
    "a local context": "def _probe():\n    with decimal.localcontext(prec=6):\n        return None\n",
    "a context field set by setattr": "def _probe():\n    setattr(decimal.getcontext(), 'prec', 6)\n",
}


@pytest.mark.parametrize("form", sorted(DECIMAL_WRITES))
def test_a_context_write_in_r1_outside_its_frozen_sites_refuses(tmp_path: Path, form: str) -> None:
    # N8: the verifier already imports decimal, so its frozen imports stay as they are and only
    # the write itself can refuse
    root = _bound_tree(tmp_path)
    assert "decimal" in D.R1_IMPORTS[D.VERIFIER_MODULE]
    _append(root, "btc_predictor/research/prospective_r1_drift.py", DECIMAL_WRITES[form])
    info = _refused(D.REFERENCE_FORM_UNSUPPORTED, D.scan_references, root)
    assert "frozen sites" in info.detail


def test_the_import_machinery_is_used_only_at_its_frozen_sites(tmp_path: Path) -> None:
    sites = D.DYNAMIC_SITES
    machinery = {module for (module, _), expressions in sites.items() if any(e.startswith(("importlib", "sys.")) for e in expressions)}
    assert machinery == {C.__name__, D.VERIFIER_MODULE, D.LAUNCHER_MODULE}
    # elsewhere R1's sites are attribute reads by computed name on its own records, frozen
    # records setting their own fields, and the chronology's isolated reads (Q45)
    elsewhere = {site: expressions for site, expressions in sites.items() if site[0] not in machinery}
    expressions = {expression for values in elsewhere.values() for expression in values}
    assert {e for e in expressions if not e.startswith("object.__setattr__(self, ")} == {
        "getattr(self, name)", "getattr(row, item.name)", "getattr(result.inputs, item.name)",
        "getattr(value, field.name)", "getattr(builder, member, None)", "object.__getattribute__(value, '__dict__')",
        "gc.get_referents(value)", "gc.get_referents(items)"}
    assert any(e.startswith("object.__setattr__(self, ") for e in expressions)
    assert sites[(C.__name__, "companion_adapter")] == ("importlib.import_module(module_name)",)
    assert [site for site, expressions in sites.items() if any("import_module" in e for e in expressions)] == [
        (C.__name__, "companion_adapter"), (D.VERIFIER_MODULE, "verify_environment")]
    # one more use inside a frozen site refuses: the site is frozen expression for expression
    root = _bound_tree(tmp_path)
    _edit(root, "btc_predictor/research/prospective_r1_drift.py", "    check_launch(root)\n",
          "    check_launch(root)\n    importlib.import_module(\"btc_predictor.quant.arrays\")\n")
    _refused(D.REFERENCE_FORM_UNSUPPORTED, D.scan_references, root)
    # so does a new use of a reflective module a module already imports
    root = _bound_tree(tmp_path / "inspect")
    _append(root, "btc_predictor/research/prospective_r1_drift.py", "def _probe():\n    return inspect.getmembers(decimal)\n")
    _refused(D.REFERENCE_FORM_UNSUPPORTED, D.scan_references, root)
    assert D.R1_IMPORTS == {name: D.module_imports(D._parse(ROOT, name)[1]) for name in D.R1_MODULES}


def test_the_census_companion_lookup_only_loads_r1_modules(monkeypatch) -> None:
    assert set(C.COMPANION_MODULES.values()) <= set(D.R1_MODULES)
    for name in D.R1_MODULES:  # the loaded-tree check follows R1's import, as in verify_environment
        importlib.import_module(name)
    D.check_loaded_tree()
    monkeypatch.setitem(C.COMPANION_MODULES, C.FAMILY_ETF, "btc_predictor.features.flow")
    _refused(D.REFERENCE_FORM_UNSUPPORTED, D.check_loaded_tree)


def test_a_new_owner_reference_or_a_dropped_one_changes_the_inventory(tmp_path: Path) -> None:
    root = _bound_tree(tmp_path)
    _append(root, "btc_predictor/research/prospective_r1_etf.py", "def _probe():\n    return _flow.a_name_r1_never_used\n")
    info = _refused(D.REFERENCE_INVENTORY_CHANGED, D.check_inventory, root)
    assert "a_name_r1_never_used" in info.detail
    root = _bound_tree(tmp_path / "again")
    _edit(root, "btc_predictor/research/prospective_r1_composition.py", "from btc_predictor.signals.trim import trim_rules_from_results\n", "")
    info = _refused(D.REFERENCE_INVENTORY_CHANGED, D.check_inventory, root)
    assert "trim_rules_from_results" in info.detail


# --------------------------------------------------------------------------- #
# B. The closure (Q4, RR7)
# --------------------------------------------------------------------------- #


def test_the_static_closure_is_the_frozen_closure_and_exactly_what_a_fresh_import_loads() -> None:
    assert D.static_closure() == D.CLOSURE_MODULES
    D.check_closure()
    loaded = _json_out(_python(
        """
        import importlib, json, sys
        from btc_predictor.research import prospective_r1_drift as D
        for name in D.R1_MODULES:
            importlib.import_module(name)
        print(json.dumps(sorted(m for m in sys.modules if m.startswith("btc_predictor") and m not in D.R1_MODULES)))
        """,
        cwd=ROOT,
    ))
    assert tuple(loaded) == D.CLOSURE_MODULES
    # mixed modules are taken whole, the V1 corpus and the raw table definitions among them
    assert {"btc_predictor.research.prospective_integration_corpus", "btc_predictor.db.raw", "btc_predictor.quant.arrays"} <= set(D.CLOSURE_MODULES)
    assert not set(D.CLOSURE_MODULES) & set(D.R1_MODULES)


def test_an_import_added_anywhere_in_the_closure_changes_it(tmp_path: Path) -> None:
    root = _bound_tree(tmp_path)
    (root / "btc_predictor/signals/extra.py").write_text('"""A module the closure never held."""\n')
    _append(root, "btc_predictor/signals/trim.py", "def _later():\n    from btc_predictor.signals import extra  # a function-level import counts\n    return extra\n")
    info = _refused(D.CLOSURE_CHANGED, D.check_closure, root)
    assert "btc_predictor.signals.extra" in info.detail


@pytest.mark.parametrize("line", [
    "_load = __import__\n",  # S4B-R1-3: taken as a value
    "import os\n\ndef _later():\n    return os.sys.modules['importlib']\n",  # S4B-R2-2
    "import sys\n",
    "def _later(holder):\n    return getattr(holder, 'import_module')\n",
    "from decimal import getcontext\n\ndef _later():\n    setattr(getcontext(), 'prec', 6)\n",  # S4B-R2-3
    "from decimal import setcontext as _install\n",
    "import builtins\n",
    "import decimal\n\ndef _later():\n    decimal.setcontext(decimal.Context(prec=6))\n",  # S4B-R1-1
    "import decimal\n\ndef _later():\n    decimal.getcontext().prec = 6\n",
    "import decimal\n\ndef _later():\n    decimal.getcontext().traps[decimal.Inexact] = True\n",
    "import decimal\n\ndef _later():\n    decimal.getcontext().flags[decimal.Inexact] = True\n",  # N5
    "import importlib\n",
    "from importlib import import_module\n",
    "import pkgutil\n",
    "def _later():\n    return __import__('btc_predictor.signals.extra')\n",
    "def _later():\n    return eval('1')\n",
])
def test_a_closure_module_importing_by_name_refuses_since_the_scan_could_not_see_it(tmp_path: Path, line: str) -> None:
    root = _bound_tree(tmp_path)
    _append(root, "btc_predictor/signals/trim.py", line)
    _refused(D.CLOSURE_CHANGED, D.static_closure, root)


def test_every_third_party_module_the_closure_or_r1_imports_is_a_bound_distributions() -> None:
    import importlib.metadata

    tops = set()
    for name in (*D.CLOSURE_MODULES, *D.R1_MODULES):
        for node in ast.walk(ast.parse((ROOT / D._resolve(ROOT, name)).read_bytes())):
            if isinstance(node, ast.Import):
                tops.update(alias.name.split(".")[0] for alias in node.names)
            elif isinstance(node, ast.ImportFrom) and node.level == 0 and node.module:
                tops.add(node.module.split(".")[0])
    third = {top for top in tops if top not in sys.stdlib_module_names and top != "btc_predictor"}
    owners = importlib.metadata.packages_distributions()
    assert third == {"alembic", "numpy", "scipy", "sqlalchemy"}
    assert {distribution for top in third for distribution in owners[top]} <= set(D.RUNTIME_DISTRIBUTIONS)


def test_an_import_of_a_missing_first_party_module_refuses(tmp_path: Path) -> None:
    root = _bound_tree(tmp_path)
    _append(root, "btc_predictor/signals/trim.py", "import btc_predictor.signals.never_written\n")
    _refused(D.FILE_MISSING, D.static_closure, root)


# --------------------------------------------------------------------------- #
# C. The baseline, the drift table and the mutation controls (R2-7, RR7)
# --------------------------------------------------------------------------- #


def _git(*args: str) -> subprocess.CompletedProcess[bytes]:
    return subprocess.run(["git", *args], cwd=ROOT, capture_output=True, timeout=120)


def test_the_baseline_digests_are_the_certified_trees_own() -> None:
    assert _git("rev-parse", "946e393").stdout.decode().strip() == D.BASELINE_COMMIT
    for path in D.bound_paths():
        shown = _git("show", f"{D.BASELINE_COMMIT}:{path}")
        if path in D.BASELINE_SHA256:
            assert shown.returncode == 0 and _sha256(shown.stdout) == D.BASELINE_SHA256[path], path
        else:
            assert shown.returncode != 0, f"{path} exists at the baseline but has no baseline digest"
    assert set(D.BASELINE_SHA256) <= set(D.bound_paths())


def test_the_drift_table_lists_exactly_the_differences_each_reviewed() -> None:
    current = {path: _sha256((ROOT / path).read_bytes()) for path in D.bound_paths()}
    differing = {path for path, sha256 in current.items() if D.BASELINE_SHA256.get(path) != sha256}
    assert differing == set(D.DRIFT_TABLE)
    for path, entry in D.DRIFT_TABLE.items():
        assert set(entry) == {"change", "classification", "reason", "sha256", "ticket"}
        assert entry["sha256"] == current[path]
        assert entry["change"] == (D.CHANGE_ADDED if path not in D.BASELINE_SHA256 else D.CHANGE_MODIFIED)
        assert entry["classification"] in (D.MATERIAL, D.NOT_MATERIAL) and entry["reason"] and entry["ticket"]
    material = {path for path, entry in D.DRIFT_TABLE.items() if entry["classification"] == D.MATERIAL}
    assert material == {"btc_predictor/research/us_equity_market_closures_v2.py", *(f"{T2_NAMESPACE}/{name}" for name in (
        "closure_table.json", "source_index.json", "us_equity_market_closure_table_v2_definition.json"))}
    assert {D.DRIFT_TABLE[path]["ticket"] for path in material} == {"POSTP1-001V2A-T2"}
    # every bound data file is one the closure reads: the configuration and T2's tables
    assert set(D.BOUND_FILES) == {"btc_predictor/config/strategy/default.toml", *(f"{T2_NAMESPACE}/{name}" for name in (
        "closure_table.json", "source_index.json", "us_equity_market_closure_table_v2_definition.json"))}


def test_the_drift_manifest_binds_every_bound_and_r1_file(tmp_path: Path) -> None:
    manifest = D.drift_manifest()
    assert manifest["baseline_commit"] == D.BASELINE_COMMIT
    assert manifest["bound_files"] == {path: _sha256((ROOT / path).read_bytes()) for path in D.bound_paths()}
    assert sorted(manifest["r1_files"]) == sorted(D._resolve(ROOT, name) for name in D.R1_MODULES)
    assert D.drift_manifest(_bound_tree(tmp_path)) == manifest  # a byte-identical tree elsewhere binds identically


MUTATIONS = {
    "a V1 selector": (
        "btc_predictor/research/prospective_integration_corpus.py",
        "    if current.minute or current.second or current.microsecond:\n",
        "    if current.second or current.microsecond:\n",
    ),
    "a transitive tolerance": ("btc_predictor/quant/arrays.py", "    absolute: float = 1e-12\n", "    absolute: float = 1e-9\n"),
    "the ETF lookback": ("btc_predictor/features/flow.py", "FIVE_DAY_ETF_FLOW_WINDOW_DAYS = 5\n", "FIVE_DAY_ETF_FLOW_WINDOW_DAYS = 6\n"),
    "the trim owner's crowding branch": (
        "btc_predictor/signals/trim.py",
        '    if values["crowding_active"] is True:\n',
        '    if values["crowding_active"] is not False:\n',
    ),
    "a configuration byte": ("btc_predictor/config/strategy/default.toml", "watch_min = 70\n", "watch_min = 71\n"),
    "a reviewed not-material file": (
        "btc_predictor/db/research.py",
        'RESEARCH_SCHEMA = "research"\n',
        'RESEARCH_SCHEMA = "research"  # moved\n',
    ),
    "T2's closure rows": (f"{T2_NAMESPACE}/closure_table.json", "{", "{ "),
}


@pytest.mark.parametrize("mutation", sorted(MUTATIONS))
def test_each_mutation_control_refuses_naming_its_file(tmp_path: Path, mutation: str) -> None:
    path, old, new = MUTATIONS[mutation]
    root = _bound_tree(tmp_path)
    D.drift_manifest(root)  # the unmutated copy passes
    target = root / path
    text = target.read_text()
    assert text.count(old) >= 1, (path, old)
    target.write_text(text.replace(old, new, 1))
    info = _refused(D.UNLISTED_DIFFERENCE, D.drift_manifest, root)
    assert path in info.detail


def test_a_missing_bound_file_refuses(tmp_path: Path) -> None:
    root = _bound_tree(tmp_path)
    (root / f"{T2_NAMESPACE}/source_index.json").unlink()
    _refused(D.FILE_MISSING, D.drift_manifest, root)


def test_the_etf_lookback_mutation_refuses_the_whole_binding_in_a_launched_process(tmp_path: Path) -> None:
    root = _package_copy(tmp_path)
    code, clean = _launch(root)
    assert code == 0 and "manifest_sha256" in clean  # the copy, launched from its own tree, binds
    assert set(clean["drift"]["r1_files"]) == {D._resolve(ROOT, name) for name in D.R1_MODULES}
    _edit(root, "btc_predictor/features/flow.py", "FIVE_DAY_ETF_FLOW_WINDOW_DAYS = 5\n", "FIVE_DAY_ETF_FLOW_WINDOW_DAYS = 6\n")
    code, mutated = _launch(root)
    assert code == 2 and mutated["refused"] == D.UNLISTED_DIFFERENCE and "btc_predictor/features/flow.py" in mutated["detail"]


# --------------------------------------------------------------------------- #
# D. The loaded tree
# --------------------------------------------------------------------------- #


def test_every_loaded_module_came_from_its_bound_file_and_every_entry_point_resolves_in_the_closure() -> None:
    D.check_loaded_tree()


def test_a_module_not_loaded_from_its_bound_source_refuses(monkeypatch) -> None:
    monkeypatch.setattr(trim_owner, "__file__", "/elsewhere/trim.py")
    _refused(D.MODULE_ORIGIN, D.check_loaded_tree)
    monkeypatch.undo()
    monkeypatch.setattr(trim_owner.__spec__, "origin", "/elsewhere/trim.py")
    _refused(D.MODULE_ORIGIN, D.check_loaded_tree)
    monkeypatch.undo()
    sourceless = importlib.machinery.SourcelessFileLoader(trim_owner.__name__, trim_owner.__file__)
    monkeypatch.setattr(trim_owner.__spec__, "loader", sourceless)
    _refused(D.MODULE_ORIGIN, D.check_loaded_tree)


def test_an_entry_point_replaced_from_outside_the_closure_refuses(monkeypatch) -> None:
    monkeypatch.setattr(flow_owner, "calculate_flow_score", lambda *args, **kwargs: None)
    _refused(D.ENTRY_POINT_UNRESOLVED, D.check_loaded_tree)
    monkeypatch.undo()

    class Outsider:
        pass

    monkeypatch.setattr(flow_owner, "EtfFlowFeatureResult", Outsider)
    _refused(D.ENTRY_POINT_UNRESOLVED, D.check_loaded_tree)
    monkeypatch.undo()
    monkeypatch.delattr(trim_owner, "trim_rules_from_results")
    _refused(D.ENTRY_POINT_UNRESOLVED, D.check_loaded_tree)


# --------------------------------------------------------------------------- #
# E. The acceptance trace (R2-7)
# --------------------------------------------------------------------------- #

SHORT_LAST = T3S.GENESIS + 6 * T3S.DAY


@pytest.fixture(scope="module")
def market():
    return T3S.F.Market(flow_phase=4.0)


@pytest.fixture(scope="module")
def traced(market):
    """The synthetic success paths traced: the market's chronology, the stage-4 world's construction and its chain."""

    chronology, market_calls = D.trace_owner_calls(T3S._run, market, last=SHORT_LAST)
    (world, calendar, etf, _rows), world_calls = D.trace_owner_calls(T4S._stage4_world)
    source = T4S._source(world, calendar, etf)
    _, chain_calls = D.trace_owner_calls(
        X.run_track_chronology, role=T3S.CONTROL, genesis_cutoff=T3S.CHAIN_GENESIS, last_decision=T3S.CHAIN_HEAD,
        inputs=source, config=T3S.F.CONFIG,
    )
    return {"chronology": chronology, "calls": (*market_calls, *world_calls, *chain_calls)}


def test_the_acceptance_trace_stays_inside_the_inventory(traced) -> None:
    calls = traced["calls"]
    D.check_trace(calls)
    modules = {module for module, _, _ in calls}
    # the traced paths reach the scientific owners across the closure, not a corner of it
    assert {
        "btc_predictor.backtest.engine", "btc_predictor.data.derivatives", "btc_predictor.data.etf_flows",
        "btc_predictor.features.flow", "btc_predictor.features.positioning", "btc_predictor.features.setup",
        "btc_predictor.research.prospective_integration_corpus", "btc_predictor.risk.stop", "btc_predictor.signals.data_quality",
    } <= modules
    assert ("btc_predictor.features.flow", "_latest_aum_by_fund", True) in calls  # the ETF window adapter's owner helper
    # a re-exported entry point runs in its defining module, which the resolved inventory counts
    assert ("btc_predictor.data.etf_flows", "EtfFlow.as_record", True) in calls
    assert "btc_predictor.data.etf_flows" not in D.REFERENCE_INVENTORY
    assert all(pinned for _, _, pinned in calls)


def _r1_frame_probe():
    """A function whose frames belong to an R1 module, calling what it is given."""

    namespace = {"__name__": "btc_predictor.research.prospective_r1_etf", "__builtins__": __builtins__}
    exec("def probe(fn, *args):\n    return fn(*args)\n", namespace)  # noqa: S102 (a test probe)
    return namespace["probe"]


def test_a_call_outside_the_inventory_refuses() -> None:
    from btc_predictor.quant import comparisons

    assert D.REFERENCE_INVENTORY["btc_predictor.quant.comparisons"] == ("decision_greater_equal",)
    probe = _r1_frame_probe()
    result, calls = D.trace_owner_calls(probe, comparisons.decision_greater, Decimal(2), Decimal(1))
    assert result is True
    assert [(module, name) for module, name, _ in calls] == [("btc_predictor.quant.comparisons", "decision_greater")]
    info = _refused(D.TRACE_OUTSIDE_INVENTORY, D.check_trace, calls)
    assert "decision_greater" in info.detail
    _, calls = D.trace_owner_calls(probe, comparisons.decision_greater_equal, Decimal(2), Decimal(1))
    D.check_trace(calls)  # the inventory's own entry point is inside


def test_an_owner_reached_through_an_intervening_frame_is_still_recorded() -> None:
    import functools

    from btc_predictor.quant import comparisons

    # S4B-3: a standard-library dispatcher between the R1 frame and the owner
    dispatcher = functools.singledispatch(comparisons.decision_greater)
    result, calls = D.trace_owner_calls(_r1_frame_probe(), dispatcher, Decimal(2), Decimal(1))
    assert result is True
    assert ("btc_predictor.quant.comparisons", "decision_greater") in {(module, name) for module, name, _ in calls}
    _refused(D.TRACE_OUTSIDE_INVENTORY, D.check_trace, calls)
    # an owner calling an owner is the closure's, never attributed to R1
    _, calls = D.trace_owner_calls(_r1_frame_probe(), comparisons.decision_greater_equal, Decimal(2), Decimal(1))
    assert {(module, name) for module, name, _ in calls} == {("btc_predictor.quant.comparisons", "decision_greater_equal")}
    _refused(D.TRACE_OUTSIDE_INVENTORY, D.check_trace, [("btc_predictor.levels.volume_profile", "build_volume_profile", True)])
    # a method of a class an inventory module defines, and a dataclass-generated method, are inside
    D.check_trace([("btc_predictor.features.flow", "FlowScoreResult.as_record", True)])
    D.check_trace([("btc_predictor.features.flow", "__create_fn__.<locals>.__init__", True)])
    _refused(D.TRACE_OUTSIDE_INVENTORY, D.check_trace, [("btc_predictor.features.flow", "__create_fn__.<locals>.helper", True)])


# --------------------------------------------------------------------------- #
# F. Decimal (DR8, RR9)
# --------------------------------------------------------------------------- #


def _module_level_contexts(root: Path) -> set[tuple[str, str]]:
    found = set()
    for name in (*D.CLOSURE_MODULES, *D.R1_MODULES):
        tree = ast.parse((root / D._resolve(root, name)).read_bytes())
        for node in tree.body:
            targets = node.targets if isinstance(node, ast.Assign) else [node.target] if isinstance(node, ast.AnnAssign) else []
            value = getattr(node, "value", None)
            if isinstance(value, ast.Call) and ast.unparse(value.func) in ("Context", "decimal.Context", "_decimal_module.Context"):
                found.update((name, target.id) for target in targets if isinstance(target, ast.Name))
    return found


def test_the_frozen_context_is_the_interpreter_default_and_the_owner_contexts_are_the_scanned_ones() -> None:
    fresh = _json_out(_python(
        """
        import decimal, json
        signals = [s for s in vars(decimal).values() if isinstance(s, type) and issubclass(s, decimal.DecimalException)]
        d = decimal.DefaultContext
        print(json.dumps({"Emax": d.Emax, "Emin": d.Emin, "capitals": d.capitals, "clamp": d.clamp, "prec": d.prec,
                          "rounding": d.rounding, "flags": sorted({s.__name__ for s in signals if d.flags.get(s)}),
                          "traps": sorted({s.__name__ for s in signals if d.traps.get(s)})}))
        """,
        cwd=ROOT,
    ))
    frozen = {key: list(value) if isinstance(value, tuple) else value for key, value in D.FROZEN_DECIMAL_CONTEXT.items()}
    assert fresh == frozen
    assert D.context_parameters(D.frozen_context()) == D.FROZEN_DECIMAL_CONTEXT
    assert _module_level_contexts(ROOT) == set(D.OWNER_DECIMAL_CONTEXTS)
    D.check_decimal()
    D.check_module_contexts()
    assert D.context_parameters(source_integrity.DECIMAL_CONTEXT) == D.OWNER_DECIMAL_CONTEXTS[(source_integrity.__name__, "DECIMAL_CONTEXT")]
    assert D.context_parameters(v1._CONTEXT) == D.OWNER_DECIMAL_CONTEXTS[(v1.__name__, "_CONTEXT")]


def _rule_callables() -> set[str]:
    """Every public R1 callable by the pinning rule, read here independently of the verifier."""

    names = {f"{D.VERIFIER_MODULE}.drift_contract"}  # the verifier's one owner invocation (NR1-4)
    for module in D.R1_MODULES:
        if module in (D.VERIFIER_MODULE, D.LAUNCHER_MODULE):
            continue
        tree = ast.parse((ROOT / D._resolve(ROOT, module)).read_bytes())
        for node in tree.body:
            members = [(node, None)] if isinstance(node, ast.FunctionDef) else (
                [(member, node.name) for member in node.body if isinstance(member, ast.FunctionDef)] if isinstance(node, ast.ClassDef) else [])
            for function, owner in members:
                public = not function.name.startswith("_") or function.name in ("__init__", "__post_init__", "__call__")
                decorators = {ast.unparse(decorator) for decorator in function.decorator_list}
                if public and not decorators & {"property", "functools.cached_property", "cached_property"}:
                    names.add(".".join(part for part in (module, owner, function.name) if part))
    return names


def test_every_public_r1_callable_is_pinned() -> None:
    import importlib

    assert set(D.pinned_entry_points()) == _rule_callables()
    assert len(D.pinned_entry_points()) > 150
    # S4B-4: the public census, the SQL and calendar helpers and the stage-1 builders are among them
    assert {f"{C.__name__}.run_census", f"{C.__name__}.build_receipt", f"{X.__name__}.ChainInputSource.__init__",
            "btc_predictor.research.prospective_r1_calendar.walk_sessions"} <= set(D.pinned_entry_points())
    D.check_pins()
    for qualified in D.pinned_entry_points():
        module_name = next(module for module in D.R1_MODULES if qualified.startswith(module + "."))
        target = importlib.import_module(module_name)
        for part in qualified.removeprefix(module_name + ".").split("."):
            target = vars(target)[part] if isinstance(target, type) else getattr(target, part)
        assert getattr(target, "__r1_decimal_pinned__", False) is True, qualified


def test_a_coroutine_in_an_r1_class_refuses_the_pin_rule(tmp_path: Path) -> None:
    root = _bound_tree(tmp_path)
    _append(root, "btc_predictor/research/prospective_r1_etf.py", "class _Probe:\n    async def go(self):\n        return None\n")
    _refused(D.DECIMAL_UNPINNED, D.pinned_entry_points, root)


def test_an_unpinned_public_callable_refuses_and_a_generator_cannot_be_pinned(monkeypatch) -> None:
    def unpinned(*args, **kwargs):
        return None

    monkeypatch.setattr(C, "run_census", unpinned)
    info = _refused(D.DECIMAL_UNPINNED, D.check_pins)
    assert "run_census" in info.detail

    def generator():
        yield 1

    with pytest.raises(TypeError, match="generator"):
        D.pinned(generator)


def test_a_drift_refusal_passes_through_ordinary_exception_handling(monkeypatch) -> None:
    # an owner's or adapter's ``except Exception`` never turns a refusal into a typed result
    assert not issubclass(D.DriftRefused, Exception)
    monkeypatch.setattr(decimal.DefaultContext, "prec", 50)
    with pytest.raises(D.DriftRefused):
        try:
            E.derive_etf_decision()
        except Exception:  # noqa: BLE001 - the point of the test
            pytest.fail("a drift refusal was caught as an ordinary exception")


def test_a_change_to_the_scopes_own_context_inside_it_refuses() -> None:
    probe = D.pinned(lambda: setattr(decimal.getcontext(), "prec", 10))
    _refused(D.DECIMAL_SCOPE_CHANGED, probe)
    assert decimal.getcontext().prec == 28  # the caller's own context is untouched


def test_an_input_source_replacing_the_context_inside_the_chronology_refuses(market) -> None:
    class Replacing(T3S.F.MarketSource):
        def engine_bars(self, role, *, genesis_cutoff, last_decision):
            bars = super().engine_bars(role, genesis_cutoff=genesis_cutoff, last_decision=last_decision)
            decimal.setcontext(decimal.Context(prec=6, rounding=decimal.ROUND_DOWN))  # S4B-R2-4: after the bars exist
            return bars

    caller = decimal.getcontext()
    _refused(D.DECIMAL_SCOPE_CHANGED, X.run_track_chronology, role=T3S.CONTROL, genesis_cutoff=T3S.GENESIS,
             last_decision=SHORT_LAST, inputs=Replacing(market), config=T3S.F.CONFIG)
    assert decimal.getcontext() is caller  # the caller's own context is back


def test_a_nested_pinned_call_finds_its_scope_changed_and_refuses() -> None:
    inner = D.pinned(lambda: None)

    def outer_body():
        context = decimal.getcontext()
        context.traps[decimal.Inexact] = True
        try:
            inner()
        finally:
            context.traps[decimal.Inexact] = False

    _refused(D.DECIMAL_SCOPE_CHANGED, D.pinned(outer_body))
    replaced = D.pinned(lambda: (decimal.setcontext(decimal.Context()), inner()))
    _refused(D.DECIMAL_SCOPE_CHANGED, replaced)


def test_the_pin_checks_hold_on_an_exceptional_exit_and_at_every_nested_boundary(monkeypatch) -> None:
    # N1: a scope whose context changed refuses even when its body raises
    def changes_then_raises():
        decimal.getcontext().prec = 9
        raise ValueError("an ordinary validation failure")

    info = _refused(D.DECIMAL_SCOPE_CHANGED, D.pinned(changes_then_raises))
    assert isinstance(info.__context__, ValueError)
    # a nested call that leaves its scope's context changed refuses at its own exit: the outer body
    # restores the context before its own exit, so only the inner exit check can refuse (NR1-5)
    leaves_changed = D.pinned(lambda: setattr(decimal.getcontext(), "prec", 9))

    def restores_after_the_nested_call():
        context = decimal.getcontext()
        try:
            leaves_changed()
        finally:
            context.prec = 28

    _refused(D.DECIMAL_SCOPE_CHANGED, D.pinned(restores_after_the_nested_call))
    # a nested call entered while the default is changed refuses at its entry
    inner = D.pinned(lambda: "entered")

    def default_changed_then_nested():
        decimal.DefaultContext.prec = 9
        try:
            return inner()
        finally:
            decimal.DefaultContext.prec = 28

    _refused(D.DECIMAL_DEFAULT_CHANGED, D.pinned(default_changed_then_nested))
    assert decimal.DefaultContext.prec == 28 and decimal.getcontext().prec == 28


def test_the_verifiers_contract_runs_pinned() -> None:
    # N3: the contract reaches source integrity's digest, and it does so under the frozen context
    expected = D.drift_contract()
    with decimal.localcontext(decimal.Context(prec=6, rounding=decimal.ROUND_DOWN, traps=[])):
        again, calls = D.trace_owner_calls(D.drift_contract)
    assert again == expected and calls and all(pinned for _, _, pinned in calls)
    assert ("btc_predictor.research.prospective_source_integrity", "digest", True) in calls
    assert getattr(D.drift_contract, "__r1_decimal_pinned__", False) is True


def test_a_nested_pinned_call_runs_on_its_enclosing_scope() -> None:
    seen = []
    inner = D.pinned(lambda: seen.append(decimal.getcontext()))
    outer = D.pinned(lambda: (seen.append(decimal.getcontext()), inner()))
    outer()
    assert seen[0] is seen[1] and seen[0] is not decimal.getcontext()


STATE_PROGRAM = """
import decimal, hashlib, importlib, json, runpy, sys
MODE = {mode!r}
sys.path.insert(0, {root!r})

def perturb():
    d = decimal.DefaultContext
    d.prec, d.rounding, d.Emax, d.Emin, d.capitals, d.clamp = 9, decimal.ROUND_DOWN, 99999, -99999, 0, 1
    d.traps[decimal.Inexact] = True
    d.traps[decimal.Rounded] = True

def restore():
    d = decimal.DefaultContext
    d.prec, d.rounding, d.Emax, d.Emin, d.capitals, d.clamp = 28, decimal.ROUND_HALF_EVEN, 999999, -999999, 1, 0
    d.traps[decimal.Inexact] = False
    d.traps[decimal.Rounded] = False

if MODE != "pristine":
    perturb()
launch = None
if MODE in ("pristine", "launched"):
    # the launcher's own pin, read from its file before anything first-party is imported
    import importlib.util
    spec = importlib.util.spec_from_file_location("r1_launch_pin", {launcher!r})
    pin = importlib.util.module_from_spec(spec)
    spec.loader.exec_module(pin)
    launch = pin.pin()["first_party_loaded"]
from btc_predictor.research import prospective_r1_drift as D
if MODE == "restored":
    # the two owners holding a context, imported under the change, then the default restored
    importlib.import_module("btc_predictor.research.prospective_integration_corpus")
    importlib.import_module("btc_predictor.research.prospective_source_integrity")
    restore()
try:
    for name in D.R1_MODULES:
        if name != D.LAUNCHER_MODULE:
            importlib.import_module(name)
except D.DriftRefused as refusal:
    print(json.dumps({{"launch": launch, "import": refusal.reason}}))
    raise SystemExit(0)

def walk(value, depth=0):
    if isinstance(value, decimal.Decimal):
        yield repr(value)
    elif isinstance(value, decimal.Context):
        yield json.dumps(D.context_parameters(value), sort_keys=True)
    elif depth < 4 and isinstance(value, (tuple, list, frozenset, set)):
        for item in sorted(value, key=repr) if isinstance(value, (frozenset, set)) else value:
            yield from walk(item, depth + 1)
    elif depth < 4 and isinstance(value, dict):
        for key in sorted(value, key=repr):
            yield from walk(value[key], depth + 1)

state = []
for name in D.CLOSURE_MODULES + tuple(n for n in D.R1_MODULES if n != D.LAUNCHER_MODULE):
    for attribute, value in sorted(vars(sys.modules[name]).items()):
        state.extend(f"{{name}}.{{attribute}}:{{item}}" for item in walk(value))
result = {{"launch": launch, "import": "ok", "state": hashlib.sha256("\\n".join(state).encode()).hexdigest(), "decimals": len(state)}}
try:
    D.check_decimal()
    D.check_module_contexts()
    result["check"] = "ok"
except D.DriftRefused as refusal:
    result["check"] = refusal.reason
print(json.dumps(result))
"""


def _import_state(mode: str) -> dict:
    program = STATE_PROGRAM.format(mode=mode, root=str(ROOT), launcher=str(ROOT / LAUNCHER))
    clean = {key: value for key, value in os.environ.items() if not key.startswith(("PYTHON", "COVERAGE"))}
    result = subprocess.run([sys.executable, "-P", "-c", program], cwd=ROOT, env=clean, capture_output=True, text=True, timeout=600)
    return _json_out(result)


def test_a_pre_import_default_change_is_pinned_away_by_the_launch_or_refused() -> None:
    pristine = _import_state("pristine")
    assert pristine["launch"] == [] and pristine["check"] == "ok" and pristine["decimals"] > 0
    # the launcher's pin, before any first-party import: the import-time Decimal state of
    # the whole loaded tree is then the pristine one, whatever the default was before
    launched = _import_state("launched")
    assert launched["launch"] == [] and launched["check"] == "ok" and launched["state"] == pristine["state"]
    # unlaunched, the changed default refuses R1's own import: its import-time calls are pinned
    unpinned = _import_state("unpinned")
    assert unpinned == {"launch": None, "import": D.DECIMAL_DEFAULT_CHANGED}
    # restoring the default after the context-holding owners were imported leaves their
    # contexts built under the change, and R1's import refuses them
    restored = _import_state("restored")
    assert restored == {"launch": None, "import": D.DECIMAL_OWNER_CONTEXT_CHANGED}


def test_the_launch_refuses_a_pin_after_any_first_party_import() -> None:
    # S4B-6: an owner holding no Decimal context, imported first, still makes the pin late
    site = str(Path(sys.executable).parent.parent / "lib" / f"python{sys.version_info[0]}.{sys.version_info[1]}" / "site-packages")
    code, refused = _launch(ROOT, before=f"import sys\nsys.path[:0] = [{str(ROOT)!r}, {site!r}]\nimport btc_predictor.quant.comparisons\n")
    assert code == 2 and refused["refused"] == D.DECIMAL_PIN_TOO_LATE
    # S4B-R1-2: a wrapper running code before the launcher is no launch, whatever it ran
    code, refused = _launch(ROOT, before="import decimal\n")
    assert code == 2 and refused["refused"] == D.LAUNCH_REQUIRED
    code, refused = _launch(ROOT, before="import sys\nsys.modules['_cython_1_2_3'] = type(sys)('_cython_1_2_3')\n")
    assert code == 2 and refused["refused"] == D.LAUNCH_REQUIRED
    launcher = str(ROOT / LAUNCHER)
    for flags in (("-I", "-S"), ("-IS",), ("-I", "-S", "-B"), ("-ISB",), ("-S", "-I"), ("-B", "-SI")):
        assert D._launched_directly([sys.executable, *flags, launcher, "verify"], (ROOT / LAUNCHER).resolve())
    # S4B-R2-1, N2: only isolated and without site, and no option that can import a module first
    for argv in (("-B", launcher, "verify"), ("-P", launcher, "verify"), (launcher, "verify"), ("-I", launcher, "verify"),
                 ("-S", launcher, "verify"), ("-I", "-B", launcher, "verify"),
                 ("-IS", "-X", "pycache_prefix=/tmp/x", launcher, "verify"), ("-IS", "-Wignore", launcher, "verify"),
                 ("-IS", "-W", "ignore::probe.Category", launcher, "verify"), ("-IS", "-O", launcher, "verify"),
                 ("-IS", "-c", "x"), ("-IS", "-m", "runpy", launcher, "verify"), ("-IS", launcher, "verify", "extra")):
        assert not D._launched_directly([sys.executable, *argv], (ROOT / LAUNCHER).resolve()), argv
    # the launcher's constants, read from its source: executing it here would set this process's
    # bytecode prefix (its first statement) for every later test
    constants = {
        node.targets[0].id: ast.literal_eval(node.value)
        for node in ast.parse((ROOT / LAUNCHER).read_text()).body
        if isinstance(node, ast.Assign) and isinstance(node.targets[0], ast.Name)
        and node.targets[0].id in ("FROZEN_DECIMAL_CONTEXT", "PIN_TOO_LATE", "NO_BYTECODE")
    }
    assert constants["FROZEN_DECIMAL_CONTEXT"] == D.FROZEN_DECIMAL_CONTEXT and constants["PIN_TOO_LATE"] == D.DECIMAL_PIN_TOO_LATE
    assert constants["NO_BYTECODE"] == D.NO_BYTECODE and sys.pycache_prefix != D.NO_BYTECODE


def test_verification_outside_the_launched_process_refuses() -> None:
    _refused(D.LAUNCH_REQUIRED, D.verify_environment)


def test_a_post_import_ambient_change_cannot_reach_an_owner_invocation(market, traced) -> None:
    altered = decimal.Context(prec=6, rounding=decimal.ROUND_DOWN, traps=[])
    with decimal.localcontext(altered):
        again, calls = D.trace_owner_calls(T3S._run, market, last=SHORT_LAST)
        assert decimal.getcontext().prec == 6  # the caller's context is restored after each pinned call
    assert again.entries == traced["chronology"].entries
    assert calls and all(pinned for _, _, pinned in calls)
    # the alteration is real: the same chronology without its pin follows the ambient context
    with decimal.localcontext(altered):
        unpinned = X.run_track_chronology.__wrapped__(
            role=T3S.CONTROL, genesis_cutoff=T3S.GENESIS, last_decision=SHORT_LAST, inputs=T3S.F.MarketSource(market), config=T3S.F.CONFIG
        )
    assert unpinned.entries != traced["chronology"].entries


def test_a_direct_census_is_pinned_against_an_ambient_change() -> None:
    world = T4S._etf_world([*T4S._flows(), T4S.RESTATED])
    calendar = __import__("btc_predictor.research.prospective_r1_calendar", fromlist=["x"]).genesis_calendar()

    def census():
        return C.run_census(family=C.FAMILY_ETF, cutoff=T4S.ETF_HEAD, scope_arguments={"calendar": calendar, "roster": T4S.ROSTER},
                            adapter=E.ETF_ADAPTER, **world)

    expected = census().as_record()
    altered = decimal.Context(prec=6, rounding=decimal.ROUND_DOWN, traps=[])
    with decimal.localcontext(altered):
        again, calls = D.trace_owner_calls(census)
    assert again.as_record() == expected  # S4B-4: the same census digest and windows
    assert calls and all(pinned for _, _, pinned in calls)


@pytest.mark.parametrize("change", ["prec", "rounding", "Emax", "trap", "flag"])
def test_a_post_import_default_change_refuses_every_pinned_entry_point(monkeypatch, change: str) -> None:
    default = decimal.DefaultContext
    if change == "prec":
        monkeypatch.setattr(default, "prec", 50)
    elif change == "rounding":
        monkeypatch.setattr(default, "rounding", decimal.ROUND_HALF_UP)
    elif change == "Emax":
        monkeypatch.setattr(default, "Emax", 99999)
    elif change == "trap":
        monkeypatch.setitem(default.traps, decimal.Inexact, True)
    else:
        monkeypatch.setitem(default.flags, decimal.Inexact, True)
    # the check precedes any work, so the entry point's own arguments are never reached
    _refused(D.DECIMAL_DEFAULT_CHANGED, E.derive_etf_decision)
    _refused(D.DECIMAL_DEFAULT_CHANGED, X.run_track_chronology)


def test_an_owner_local_context_change_refuses(monkeypatch) -> None:
    monkeypatch.setattr(source_integrity.DECIMAL_CONTEXT, "prec", 61)
    _refused(D.DECIMAL_OWNER_CONTEXT_CHANGED, X.verify_track_chronology)
    monkeypatch.undo()
    monkeypatch.setitem(v1._CONTEXT.flags, decimal.Inexact, True)
    _refused(D.DECIMAL_OWNER_CONTEXT_CHANGED, E.fix_etf_decisions)
    monkeypatch.undo()
    monkeypatch.setattr(source_integrity, "DECIMAL_CONTEXT", decimal.Context(prec=60, rounding=decimal.ROUND_DOWN))
    _refused(D.DECIMAL_OWNER_CONTEXT_CHANGED, E.read_publication_days)
    monkeypatch.undo()
    monkeypatch.setattr(flow_owner, "_A_LATER_CONTEXT", decimal.Context(), raising=False)
    _refused(D.DECIMAL_OWNER_CONTEXT_CHANGED, D.check_module_contexts)


def test_an_unknown_refusal_reason_is_a_programming_error() -> None:
    with pytest.raises(ValueError, match="unknown drift refusal reason"):
        D.DriftRefused("NOT_A_REASON", "x")


# --------------------------------------------------------------------------- #
# G. The runtime (R3-7)
# --------------------------------------------------------------------------- #


def test_the_runtime_is_the_frozen_runtime() -> None:
    manifest = D.verify_runtime()
    assert manifest["interpreter_path"] == os.path.realpath(sys.executable)
    assert {field: manifest[field] for field in D.FROZEN_RUNTIME} == D.FROZEN_RUNTIME
    assert {"numpy", "scipy", "SQLAlchemy"} <= set(manifest["distributions"])
    assert manifest["sqlite_version"] == __import__("sqlite3").sqlite_version
    assert manifest["decimal"]["implementation"] == "C"


@pytest.mark.parametrize("field", ["python_version", "interpreter_sha256", "interpreter_flags", "sqlite_version", "stdlib_sha256", "startup_hooks"])
def test_a_runtime_field_that_differs_refuses(monkeypatch, field: str) -> None:
    frozen = json.loads(json.dumps(D.FROZEN_RUNTIME))
    frozen[field] = "something else"
    monkeypatch.setattr(D, "FROZEN_RUNTIME", frozen)
    info = _refused(D.RUNTIME_MISMATCH, D.verify_runtime)
    assert field in info.detail


@pytest.mark.parametrize("field", ["version", "record_sha256", "verified_files"])
def test_a_distribution_version_or_record_that_differs_refuses(monkeypatch, field: str) -> None:
    frozen = json.loads(json.dumps(D.FROZEN_RUNTIME))
    frozen["distributions"]["numpy"][field] = "0" if field != "verified_files" else 1
    monkeypatch.setattr(D, "FROZEN_RUNTIME", frozen)
    info = _refused(D.RUNTIME_MISMATCH, D.verify_runtime)
    assert "distributions" in info.detail


def _fake_distribution(base: Path, *, content: bytes = b"VALUE = 1\n", recorded: bytes | None = None) -> Path:
    import base64

    site = base / "site"
    info = site / "fakedist-1.0.dist-info"
    info.mkdir(parents=True)
    (site / "fakemod.py").write_bytes(content)
    (info / "METADATA").write_text("Metadata-Version: 2.1\nName: fakedist\nVersion: 1.0\n")
    digest = base64.urlsafe_b64encode(hashlib.sha256(recorded if recorded is not None else content).digest()).rstrip(b"=").decode()
    (info / "RECORD").write_text(f"fakemod.py,sha256={digest},{len(content)}\nfakedist-1.0.dist-info/METADATA,,\nfakedist-1.0.dist-info/RECORD,,\n")
    return site


def test_each_record_digest_is_its_files_own_bytes(tmp_path: Path, monkeypatch) -> None:
    import importlib.metadata

    # S4B-5: the digest of each bound distribution's RECORD file is over its bytes
    for name, entry in D.FROZEN_RUNTIME["distributions"].items():
        distribution = importlib.metadata.distribution(name)
        record = next(Path(str(f.locate())) for f in distribution.files if f.name == "RECORD" and f.parent.name.endswith(".dist-info"))
        assert entry["record_sha256"] == _sha256(record.read_bytes()), name
    # a RECORD whose line endings change, its text unchanged once read, changes the digest
    site = _fake_distribution(tmp_path / "lf")
    monkeypatch.syspath_prepend(str(site))
    lf = D._distribution_manifest("fakedist")["record_sha256"]
    monkeypatch.undo()
    site = _fake_distribution(tmp_path / "crlf")
    record = site / "fakedist-1.0.dist-info" / "RECORD"
    record.write_bytes(record.read_bytes().replace(b"\n", b"\r\n"))
    monkeypatch.syspath_prepend(str(site))
    crlf = D._distribution_manifest("fakedist")
    assert crlf["record_sha256"] == _sha256(record.read_bytes()) != lf and crlf["verified_files"] == 1


def test_every_file_a_record_lists_with_a_hash_is_verified(tmp_path: Path, monkeypatch) -> None:
    site = _fake_distribution(tmp_path / "good")
    monkeypatch.syspath_prepend(str(site))
    assert D._distribution_manifest("fakedist")["verified_files"] == 1
    monkeypatch.undo()
    site = _fake_distribution(tmp_path / "bad", recorded=b"VALUE = 2\n")
    monkeypatch.syspath_prepend(str(site))
    info = _refused(D.RUNTIME_RECORD_MISMATCH, D._distribution_manifest, "fakedist")
    assert "fakemod.py" in info.detail
    (site / "fakemod.py").unlink()
    _refused(D.RUNTIME_RECORD_MISMATCH, D._distribution_manifest, "fakedist")


def test_a_loaded_module_must_be_its_distributions_own_file(tmp_path: Path, monkeypatch) -> None:
    import types

    site = _fake_distribution(tmp_path / "dist")
    monkeypatch.syspath_prepend(str(site))
    impostor = types.ModuleType("fakemod")
    impostor.__file__ = str(tmp_path / "elsewhere" / "fakemod.py")
    monkeypatch.setitem(sys.modules, "fakemod", impostor)
    _refused(D.RUNTIME_MISMATCH, D._distribution_manifest, "fakedist")


def test_a_loaded_submodule_or_an_unhashed_file_of_a_distribution_refuses(tmp_path: Path, monkeypatch) -> None:
    import base64
    import types

    site = tmp_path / "site"
    package = site / "fakepkg"
    info = site / "fakepkg-1.0.dist-info"
    package.mkdir(parents=True)
    info.mkdir()
    (package / "__init__.py").write_bytes(b"")
    (package / "sub.py").write_bytes(b"VALUE = 1\n")
    (info / "METADATA").write_text("Metadata-Version: 2.1\nName: fakepkg\nVersion: 1.0\n")

    def entry(path: str) -> str:
        data = (site / path).read_bytes()
        return f"{path},sha256={base64.urlsafe_b64encode(hashlib.sha256(data).digest()).rstrip(b'=').decode()},{len(data)}"

    (info / "RECORD").write_text("\n".join([entry("fakepkg/__init__.py"), entry("fakepkg/sub.py"), "fakepkg/unhashed.py,,", "fakepkg-1.0.dist-info/RECORD,,"]) + "\n")
    (package / "unhashed.py").write_bytes(b"VALUE = 2\n")
    monkeypatch.syspath_prepend(str(site))
    for name in ("fakepkg", "fakepkg.sub"):
        module = types.ModuleType(name)
        module.__file__ = str(site / (name.replace(".", "/") + (".py" if "." in name else "/__init__.py")))
        monkeypatch.setitem(sys.modules, name, module)
    assert D._distribution_manifest("fakepkg")["verified_files"] == 2
    impostor = types.ModuleType("fakepkg.sub")
    impostor.__file__ = str(tmp_path / "elsewhere" / "sub.py")
    monkeypatch.setitem(sys.modules, "fakepkg.sub", impostor)
    _refused(D.RUNTIME_MISMATCH, D._distribution_manifest, "fakepkg")  # a submodule from elsewhere
    unhashed = types.ModuleType("fakepkg.unhashed")
    unhashed.__file__ = str(package / "unhashed.py")
    monkeypatch.setitem(sys.modules, "fakepkg.sub", types.ModuleType("fakepkg.sub"))  # no file: skipped
    monkeypatch.setitem(sys.modules, "fakepkg.unhashed", unhashed)
    _refused(D.RUNTIME_MISMATCH, D._distribution_manifest, "fakepkg")  # listed, but with no hash to verify


def test_the_decimal_module_must_be_the_c_implementations_own(monkeypatch) -> None:
    assert D._decimal_implementation() == "C"
    original = decimal.localcontext
    monkeypatch.setattr(decimal, "localcontext", lambda ctx=None, **kwargs: original(ctx, **kwargs))
    assert D._decimal_implementation() == "ALTERED:localcontext"
    info = _refused(D.RUNTIME_MISMATCH, D.verify_runtime)
    assert "decimal" in info.detail


def _shadow(tmp_path: Path, name: str, source: Path) -> tuple[dict[str, str], Path]:
    """A copy of ``source`` on PYTHONPATH that leaves a marker if it ever runs."""

    directory = tmp_path / "shadow"
    directory.mkdir(parents=True, exist_ok=True)
    marker = tmp_path / "ran"
    (directory / name).write_text(source.read_text() + f"\nopen({str(marker)!r}, 'w').close()\n")
    return {"PYTHONPATH": str(directory)}, marker


def test_the_launched_process_binds_and_refuses_a_module_from_outside_the_bound_runtime(tmp_path: Path) -> None:
    import sysconfig

    code, manifest = _launch(ROOT)
    assert code == 0 and manifest["schema_version"] == D.MANIFEST_VERSION
    # S4B-1, S4B-R2-1: a standard-library module and the startup finder shadowed through
    # PYTHONPATH never run in the isolated launch, and a launch that is not isolated refuses
    stdlib = Path(sysconfig.get_paths()["stdlib"])
    finder = "__editable___bitcoin_swing_predictor_0_1_0_finder.py"
    site = Path(sysconfig.get_paths()["purelib"])
    for case, name, source in (("decimal", "decimal.py", stdlib / "decimal.py"), ("finder", finder, site / finder)):
        env, marker = _shadow(tmp_path / case, name, source)
        code, clean = _launch(ROOT, env=env)
        assert code == 0 and clean["manifest_sha256"] == manifest["manifest_sha256"] and not marker.exists(), case
        code, refused = _launch(ROOT, flags=("-P",), env=env)
        assert code == 2 and refused["refused"] == D.LAUNCH_REQUIRED, case
    # an option that changes semantics, or can import a module first, is no launch; nor is one with site
    for flags in (("-I", "-S", "-O"), ("-I", "-S", "-Wignore"), ("-I",)):
        code, refused = _launch(ROOT, flags=flags)
        assert code == 2 and refused["refused"] == D.LAUNCH_REQUIRED, flags


def test_the_import_guard_admits_only_bound_files_before_they_run(tmp_path: Path, monkeypatch) -> None:
    guard = D.BoundImportGuard(ROOT, D._runtime_state()[1])

    def path_of(package):
        return sys.modules[package].__path__

    trim = guard.find_spec("btc_predictor.signals.trim", path_of("btc_predictor.signals"))
    assert trim.origin == str((ROOT / "btc_predictor/signals/trim.py").resolve())
    assert guard.find_spec("json").name == "json" and guard.find_spec("numpy") is not None
    assert guard.find_spec("no_such_module_anywhere") is None  # nothing to admit: the import fails as usual
    # S4B-R2-2: whatever route reaches the import, a module from no bound file refuses before it runs
    for name, package in (("btc_predictor.research.etf_publication_calendar", "btc_predictor.research"),
                          ("btc_predictor.tests.r1_stage3_fixtures", "btc_predictor.tests"), ("pytest", None)):
        _refused(D.UNBOUND_MODULE, guard.find_spec, name, path_of(package) if package else None)
    shadow = tmp_path / "shadow"
    shadow.mkdir()
    # both files exist before the first lookup, so the path finder's directory cache holds them
    (shadow / "antigravity.py").write_text("raise SystemExit('ran')\n")
    (shadow / "review_probe.py").write_text("raise SystemExit('ran')\n")
    monkeypatch.syspath_prepend(str(shadow))
    _refused(D.UNBOUND_MODULE, guard.find_spec, "antigravity")  # a standard-library name from elsewhere
    _refused(D.UNBOUND_MODULE, guard.find_spec, "review_probe")
    _refused(D.LAUNCH_REQUIRED, D.check_launch)  # this process is not the launch, nor guarded


def test_the_guard_admits_a_bound_namespace_package_at_discovery(tmp_path: Path) -> None:
    verified = D._runtime_state()[1]
    numpy_core = next(path for path in verified if path.parts[-3:-1] == ("numpy", "_core")).parent
    spec = importlib.machinery.ModuleSpec("probe_namespace", None, is_package=True)
    spec.submodule_search_locations = [str(numpy_core)]  # as a finder makes it: no loader yet (N6)
    D._admit_spec("probe_namespace", spec, root=ROOT, verified=verified)
    spec.submodule_search_locations = [str(tmp_path)]
    _refused(D.UNBOUND_MODULE, D._admit_spec, "probe_namespace", spec, root=ROOT, verified=verified)


def test_the_guard_is_installed_only_on_the_frozen_runtime_and_checks_its_root(monkeypatch) -> None:
    # N2: the runtime is compared with the frozen one before the guard admits anything
    frozen = json.loads(json.dumps(D.FROZEN_RUNTIME))
    frozen["sqlite_version"] = "0"
    monkeypatch.setattr(D, "FROZEN_RUNTIME", frozen)
    before = list(sys.meta_path)
    _refused(D.LAUNCH_REQUIRED, D.install_import_guard)  # only the launched process installs it
    assert D._GUARD is None and sys.meta_path == before
    monkeypatch.undo()
    elsewhere = D.BoundImportGuard(root=ROOT.parent, verified=frozenset())
    monkeypatch.setattr(D, "_GUARD", elsewhere)
    original = list(sys.meta_path)
    try:
        sys.meta_path[:] = [elsewhere, *original]
        info = _refused(D.LAUNCH_REQUIRED, D.check_guard)
        assert "another tree" in info.detail
    finally:
        sys.meta_path[:] = original


def test_a_refusal_while_installing_the_guard_is_the_launchers_own_and_precedes_any_package_root(tmp_path: Path) -> None:
    # N7: a runtime refusal at installation is a JSON refusal with exit code 2; N2, NR1-3, NR1-5:
    # it comes before the package's own root runs, so before anything first- or third-party
    root = _package_copy(tmp_path)
    marker = tmp_path / "root_ran"
    _edit(root, "btc_predictor/research/prospective_r1_drift.py", '    "sqlite_version": "3.53.1",\n', '    "sqlite_version": "0",\n')
    (root / "btc_predictor" / "__init__.py").write_text(f"open({str(marker)!r}, 'w').close()\n" + (root / "btc_predictor" / "__init__.py").read_text())
    code, refused = _launch(root)
    assert code == 2 and refused["refused"] == D.RUNTIME_MISMATCH and "sqlite_version" in refused["detail"]
    assert not marker.exists()


def test_the_values_are_checked_before_any_r1_module_is_imported(tmp_path: Path) -> None:
    # NR1-3: a changed closure value refuses once the closure is imported, before R1's import runs
    # every bound file is unchanged, so the digests pass; the verifier's frozen value for one
    # module differs, and an R1 module would leave a marker if it were imported
    root = _package_copy(tmp_path)
    marker = tmp_path / "r1_ran"
    frozen = D.VALUES_SHA256["btc_predictor.signals.trim"]
    _edit(root, "btc_predictor/research/prospective_r1_drift.py", frozen, "0" * 64)
    _edit(root, "btc_predictor/research/prospective_r1_sql.py", "SQL_PROJECTION_VERSION = ",
          f"open({str(marker)!r}, 'w').close()\nSQL_PROJECTION_VERSION = ")
    code, refused = _launch(root)
    assert code == 2 and refused["refused"] == D.VALUES_CHANGED and "btc_predictor.signals.trim" in refused["detail"]
    assert not marker.exists()


def test_the_launcher_turns_off_bytecode_caches_as_its_first_statement() -> None:
    # Q55, NR2-3: only the interpreter's own startup can read a cache
    tree = ast.parse((ROOT / LAUNCHER).read_text())
    body = [node for node in tree.body if not (isinstance(node, ast.Expr) and isinstance(node.value, ast.Constant))]
    assert ast.unparse(body[0]) == "import sys"
    assert ast.unparse(body[1]).startswith("NO_BYTECODE = ")
    assert ast.unparse(body[2]) == "if __name__ == '__main__':\n    sys.pycache_prefix = NO_BYTECODE"
    # imported as a module (the EPIC Y guards import every listed module), it changes nothing
    import importlib.util

    spec = importlib.util.spec_from_file_location("launch_imported_elsewhere", ROOT / LAUNCHER)
    module = importlib.util.module_from_spec(spec)
    before = sys.pycache_prefix
    spec.loader.exec_module(module)
    assert sys.pycache_prefix == before
    assert "the trusted bootstrap (Q55)" in D.BOOTSTRAP_RULE and D.drift_contract()["bootstrap_rule"] == D.BOOTSTRAP_RULE


def test_the_launch_compiles_every_module_from_its_source_never_a_cache(tmp_path: Path) -> None:
    import importlib._bootstrap_external as bootstrap

    # a cache whose recorded time and size match the source, holding other code: an ordinary
    # import loads it; the launch, which reads no cache, compiles the source and binds
    root = _package_copy(tmp_path)
    source = root / "btc_predictor/signals/trim.py"
    stat = source.stat()
    altered = compile(source.read_text().replace('TRIM_ACTION = "TRIM"', 'TRIM_ACTION = "STALE"'), str(source), "exec")
    cache = source.parent / "__pycache__" / f"trim.{sys.implementation.cache_tag}.pyc"
    cache.parent.mkdir(exist_ok=True)
    cache.write_bytes(bootstrap._code_to_timestamp_pyc(altered, int(stat.st_mtime), stat.st_size))
    site = str(Path(sys.executable).parent.parent / "lib" / f"python{sys.version_info[0]}.{sys.version_info[1]}" / "site-packages")
    clean = {key: value for key, value in os.environ.items() if not key.startswith(("PYTHON", "COVERAGE"))}
    control = subprocess.run([sys.executable, "-I", "-S", "-c", f"import sys; sys.path[:0] = [{str(root)!r}, {site!r}]; "
                              "import btc_predictor.signals.trim as t; print(t.TRIM_ACTION)"],
                             cwd=root, env=clean, capture_output=True, text=True, timeout=600)
    assert control.stdout.strip() == "STALE"  # the control: an ordinary import reads the cache
    code, manifest = _launch(root)
    assert code == 0 and "manifest_sha256" in manifest  # the launch compiled trim from its source


def test_an_unbound_import_in_the_launched_process_is_refused_by_the_installed_guard(tmp_path: Path) -> None:
    # N8: through the installed guard in a launched process: a file at the tree's root stands for
    # a third-party module the closure imports; no bound file changed, so only the guard can stop it
    root = _package_copy(tmp_path)
    marker = tmp_path / "ran"
    (root / "typing_extensions.py").write_text(f"open({str(marker)!r}, 'w').close()\n")
    code, refused = _launch(root)
    assert code == 2 and refused["refused"] == D.UNBOUND_MODULE and "typing_extensions" in refused["detail"]
    assert not marker.exists()  # refused before it ran
    # and a file at the root never stands for a standard-library module the verifier imports
    (root / "typing_extensions.py").unlink()
    (root / "csv.py").write_text(f"open({str(marker)!r}, 'w').close()\n")
    code, manifest = _launch(root)
    assert code == 0 and not marker.exists()


def test_the_guard_is_frozen_and_checked_by_class_method_and_bound_set(monkeypatch) -> None:
    verified = D._runtime_state()[1]
    guard = D.BoundImportGuard(root=ROOT, verified=verified)
    for attribute in ("find_spec", "verified", "root"):
        with pytest.raises((AttributeError, TypeError)):
            setattr(guard, attribute, None)
    monkeypatch.setattr(D, "_GUARD", guard)
    original = list(sys.meta_path)
    try:
        sys.meta_path[:] = [guard, *original]
        D.check_guard(verified)
        _refused(D.LAUNCH_REQUIRED, D.check_guard, verified - {next(iter(verified))})  # another bound set
        monkeypatch.setattr(D.BoundImportGuard, "find_spec", lambda self, *args, **kwargs: None)
        _refused(D.LAUNCH_REQUIRED, D.check_guard, verified)  # the method replaced on the class
    finally:
        sys.meta_path[:] = original
    monkeypatch.undo()
    _refused(D.LAUNCH_REQUIRED, D.check_guard)  # not installed in this process


def test_the_launch_refuses_an_environment_a_startup_hook_reads() -> None:
    assert D.STARTUP_HOOK_ENVIRONMENT == ("COVERAGE_PROCESS_CONFIG", "COVERAGE_PROCESS_START")
    for variable in D.STARTUP_HOOK_ENVIRONMENT:
        code, refused = _launch(ROOT, env={variable: ""})
        assert code == 2 and refused["refused"] == D.LAUNCH_REQUIRED and variable in refused["detail"]
    # N2: under -S the hook itself never runs; with site, coverage would start, failing on this file
    clean = {key: value for key, value in os.environ.items() if not key.startswith(("PYTHON", "COVERAGE"))}
    result = subprocess.run([sys.executable, "-I", "-S", str(ROOT / LAUNCHER), "verify"], cwd=ROOT, capture_output=True, text=True,
                            env={**clean, "COVERAGE_PROCESS_START": "/no/such/coverage.rc"}, timeout=600)
    assert result.returncode == 2 and "coverage" not in result.stderr.lower()
    result = subprocess.run([sys.executable, "-I", "-c", "pass"], cwd=ROOT, capture_output=True, text=True,
                            env={**clean, "COVERAGE_PROCESS_START": "/no/such/coverage.rc"}, timeout=600)
    assert "coverage" in result.stderr.lower()  # the control: with site, the hook does run


def test_the_process_census_admits_only_bound_files(tmp_path: Path) -> None:
    import sysconfig
    import types

    def module(name: str, file: str | None, *, spec_origin: str | None = None) -> types.ModuleType:
        made = types.ModuleType(name)
        if file is not None:
            made.__file__ = file
        made.__spec__ = importlib.machinery.ModuleSpec(name, None, origin=spec_origin)
        return made

    stdlib = Path(sysconfig.get_paths()["stdlib"])
    bound = {name: sys.modules[name] for name in ("json", "decimal", "_decimal", "numpy", *D.CLOSURE_MODULES)}
    D.check_process(bound)  # each from a bound file
    cases = {
        "a first-party module outside the closure": {"btc_predictor.quant.review_probe": module("btc_predictor.quant.review_probe", str(ROOT / "x.py"))},
        "a standard-library name from elsewhere": {"decimal": module("decimal", str(tmp_path / "decimal.py"))},
        "a file outside every bound one": {"helper": module("helper", str(tmp_path / "helper.py"))},
        "a file-less module that is not built in": {"helper": module("helper", None)},
    }
    for case, extra in cases.items():
        _refused(D.UNBOUND_MODULE, D.check_process, {**bound, **extra})
    # a standard-library file under another name, a standard-library alias that is no module, and the
    # bound build's own Cython runtime modules, spec-less and file-less, pass
    D.check_process({**bound, "_sysconfigdata_probe": module("_sysconfigdata_probe", str(stdlib / "json" / "__init__.py")),
                     "typing.io": object(), "cython_runtime": types.ModuleType("cython_runtime"),
                     "_cython_3_2_9": types.ModuleType("_cython_3_2_9")})
    # S4B-R1-2: provenance, not a name
    elsewhere = str(tmp_path / "_cython_1_2_3.py")
    disguised = types.ModuleType("_cython_3_2_9")
    disguised.__spec__ = importlib.machinery.ModuleSpec("_cython_3_2_9", None, origin=elsewhere)
    disguised.__spec__.has_location = True
    refusals = {
        "a source-backed module whose file is cleared": {"_cython_3_2_9": disguised},  # N8: under a known name
        "an unknown Cython runtime name": {"_cython_1_2_3": types.ModuleType("_cython_1_2_3")},
        "a Cython name with a spec": {"_cython_3_2_9": module("_cython_3_2_9", None)},
        "a built-in name made in Python": {"math": types.ModuleType("math")},
        "a file and an origin that disagree": {"helper": module("helper", str(stdlib / "json" / "__init__.py"), spec_origin=elsewhere)},
    }
    for case, extra in refusals.items():
        if case == "a file and an origin that disagree":
            extra["helper"].__spec__.has_location = True
        _refused(D.UNBOUND_MODULE, D.check_process, {**bound, **extra})


def test_every_file_the_r1_import_loads_is_bound() -> None:
    loaded = _json_out(_python(
        """
        import importlib, importlib.metadata, json, sys, sysconfig
        from pathlib import Path
        from btc_predictor.research import prospective_r1_drift as D
        for name in D.R1_MODULES:
            importlib.import_module(name)
        stdlib = Path(sysconfig.get_paths()["stdlib"]).resolve()
        package = (D.package_root() / "btc_predictor").resolve()
        owners = {}
        for distribution in importlib.metadata.distributions():
            base = Path(str(distribution.locate_file(""))).resolve()
            for listed in distribution.files or ():
                owners.setdefault(str((base / listed).resolve()), set()).add(distribution.metadata["Name"])
        found, hooks, unbound = set(), set(), []
        for name, module in sorted(sys.modules.items()):
            file = getattr(module, "__file__", None)
            if not file:
                continue  # a built-in, or a Cython runtime module living in its extension's own file
            path = Path(file).resolve()
            if path.is_relative_to(package) or (path.is_relative_to(stdlib) and "site-packages" not in path.parts):
                continue  # the bound first-party tree, or the standard library under its tree digest
            if path.name in D.FROZEN_RUNTIME["startup_hooks"]:
                hooks.add(path.name)
                continue
            if str(path) not in owners:
                unbound.append(name)
            found |= owners.get(str(path), set())
        print(json.dumps({"found": sorted(found), "hooks": sorted(hooks), "unbound": unbound}))
        """,
        cwd=ROOT,
    ))
    assert loaded["unbound"] == []
    assert tuple(loaded["found"]) == D.RUNTIME_DISTRIBUTIONS  # each a loaded file's own distribution
    assert set(loaded["hooks"]) <= set(D.FROZEN_RUNTIME["startup_hooks"])


# --------------------------------------------------------------------------- #
# H. The manifest and the contract
# --------------------------------------------------------------------------- #


def test_the_values_are_bound_in_the_launched_process_and_a_changed_value_refuses(monkeypatch) -> None:
    # Q54: each closure module's values as frozen, verified in the launched process
    code, manifest = _launch(ROOT)
    assert code == 0 and manifest["values"] == D.VALUES_SHA256 and set(D.VALUES_SHA256) == set(D.CLOSURE_MODULES)
    # in this process: hold the frozen digests to what it loaded, then change one value in memory
    monkeypatch.setattr(D, "VALUES_SHA256", D.values_manifest())
    D.check_values()
    monkeypatch.setattr(flow_owner, "FIVE_DAY_ETF_FLOW_WINDOW_DAYS", 6)  # the ETF lookback, in memory only
    info = _refused(D.VALUES_CHANGED, D.check_values)
    assert "btc_predictor.features.flow" in info.detail
    monkeypatch.undo()
    monkeypatch.setattr(D, "VALUES_SHA256", D.values_manifest())
    from btc_predictor.features import rolling
    assert rolling.rolling_zscore.__kwdefaults__ == {"min_periods": None, "sample": False}
    monkeypatch.setattr(rolling.rolling_zscore, "__kwdefaults__", {"min_periods": None, "sample": True})  # an effective default
    info = _refused(D.VALUES_CHANGED, D.check_values)
    assert "btc_predictor.features.rolling" in info.detail


def test_a_changed_table_definition_in_memory_refuses(monkeypatch) -> None:
    from btc_predictor.db import raw

    # NR1-1: a table's columns, types, precision and scale are material values
    monkeypatch.setattr(D, "VALUES_SHA256", D.values_manifest())
    column_type = raw.funding_rates.c.funding_rate.type
    assert (column_type.precision, column_type.scale) == (38, 18)
    monkeypatch.setattr(column_type, "scale", 6)
    info = _refused(D.VALUES_CHANGED, D.check_values)
    assert "btc_predictor.db.raw" in info.detail
    form = D._canonical_value(raw.funding_rates, ROOT)
    # the column's type form holds the changed scale (NR7-1: by every attribute, not by its repr; NS2-2: every
    # attribute of the table and the column)
    assert form[0] == "sqlalchemy.schema" and form[1] == ["sqlalchemy.sql.schema.Table", "named"]
    columns = {dict(column[2])["key"][3][1]: dict(column[2]) for column in dict(form[2])["_columns"]}  # the key's plain text
    assert columns["funding_rate"]["type"][0] == "sqlalchemy.type"
    assert ["scale", ["int", "6"]] in columns["funding_rate"]["type"][2]
    monkeypatch.undo()
    # NR2-1: the table's current name, which admission reads, though SQLAlchemy keeps its fullname
    monkeypatch.setattr(D, "VALUES_SHA256", D.values_manifest())
    fullname = raw.funding_rates.fullname
    monkeypatch.setattr(raw.funding_rates, "name", "renamed_rates")
    assert raw.funding_rates.fullname == fullname
    info = _refused(D.VALUES_CHANGED, D.check_values)
    assert "btc_predictor.db.raw" in info.detail


def test_a_reference_replaced_in_memory_refuses(monkeypatch) -> None:
    import math

    from btc_predictor.quant import arrays

    # NR2-2: a module-level callable, an imported built-in, by identity
    monkeypatch.setattr(D, "VALUES_SHA256", D.values_manifest())
    assert arrays.fsum is math.fsum
    monkeypatch.setattr(arrays, "fsum", math.prod)
    info = _refused(D.VALUES_CHANGED, D.check_values)
    assert "btc_predictor.quant.arrays" in info.detail
    monkeypatch.undo()
    # an imported Python function, by its qualified name, first line and code
    monkeypatch.setattr(D, "VALUES_SHA256", D.values_manifest())
    original = trim_owner.decision_greater_equal

    def decision_greater_equal(*args, **kwargs):
        return original(*args, **kwargs)

    decision_greater_equal.__module__, decision_greater_equal.__qualname__ = original.__module__, original.__qualname__
    monkeypatch.setattr(trim_owner, "decision_greater_equal", decision_greater_equal)
    info = _refused(D.VALUES_CHANGED, D.check_values)
    assert "btc_predictor.signals.trim" in info.detail


def test_a_functions_code_constant_changed_in_memory_refuses(monkeypatch) -> None:
    from btc_predictor.quant import comparisons

    # NR3-1, NR3-3: the same name, first line and bytecode, one constant changed
    monkeypatch.setattr(D, "VALUES_SHA256", D.values_manifest())
    function = comparisons.decision_greater_equal
    code = function.__code__
    index = next(i for i, constant in enumerate(code.co_consts) if isinstance(constant, str))
    constants = list(code.co_consts)
    constants[index] = constants[index] + " (changed)"
    changed = code.replace(co_consts=tuple(constants))
    assert (changed.co_code, changed.co_firstlineno, changed.co_qualname) == (code.co_code, code.co_firstlineno, code.co_qualname)
    monkeypatch.setattr(function, "__code__", changed)
    info = _refused(D.VALUES_CHANGED, D.check_values)
    assert "btc_predictor.quant.comparisons" in info.detail


def test_a_class_member_or_a_code_exception_table_changed_in_memory_refuses(monkeypatch) -> None:
    from btc_predictor.portfolio import state_machine
    from btc_predictor.quant import arrays

    # NR4-1: a property getter, and a class constant, are members the class binds
    monkeypatch.setattr(D, "VALUES_SHA256", D.values_manifest())
    assert isinstance(vars(state_machine.PositionLifecycle)["is_terminal"], property)
    monkeypatch.setattr(state_machine.PositionLifecycle, "is_terminal", property(lambda self: True))
    info = _refused(D.VALUES_CHANGED, D.check_values)
    assert "btc_predictor.portfolio.state_machine" in info.detail
    monkeypatch.undo()
    monkeypatch.setattr(D, "VALUES_SHA256", D.values_manifest())
    monkeypatch.setattr(state_machine.PositionLifecycle, "A_LATER_CLASS_CONSTANT", 1, raising=False)
    info = _refused(D.VALUES_CHANGED, D.check_values)
    assert "btc_predictor.portfolio.state_machine" in info.detail
    monkeypatch.undo()
    # NR4-2: the exception table, everything else of the code unchanged
    monkeypatch.setattr(D, "VALUES_SHA256", D.values_manifest())
    code = arrays.as_float64_array.__code__
    assert code.co_exceptiontable
    changed = code.replace(co_exceptiontable=b"")
    assert (changed.co_code, changed.co_consts, changed.co_firstlineno) == (code.co_code, code.co_consts, code.co_firstlineno)
    monkeypatch.setattr(arrays.as_float64_array, "__code__", changed)
    info = _refused(D.VALUES_CHANGED, D.check_values)
    assert "btc_predictor.quant.arrays" in info.detail


def test_a_dataclass_field_mapping_or_an_imported_class_changed_in_memory_refuses(monkeypatch) -> None:
    from btc_predictor.backtest import costs
    from btc_predictor.data import etf_flows

    # NR5-1: the field mapping's keys, which R1's replay reads, are bound with the fields
    monkeypatch.setattr(D, "VALUES_SHA256", D.values_manifest())
    fields = dict(etf_flows.EtfFlow.__dataclass_fields__)
    first = next(iter(fields))
    renamed = {("renamed" if key == first else key): field for key, field in fields.items()}
    monkeypatch.setattr(etf_flows.EtfFlow, "__dataclass_fields__", renamed)
    info = _refused(D.VALUES_CHANGED, D.check_values)
    assert "btc_predictor.data.etf_flows" in info.detail
    monkeypatch.undo()
    # NR5-2: an imported class must be the very class its name names
    monkeypatch.setattr(D, "VALUES_SHA256", D.values_manifest())
    original = costs.StrategyConfig
    substitute = type(original.__name__, (), {})
    substitute.__module__, substitute.__qualname__ = original.__module__, original.__qualname__
    monkeypatch.setattr(costs, "StrategyConfig", substitute)
    info = _refused(D.VALUES_CHANGED, D.check_values)
    assert "btc_predictor.backtest.costs" in info.detail
    assert D._identity(original) == "named" and D._identity(substitute) == "unnamed"


def test_a_function_s_globals_or_an_instance_s_class_changed_in_memory_refuses(monkeypatch) -> None:
    import types

    from btc_predictor.features import flow
    from btc_predictor.quant import comparisons

    # NR6-1: the same code, name and defaults, reading another namespace
    monkeypatch.setattr(D, "VALUES_SHA256", D.values_manifest())
    original = flow._flow_score_interpretation
    namespace = dict(vars(flow))
    substitute = types.FunctionType(original.__code__, namespace, original.__name__, original.__defaults__, original.__closure__)
    substitute.__qualname__, substitute.__module__, substitute.__kwdefaults__ = original.__qualname__, original.__module__, original.__kwdefaults__
    monkeypatch.setattr(flow, "_flow_score_interpretation", substitute)
    assert D._identity(substitute) == "named" and D._globals_identity(substitute) == "foreign"
    info = _refused(D.VALUES_CHANGED, D.check_values)
    assert "btc_predictor.features.flow" in info.detail
    monkeypatch.undo()
    # ... and a foreign namespace is bound by the names the code reads
    form = D._reference_form
    namespace = dict(vars(flow))
    first = types.FunctionType(original.__code__, namespace, original.__name__)
    before = form(first, ROOT)
    read = sorted(name for name in D._code_names(original.__code__) if name in namespace and callable(namespace[name]))
    assert read
    namespace[read[0]] = lambda *args, **kwargs: None
    assert form(first, ROOT) != before
    # NR6-2: a default that is an instance of a distinct class under the same qualified name
    monkeypatch.setattr(D, "VALUES_SHA256", D.values_manifest())
    real = comparisons.DEFAULT_DECISION_TOLERANCE
    fake_class = type("DecisionTolerance", (), {"__slots__": ()})
    fake_class.__module__, fake_class.__qualname__ = type(real).__module__, type(real).__qualname__
    fake = dataclasses_like(fake_class, real)
    assert D._canonical_value(fake, ROOT) != D._canonical_value(real, ROOT)
    monkeypatch.setitem(comparisons.decision_compare.__kwdefaults__, "tolerance", fake)
    info = _refused(D.VALUES_CHANGED, D.check_values)
    assert "btc_predictor.quant.comparisons" in info.detail


def dataclasses_like(fake_class, real):
    """A frozen dataclass instance of ``fake_class`` carrying ``real``'s field values."""

    import dataclasses

    names = [field.name for field in dataclasses.fields(real)]
    made = dataclasses.make_dataclass(fake_class.__name__, names, frozen=True)
    made.__module__, made.__qualname__ = fake_class.__module__, fake_class.__qualname__
    return made(**{name: getattr(real, name) for name in names})


def test_a_column_type_of_a_class_borrowing_its_name_refuses(monkeypatch) -> None:
    from sqlalchemy.sql.type_api import TypeEngine

    from btc_predictor.db import raw

    # NR7-1: the same module, name and repr as the column's own Numeric type, another class
    monkeypatch.setattr(D, "VALUES_SHA256", D.values_manifest())
    column = raw.funding_rates.c.funding_rate
    real = column.type

    class Numeric(TypeEngine):
        def __init__(self, precision=None, scale=None):
            self.precision, self.scale = precision, scale

    Numeric.__module__ = type(real).__module__
    substitute = Numeric(precision=real.precision, scale=real.scale)
    assert repr(substitute) == repr(real)
    monkeypatch.setattr(column, "type", substitute)
    info = _refused(D.VALUES_CHANGED, D.check_values)
    assert "btc_predictor.db.raw" in info.detail
    monkeypatch.undo()
    # and the type's every attribute: a changed scale under the same class
    monkeypatch.setattr(D, "VALUES_SHA256", D.values_manifest())
    monkeypatch.setattr(real, "asdecimal", not real.asdecimal)
    info = _refused(D.VALUES_CHANGED, D.check_values)
    assert "btc_predictor.db.raw" in info.detail


def test_an_absolute_path_and_a_relative_one_never_share_a_form(monkeypatch) -> None:
    from btc_predictor.config import strategy

    # NS2-1: the default configuration's path made relative, with the same components
    form = D._canonical_value
    assert form(ROOT / "config" / "x.toml", ROOT) != form(Path("config/x.toml"), ROOT)
    assert form(Path("/elsewhere/x.toml"), ROOT) != form(Path("elsewhere/x.toml"), ROOT)
    monkeypatch.setattr(D, "VALUES_SHA256", D.values_manifest())
    path = strategy.DEFAULT_STRATEGY_CONFIG_PATH
    assert path.is_absolute() and path.is_relative_to(ROOT)
    monkeypatch.setattr(strategy, "DEFAULT_STRATEGY_CONFIG_PATH", path.relative_to(ROOT))
    info = _refused(D.VALUES_CHANGED, D.check_values)
    assert "btc_predictor.config.strategy" in info.detail


def test_a_schema_object_is_bound_by_every_attribute(monkeypatch) -> None:
    from sqlalchemy.sql.elements import quoted_name

    from btc_predictor.db import raw

    table = raw.funding_rates
    check = next(item for item in table.constraints if type(item).__name__ == "CheckConstraint")
    # NS2-2: the rule that decides whether the constraint's DDL is emitted
    monkeypatch.setattr(D, "VALUES_SHA256", D.values_manifest())
    assert check._create_rule is None
    monkeypatch.setattr(check, "_create_rule", lambda compiler: False)
    info = _refused(D.VALUES_CHANGED, D.check_values)
    assert "btc_predictor.db.raw" in info.detail
    monkeypatch.undo()
    # a dialect option set on a constraint, and an attribute no form named
    monkeypatch.setattr(D, "VALUES_SHA256", D.values_manifest())
    monkeypatch.setattr(check, "deferrable", True)
    info = _refused(D.VALUES_CHANGED, D.check_values)
    assert "btc_predictor.db.raw" in info.detail
    monkeypatch.undo()
    # a quoted name's quoting
    form = D._canonical_value
    assert form(quoted_name("x", True), ROOT) != form(quoted_name("x", False), ROOT) != form(quoted_name("x", None), ROOT)
    # a cache SQLAlchemy fills must agree with its source
    column = next(iter(table.columns))
    other = next(c for c in raw.open_interest.columns)
    monkeypatch.setattr(column, "proxy_set", frozenset({other}), raising=False)
    info = _refused(D.VALUES_CHANGED, D.values_manifest)
    assert "disagrees with its source" in info.detail


def test_a_table_used_before_the_check_and_its_caches_refuse() -> None:
    # NS2R1-1: a cache SQLAlchemy fills as a table is used is bound by its presence. In a fresh process the
    # frozen digests hold; once a table is used before the check, they refuse, and so does a cache replaced in
    # memory, since none is present when the launched process binds its values
    result = _json_out(_python(
        """
        import importlib, json
        import sqlalchemy
        from sqlalchemy.dialects import sqlite
        from btc_predictor.research import prospective_r1_drift as D
        for name in D.CLOSURE_MODULES:
            importlib.import_module(name)
        fresh = D.values_manifest() == D.VALUES_SHA256
        from btc_predictor.db import raw
        column = raw.funding_rates.c.available_at
        assert "comparator" not in vars(column)
        str(sqlalchemy.select(raw.funding_rates).where(column <= sqlalchemy.literal(1)).compile(dialect=sqlite.dialect()))
        used = D.values_manifest()
        print(json.dumps({"fresh": fresh, "cached": "comparator" in vars(column),
                          "changed": sorted(name for name in used if used[name] != D.VALUES_SHA256[name])}))
        """,
        cwd=ROOT,
    ))
    assert result["fresh"] is True and result["cached"] is True
    assert "btc_predictor.db.raw" in result["changed"]


def test_a_column_collection_disagreeing_with_its_entries_refuses(monkeypatch) -> None:
    from btc_predictor.db import raw

    # NS2R1-2: the keyed lookup made to return another column, the order and the parent unchanged
    monkeypatch.setattr(D, "VALUES_SHA256", D.values_manifest())
    collection = raw.funding_rates._columns
    other = raw.funding_rates.c.observation_time
    monkeypatch.setitem(collection._index, "available_at", ("available_at", other))
    assert raw.funding_rates.c["available_at"] is other and raw.funding_rates.c._parent is collection
    info = _refused(D.VALUES_CHANGED, D.values_manifest)
    assert "disagrees with its entries" in info.detail


def test_a_comparator_cache_alone_refuses() -> None:
    # NS2R1R2-4: only the comparator, isolated from the record SQLAlchemy keeps of its caches
    result = _json_out(_python(
        """
        import importlib, json
        from btc_predictor.research import prospective_r1_drift as D
        for name in D.CLOSURE_MODULES:
            importlib.import_module(name)
        from btc_predictor.db import raw
        column = raw.funding_rates.c.available_at
        before = set(vars(column))
        column.comparator
        added = sorted(set(vars(column)) - before)
        del vars(column)["_memoized_keys"]  # the record of caches restored, the comparator kept
        with_comparator = D.values_manifest()["btc_predictor.db.raw"] != D.VALUES_SHA256["btc_predictor.db.raw"]
        del vars(column)["comparator"]
        restored = D.values_manifest() == D.VALUES_SHA256
        print(json.dumps({"added": added, "with_comparator": with_comparator, "restored": restored}))
        """,
        cwd=ROOT,
    ))
    assert result == {"added": ["_memoized_keys", "comparator"], "with_comparator": True, "restored": True}


def test_a_collection_key_or_a_partial_proxy_index_refuses(monkeypatch) -> None:
    from btc_predictor.db import raw

    table = raw.funding_rates
    collection = table._columns
    # NS2R1R2-1: an entry under another key, its keyed lookup made consistent with it
    monkeypatch.setattr(D, "VALUES_SHA256", D.values_manifest())
    position, (key, column, metrics) = next((i, entry) for i, entry in enumerate(collection._collection) if entry[0] == "available_at")
    original = collection._collection[position]
    collection._collection[position] = ("renamed", column, metrics)  # a list: restored by hand below
    try:
        monkeypatch.delitem(collection._index, key)
        monkeypatch.setitem(collection._index, "renamed", ("renamed", column))
        monkeypatch.setitem(collection._index, position, ("renamed", column))
        info = _refused(D.VALUES_CHANGED, D.values_manifest)
        assert "holds available_at under renamed" in info.detail
    finally:
        collection._collection[position] = original
        monkeypatch.undo()
    # a proxy index filled, then partly emptied
    assert table.corresponding_column(table.alias().c.available_at) is table.c.available_at  # fills the proxy index
    assert len(collection._proxy_index) == len(collection._collection)
    monkeypatch.setattr(D, "VALUES_SHA256", D.values_manifest())
    monkeypatch.delitem(collection._proxy_index, table.c.available_at)
    info = _refused(D.VALUES_CHANGED, D.values_manifest)
    assert "disagrees with its entries" in info.detail


def test_dialect_options_made_by_another_factory_refuse(monkeypatch) -> None:
    from btc_predictor.db import raw

    # NS2R1R2-2: the empty options' factory, which makes a dialect's defaults on first read
    column = raw.funding_rates.c.funding_rate
    options = column.dialect_options
    monkeypatch.setattr(D, "VALUES_SHA256", D.values_manifest())
    monkeypatch.setattr(options, "creator", lambda dialect: options.creator(dialect))
    info = _refused(D.VALUES_CHANGED, D.values_manifest)
    assert "dialect options are not made by its class" in info.detail


def test_a_foreign_key_resolved_outside_its_metadata_refuses(monkeypatch) -> None:
    import sqlalchemy

    # NS2R1R2-3: a separately built table with the same names, another SQL column name
    key = next(
        element for name in D.CLOSURE_MODULES for value in vars(importlib.import_module(name)).values()
        if type(value) is sqlalchemy.Table for constraint in value.constraints for element in getattr(constraint, "elements", ())
        if "column" in vars(element)
    )
    target = vars(key)["column"]
    lookalike = sqlalchemy.Table(
        target.table.name, sqlalchemy.MetaData(), sqlalchemy.Column("another_name", target.type, key=target.key),
        schema=target.table.schema,
    )
    assert lookalike.fullname == target.table.fullname and lookalike.c[target.key].name != target.name
    monkeypatch.setitem(vars(key), "column", lookalike.c[target.key])
    info = _refused(D.VALUES_CHANGED, D.values_manifest)
    assert "column disagrees with its source" in info.detail


def test_a_class_s_and_a_function_s_public_attributes_are_bound(monkeypatch) -> None:
    import functools

    from btc_predictor.data import derivatives
    from btc_predictor.quant import arrays

    # NS2R1R4-1: a class's simple name, which R1's SQL projection contract records
    monkeypatch.setattr(D, "VALUES_SHA256", D.values_manifest())
    assert derivatives.FundingRate.__name__ == "FundingRate"
    derivatives.FundingRate.__name__ = "ReviewFundingRate"  # a type's name cannot be deleted: restored by hand
    try:
        info = _refused(D.VALUES_CHANGED, D.check_values)
        assert "btc_predictor.data.derivatives" in info.detail
    finally:
        derivatives.FundingRate.__name__ = "FundingRate"
    monkeypatch.undo()
    # NS2R1R4-2: a function's annotations, docstring, simple name and attribute dict
    for part, changed in (("__annotations__", {**arrays.as_float64_array.__annotations__, "return": "int"}),
                          ("__doc__", "another docstring"), ("__name__", "another_name")):
        monkeypatch.setattr(D, "VALUES_SHA256", D.values_manifest())
        monkeypatch.setattr(arrays.as_float64_array, part, changed)
        info = _refused(D.VALUES_CHANGED, D.check_values)
        assert "btc_predictor.quant.arrays" in info.detail, part
        monkeypatch.undo()
    monkeypatch.setattr(D, "VALUES_SHA256", D.values_manifest())
    monkeypatch.setattr(arrays.as_float64_array, "an_attribute", 1, raising=False)
    info = _refused(D.VALUES_CHANGED, D.check_values)
    assert "btc_predictor.quant.arrays" in info.detail
    monkeypatch.undo()
    # a cached property's attribute name, and a property's docstring
    def getter(self):
        return 1

    first, second = functools.cached_property(getter), functools.cached_property(getter)
    first.__set_name__(object, "one")
    second.__set_name__(object, "two")
    assert D._member_form(first, object, ROOT, 0) != D._member_form(second, object, ROOT, 0)
    assert D._member_form(property(getter, doc="a"), object, ROOT, 0) != D._member_form(property(getter, doc="b"), object, ROOT, 0)


def test_a_package_path_must_be_its_own_directory(monkeypatch) -> None:
    from btc_predictor import quant

    # NS2R1R4-3: a package's __path__, checked rather than only claimed
    monkeypatch.setitem(vars(quant), "__path__", [*quant.__path__, str(ROOT)])
    info = _refused(D.VALUES_CHANGED, D.values_manifest)
    assert "package path is not its own directory" in info.detail
    monkeypatch.undo()
    # NS2R1R5-2: the same directory as a path object, which the standard finder does not search
    monkeypatch.setitem(vars(quant), "__path__", [Path(entry) for entry in quant.__path__])
    info = _refused(D.VALUES_CHANGED, D.values_manifest)
    assert "package path is not its own directory" in info.detail


def test_a_name_of_another_text_class_refuses(monkeypatch) -> None:
    from btc_predictor.data import derivatives
    from btc_predictor.quant import arrays

    # NS2R1R6-1: the same text, of a string subclass, in a class's and a function's names
    class Text(str):
        pass

    derivatives.FundingRate.__name__ = Text("FundingRate")  # a type's name cannot be deleted: restored by hand
    try:
        info = _refused(D.VALUES_CHANGED, D.values_manifest)
        assert "text of another class" in info.detail
    finally:
        derivatives.FundingRate.__name__ = "FundingRate"
    for part in ("__name__", "__qualname__"):
        monkeypatch.setattr(arrays.as_float64_array, part, Text(getattr(arrays.as_float64_array, part)))
        info = _refused(D.VALUES_CHANGED, D.values_manifest)
        assert "text of another class" in info.detail, part
        monkeypatch.undo()
    monkeypatch.setitem(vars(arrays), Text("an_attribute"), 1)
    info = _refused(D.VALUES_CHANGED, D.values_manifest)
    assert "text of another class" in info.detail
    monkeypatch.undo()
    # NS2R1R7-1: an imported module's name, the module itself unchanged
    held = next(value for value in vars(arrays).values() if isinstance(value, type(arrays)) and not value.__name__.startswith("btc_predictor"))
    monkeypatch.setattr(held, "__name__", Text(held.__name__))
    info = _refused(D.VALUES_CHANGED, D.values_manifest)
    assert "text of another class" in info.detail
    monkeypatch.undo()
    # and the other names a form writes as text: an enum member's and a pattern's
    import enum
    import re

    member = enum.Enum("Kind", ["ONE"]).ONE
    monkeypatch.setattr(member, "_name_", Text("ONE"))
    _refused(D.VALUES_CHANGED, D._canonical_value, member, ROOT)
    _refused(D.VALUES_CHANGED, D._canonical_value, re.compile(Text("a")), ROOT)
    # NS2R1R8-1: a class in a closure class's method resolution order, by its qualified name
    from sqlalchemy.inspection import Inspectable

    from btc_predictor.db import base

    assert Inspectable in base.Base.__mro__
    original = Inspectable.__qualname__
    Inspectable.__qualname__ = Text(original)  # a type's name cannot be deleted: restored by hand
    try:
        info = _refused(D.VALUES_CHANGED, D.values_manifest)
        assert "text of another class" in info.detail
    finally:
        Inspectable.__qualname__ = original


def test_a_package_path_present_exactly_for_a_package(monkeypatch) -> None:
    from btc_predictor import quant
    from btc_predictor.quant import arrays

    # NS2R1R6-2: a package's path removed while its spec still names search locations, and a module made
    # to look like a package
    monkeypatch.delitem(vars(quant), "__path__")
    info = _refused(D.VALUES_CHANGED, D.values_manifest)
    assert "package path disagrees with its spec" in info.detail
    monkeypatch.undo()
    monkeypatch.setitem(vars(arrays), "__path__", [str(Path(arrays.__file__).parent)])
    info = _refused(D.VALUES_CHANGED, D.values_manifest)
    assert "package path disagrees with its spec" in info.detail


def test_a_function_s_metadata_is_read_as_it_is(monkeypatch) -> None:
    from btc_predictor.quant import arrays, rolling

    # NS2R1R5-1: the same items in a container of another class, never copied away before binding
    class Annotations(dict):
        pass

    monkeypatch.setattr(D, "VALUES_SHA256", D.values_manifest())
    monkeypatch.setattr(arrays.as_float64_array, "__annotations__", Annotations(arrays.as_float64_array.__annotations__))
    info = _refused(D.VALUES_CHANGED, D.check_values)
    assert "the container subclass" in info.detail
    monkeypatch.undo()
    assert rolling.rolling_zscore.__kwdefaults__
    monkeypatch.setattr(D, "VALUES_SHA256", D.values_manifest())
    monkeypatch.setattr(rolling.rolling_zscore, "__kwdefaults__", Annotations(rolling.rolling_zscore.__kwdefaults__))
    info = _refused(D.VALUES_CHANGED, D.check_values)
    assert "the container subclass" in info.detail


def test_a_dtype_is_bound_by_its_metadata_too(monkeypatch) -> None:
    import numpy as np

    from btc_predictor import quant
    from btc_predictor.quant import arrays

    # NS2R1R3-1: a float64 dtype made with public metadata, put in place of the owner's and its re-export
    form = D._canonical_value
    plain, marked = np.dtype("float64"), np.dtype("float64", metadata={"unit": "usd"})
    assert str(plain) == str(marked) and form(plain, ROOT) != form(marked, ROOT)
    assert form(np.zeros(2, dtype=plain), ROOT) != form(np.zeros(2, dtype=marked), ROOT)
    monkeypatch.setattr(D, "VALUES_SHA256", D.values_manifest())
    assert arrays.FLOAT_DTYPE.metadata is None
    monkeypatch.setattr(arrays, "FLOAT_DTYPE", marked)
    monkeypatch.setattr(quant, "FLOAT_DTYPE", marked, raising=False)
    info = _refused(D.VALUES_CHANGED, D.check_values)
    assert "btc_predictor.quant.arrays" in info.detail


def test_a_module_s_double_underscore_names_are_bound(monkeypatch) -> None:
    from btc_predictor import quant
    from btc_predictor.features import flow

    # NS2R1R3-2: an export list and a module's annotations, changed in memory
    monkeypatch.setattr(D, "VALUES_SHA256", D.values_manifest())
    monkeypatch.setattr(quant, "__all__", [*quant.__all__, "an_extra_name"])
    info = _refused(D.VALUES_CHANGED, D.check_values)
    assert "'btc_predictor.quant'" in info.detail
    monkeypatch.undo()
    annotated = next(importlib.import_module(name) for name in D.CLOSURE_MODULES if "__annotations__" in vars(importlib.import_module(name)))
    monkeypatch.setattr(D, "VALUES_SHA256", D.values_manifest())
    monkeypatch.setitem(vars(annotated)["__annotations__"], "an_extra_name", "int")
    info = _refused(D.VALUES_CHANGED, D.check_values)
    assert annotated.__name__ in info.detail
    monkeypatch.undo()
    # the import system's records: the builtins must be the interpreter's, the loader the spec's
    monkeypatch.setitem(vars(flow), "__builtins__", dict(vars(flow)["__builtins__"]))
    info = _refused(D.VALUES_CHANGED, D.values_manifest)
    assert "builtins are not the interpreter's" in info.detail
    monkeypatch.undo()
    monkeypatch.setitem(vars(flow), "__loader__", object())
    info = _refused(D.VALUES_CHANGED, D.values_manifest)
    assert "loader is not its spec's" in info.detail


def test_dialect_options_are_bound_with_their_effective_defaults(monkeypatch) -> None:
    from btc_predictor.db import raw

    # NS2R1-3: a dialect's options read, then an effective default changed in memory
    column = raw.funding_rates.c.funding_rate
    column.dialect_options["sqlite"]  # SQLAlchemy creates the entry, with the dialect's defaults, on this read
    monkeypatch.setattr(D, "VALUES_SHA256", D.values_manifest())
    defaults = column.dialect_options["sqlite"]._defaults
    assert defaults["on_conflict_not_null"] is None
    monkeypatch.setitem(defaults, "on_conflict_not_null", "FAIL")
    info = _refused(D.VALUES_CHANGED, D.check_values)
    assert "btc_predictor.db.raw" in info.detail


def test_the_primary_key_reference_must_be_the_primary_key_constraint(monkeypatch) -> None:
    from btc_predictor.db import raw

    # NS2R1-4: another constraint of the same table in the primary-key reference
    table = raw.funding_rates
    check = next(item for item in table.constraints if type(item).__name__ == "CheckConstraint")
    monkeypatch.setitem(vars(table), "primary_key", check)
    info = _refused(D.VALUES_CHANGED, D.values_manifest)
    assert "primary_key disagrees with its source" in info.detail


def test_the_closure_values_census_is_exactly_the_recorded_one() -> None:
    # NS2-4: the census the record gives, counted over the serialized forms of every closure module, in a
    # fresh process as the launched process binds them
    counts = _json_out(_python(
        """
        import importlib, json
        from btc_predictor.research import prospective_r1_drift as D
        markers = {"named", "local", "unnamed", "interpreter", "derived"}
        counts = {}

        def count(key):
            counts[key] = counts.get(key, 0) + 1

        def walk(form):
            if not isinstance(form, list):
                return
            if len(form) == 2 and all(isinstance(part, str) for part in form) and form[1] in markers and "." in form[0]:
                count("class " + form[1])
            if form and isinstance(form[0], str):
                tag = form[0]
                if tag == "module" and len(form) == 4:
                    count("module " + form[2])
                elif tag == "type alias":
                    count("type alias " + form[4])
                elif tag == "special form":
                    count("special form " + form[3])
                elif tag == "ufunc":
                    count("ufunc " + form[3])
                elif tag == "descriptor":
                    count(f"descriptor own {form[3]}")
                elif tag == "sqlalchemy.dispatch":
                    count("dispatch with listeners")
                elif tag == "sqlalchemy.schema":
                    count("schema " + form[1][0].rsplit(".", 1)[1])
                elif tag == "reference" and len(form) > 2 and isinstance(form[2], list) and len(form[2]) == 2 and all(isinstance(p, str) for p in form[2]):
                    count("function " + "/".join(form[2]))
                elif tag in ("cache filled", "dialect options"):
                    count(tag)
            for part in form:
                walk(part)

        for name in D.CLOSURE_MODULES:
            walk(D.module_values(importlib.import_module(name)))
        print(json.dumps(counts))
        """,
        cwd=ROOT,
    ))
    assert counts == CLOSURE_CENSUS


CLOSURE_CENSUS = {
    "class derived": 127, "class interpreter": 1195, "class named": 22136, "descriptor own True": 736,
    "dispatch with listeners": 793, "function local/home": 702, "function named/foreign": 352,
    "function named/home": 5947, "function unnamed/home": 5, "module loaded": 442, "schema CheckConstraint": 430,
    "schema Column": 1472, "schema ForeignKey": 170, "schema ForeignKeyConstraint": 85, "schema Index": 136,
    "schema PrimaryKeyConstraint": 104, "schema Table": 104, "schema UniqueConstraint": 30, "special form named": 66,
    "type alias named": 137, "ufunc scipy.special": 2,
}


def test_a_table_event_listener_added_in_memory_refuses(monkeypatch) -> None:
    from sqlalchemy import event

    from btc_predictor.db import raw

    monkeypatch.setattr(D, "VALUES_SHA256", D.values_manifest())

    def listener(target, connection, **kwargs):
        return None

    event.listen(raw.funding_rates, "after_create", listener)
    try:
        info = _refused(D.VALUES_CHANGED, D.check_values)
        assert "btc_predictor.db.raw" in info.detail
    finally:
        event.remove(raw.funding_rates, "after_create", listener)
    assert D.values_manifest() == D.VALUES_SHA256


def test_every_form_chosen_by_class_carries_the_exact_class() -> None:
    import types

    from btc_predictor.portfolio import state_machine
    from btc_predictor.quant import arrays

    form = D._canonical_value
    # a function-like object carrying a real function's code is not the function
    real = arrays.as_float64_array
    imitation = type("function", (), {"__call__": lambda self, *args: None})()
    for part in ("__code__", "__defaults__", "__kwdefaults__", "__closure__", "__globals__", "__module__", "__qualname__"):
        setattr(imitation, part, getattr(real, part))
    assert form(imitation, ROOT) != form(real, ROOT)
    # a subclass of property is not a property
    getter = vars(state_machine.PositionLifecycle)["is_open"]
    other = type("property", (property,), {})(getter.fget)
    assert D._member_form(other, state_machine.PositionLifecycle, ROOT, 0) != D._member_form(getter, state_machine.PositionLifecycle, ROOT, 0)
    # a container subclass has no form here, a first-party one included; a module stand-in is not the loaded module
    _refused(D.VALUES_CHANGED, form, type("tuple", (tuple,), {})((1,)), ROOT)
    _refused(D.VALUES_CHANGED, form, type("Pair", (tuple,), {"__module__": arrays.__name__})((1, 2)), ROOT)
    stand_in = types.ModuleType(arrays.__name__)
    assert form(stand_in, ROOT) != form(arrays, ROOT)
    # a union of a class borrowing a name, and a type alias, by what they are made of
    lookalike = type("Decimal", (), {})
    lookalike.__module__ = "decimal"
    import decimal

    assert form(decimal.Decimal | int, ROOT) != form(lookalike | int, ROOT)
    namespace: dict = {}
    exec("type Alias = int | str", namespace)
    first = form(namespace["Alias"], ROOT)
    exec("type Alias = int | bytes", namespace)
    assert first != form(namespace["Alias"], ROOT)


def test_an_imported_module_replaced_in_memory_refuses(monkeypatch) -> None:
    import types

    monkeypatch.setattr(D, "VALUES_SHA256", D.values_manifest())
    owner, attribute = next(
        (name, attribute) for name in D.CLOSURE_MODULES for attribute, value in sorted(vars(importlib.import_module(name)).items())
        if isinstance(value, types.ModuleType) and value.__name__ != f"{name}.{attribute}"
    )
    module = importlib.import_module(owner)
    monkeypatch.setattr(module, attribute, types.ModuleType(getattr(module, attribute).__name__))
    info = _refused(D.VALUES_CHANGED, D.check_values)
    assert owner in info.detail
    monkeypatch.undo()
    # a package's record of a loaded submodule is the import system's; a stand-in under its name is bound
    monkeypatch.setattr(D, "VALUES_SHA256", D.values_manifest())
    package = importlib.import_module("btc_predictor.quant")
    submodule = next(attribute for attribute, value in vars(package).items() if isinstance(value, types.ModuleType))
    monkeypatch.setattr(package, submodule, types.ModuleType(f"btc_predictor.quant.{submodule}"))
    info = _refused(D.VALUES_CHANGED, D.check_values)
    assert "'btc_predictor.quant'" in info.detail


def test_no_class_marker_in_the_closure_values_is_unresolved() -> None:
    # every exact-class marker of the current closure resolves: by name, as an interpreter type or as a
    # derived type; none is unnamed or local, so a class borrowing a name always changes the form
    markers = {"named", "local", "unnamed", "interpreter", "derived"}
    found: dict[str, int] = {}

    def walk(form) -> None:
        if isinstance(form, list):
            if len(form) == 2 and all(isinstance(part, str) for part in form) and form[1] in markers and "." in form[0]:
                found[form[1]] = found.get(form[1], 0) + 1
            for part in form:
                walk(part)

    for name in D.CLOSURE_MODULES:
        walk(D.module_values(importlib.import_module(name)))
    assert found.get("named", 0) > 0
    assert not found.get("unnamed") and not found.get("local")


def test_references_resolve_through_class_member_descriptors() -> None:
    # NR6-3: a property's getter, a static method's function and a generated method
    from btc_predictor.portfolio import state_machine

    getter = vars(state_machine.PositionLifecycle)["is_open"].fget
    assert D._identity(getter) == "named"
    assert D._identity(state_machine.PositionLifecycle.__init__) in {"named", "local"}
    assert D._identity(lambda: None) == "local"
    stray = type("PositionLifecycle", (), {})
    stray.__module__ = state_machine.__name__
    assert D._identity(stray) == "unnamed"


def test_the_abc_registry_is_bound() -> None:
    # NR5-1: a subclass registered with an owner's ABC changes what isinstance answers; a fresh
    # process, since a registration cannot be undone
    result = _json_out(_python(
        """
        import importlib, json, sys
        from btc_predictor.research import prospective_r1_drift as D
        for name in D.CLOSURE_MODULES:
            importlib.import_module(name)
        owners = [(name, value) for name in D.CLOSURE_MODULES for value in vars(sys.modules[name]).values()
                  if isinstance(value, type) and value.__module__ == name and "_abc_impl" in vars(value) and hasattr(value, "register")]
        name, abstract = owners[0]
        before = D.values_manifest()[name]
        registered = type("Registered", (), {})  # kept alive: the registry holds weak references
        abstract.register(registered)
        print(json.dumps({"module": name, "changed": D.values_manifest()[name] != before}))
        """,
        cwd=ROOT,
    ))
    assert result["changed"] is True


def test_bound_methods_partials_and_sentinels_have_exact_forms() -> None:
    import dataclasses
    import functools

    from btc_predictor.quant import comparisons

    form = D._canonical_value
    # NR4-3: a bound method by its receiver as well as its function
    first, second = _lifecycle("BTC-USD"), _lifecycle("ETH-USD")
    assert form(first.as_record, ROOT) != form(second.as_record, ROOT)
    assert form(first.as_record, ROOT)[0] == "bound"
    # a partial is bound by its function and its arguments, not refused
    partial = functools.partial(comparisons.decision_greater_equal, tolerance=comparisons.DEFAULT_DECISION_TOLERANCE)
    assert form(partial, ROOT)[0] == "partial"
    # NR4-4: only the stateless dataclass singletons are sentinels; a Field is bound by its state
    # (NR5-1), and another stateful dataclasses object refuses
    assert form(dataclasses.MISSING, ROOT) == ["sentinel", "dataclasses._MISSING_TYPE", "named"]
    assert form(dataclasses.field(default=1), ROOT)[0] == "dataclass field"
    assert form(dataclasses.field(default=1), ROOT) != form(dataclasses.field(default=2), ROOT)
    _refused(D.VALUES_CHANGED, form, dataclasses.InitVar(int), ROOT)


def _lifecycle(symbol: str):
    from btc_predictor.portfolio.state_machine import start_position_lifecycle

    return start_position_lifecycle(symbol=symbol, config_metadata=T3S.F.CONFIG.run_metadata())


def test_a_ufunc_or_the_sql_function_generator_replaced_in_memory_refuses(monkeypatch) -> None:
    from sqlalchemy import func

    from btc_predictor.data import generic_series
    from btc_predictor.quant import transforms

    # NR3-2: a ufunc by its name, arity and loops
    monkeypatch.setattr(D, "VALUES_SHA256", D.values_manifest())
    assert type(transforms.ndtr).__name__ == "ufunc"
    monkeypatch.setattr(transforms, "ndtr", transforms.expit)
    info = _refused(D.VALUES_CHANGED, D.check_values)
    assert "btc_predictor.quant.transforms" in info.detail
    monkeypatch.undo()
    # SQLAlchemy's function generator by its state
    monkeypatch.setattr(D, "VALUES_SHA256", D.values_manifest())
    assert generic_series.func is func
    monkeypatch.setattr(generic_series, "func", func.max)
    info = _refused(D.VALUES_CHANGED, D.check_values)
    assert "btc_predictor.data.generic_series" in info.detail


def test_the_canonical_value_form_is_exact_and_independent_of_order_and_place(tmp_path: Path) -> None:
    form = D._canonical_value
    assert form(0.1, ROOT) != form(0.1 + 1e-17, ROOT) or 0.1 == 0.1 + 1e-17
    assert form(0.1, ROOT) != form(0.30000000000000004 - 0.2, ROOT)
    assert form(Decimal("1.0"), ROOT) != form(Decimal("1.00"), ROOT) and form(1, ROOT) != form(True, ROOT)
    assert form(frozenset({"b", "a"}), ROOT) == form(frozenset({"a", "b"}), ROOT)
    assert form(ROOT / "btc_predictor" / "x.toml", ROOT) == ["path", ["pathlib.PosixPath", "named"], "in tree", "btc_predictor/x.toml"]
    assert form(tmp_path / "btc_predictor" / "x.toml", tmp_path) == form(ROOT / "btc_predictor" / "x.toml", ROOT)
    assert form(object(), ROOT) == ["sentinel", "builtins.object", "named"]
    # NR3-2: a value with no canonical form refuses; nothing is bound by its type alone
    import threading

    _refused(D.VALUES_CHANGED, form, threading.Lock(), ROOT)
    # NR1-2: independent of the ambient context, exact by kind, and refusing rather than collapsing
    plain = form(Decimal("1E+5"), ROOT)
    with decimal.localcontext(decimal.Context(capitals=0)):
        assert form(Decimal("1E+5"), ROOT) == plain
    import re

    text, raw_bytes = re.compile("61", re.ASCII), re.compile(b"a", re.ASCII)
    assert text.flags == raw_bytes.flags  # NR2-4: equal flags, so only the kind can tell them apart
    assert form(text, ROOT) != form(raw_bytes, ROOT)
    nested: list = []
    for _ in range(40):
        nested = [nested]
    _refused(D.VALUES_CHANGED, form, nested, ROOT)
    from sqlalchemy.sql.elements import quoted_name

    assert form(quoted_name("x", None), ROOT) != form("x", ROOT)


def test_the_environment_manifest_reproduces_and_the_contract_is_sealed() -> None:
    (code, first), (again, second) = _launch(ROOT), _launch(ROOT)
    assert code == again == 0 and first == second and first["schema_version"] == D.MANIFEST_VERSION
    body = {key: value for key, value in first.items() if key != "manifest_sha256"}
    assert first["manifest_sha256"] == _sha256(D._canonical(body))
    contract = D.drift_contract()
    assert contract == C._sealed({key: value for key, value in contract.items() if key != C.DIGEST_FIELD})
    assert contract["schema_version"] == D.DRIFT_CONTRACT_VERSION
    assert contract["reference_inventory"] == {module: list(names) for module, names in D.REFERENCE_INVENTORY.items()}
    assert contract["baseline_commit"] == D.BASELINE_COMMIT and len(contract["drift_table"]) == len(D.DRIFT_TABLE)
    # N4: every frozen table is sealed by the contract itself
    assert contract["values_sha256"] == D.VALUES_SHA256 and contract["r1_imports"] == {m: list(e) for m, e in D.R1_IMPORTS.items()}
    assert contract["startup_hook_environment"] == list(D.STARTUP_HOOK_ENVIRONMENT)
    assert contract["cython_runtime_modules"] == list(D.CYTHON_RUNTIME_MODULES)
