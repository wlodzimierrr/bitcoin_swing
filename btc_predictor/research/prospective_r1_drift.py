"""POSTP1-001V2R1 stage 4b: the drift inventory, the runtime binding and Decimal pinning.

Design references: Q4 and DR6 (the drift check binds the certified V1 tree ``946e393``
and the scientific closure), RR7 (the entry points, mixed modules taken whole, the
mutation controls), R2-7 (an enumerated inventory checked by a trace, and a reviewed
table of every difference), R3-7 (the runtime binding), and DR8 and RR9 (one frozen
Decimal context, the owner-local contexts verified at construction and replay).

- **The reference inventory** (R2-7) is the frozen set of first-party names R1's
  modules reference outside R1: each ``from <owner> import name`` and each attribute of
  an owner module imported under an alias. A static scan of R1's own modules must find
  exactly that set. A reference form the scan cannot enumerate (a plain import of a
  first-party module, a relative or star import, an owner module used other than by
  attribute, an owner attribute written, an owner module reached through or
  re-exported from another R1 module, the import machinery imported under another name,
  or dynamic code) refuses. Every use of the import machinery (``importlib``,
  ``sys.modules``, ``sys.path``, ``vars``) is frozen by its exact expression and site,
  this verifier's and the launcher's included (S4B-2); the census's companion lookup
  may only load R1 modules.
- **The closure** (Q4, RR7) is the static first-party import closure of R1's modules:
  every ``btc_predictor`` module any of them imports, recursively, at any level of the
  file, with each package whose ``__init__`` the import runs. R1's own modules are
  anchored separately, by their own hashes at the freeze. A module is taken whole, so a
  mixed module (the V1 corpus with its selectors, the raw table definitions) is bound
  in full. The closure is frozen and the scan must reproduce it. No closure module may
  import by name, so the static scan is complete (S4B-2).
- **The drift table** (R2-7): every closure file, and every bound configuration file,
  is compared with its bytes in ``946e393``. A file that differs, or did not exist
  there, must be listed in the reviewed table with its current digest, as not material
  with its reason or as material with the ticket that authorized it. An unlisted
  difference refuses, and so does a listed file whose digest moved.
- **The loaded tree**: every loaded closure and R1 module must have been loaded from
  its bound source file by the standard source loader, and every inventory name must
  resolve to an object defined in the closure.
- **The process** (S4B-1, S4B-6): construction and replay run in the corpus process
  started by ``prospective_r1_launch``, which pins the Decimal default before any
  first-party import. Every module that process has loaded must come from a bound file:
  the closure or R1, the interpreter's own tree (a standard-library name only from
  there), a bound distribution's verified files, or a bound startup hook.
- **The runtime** (R3-7): the interpreter by its real path, its SHA-256, ``sys.version``
  and its standard library's tree digest; the ``decimal`` implementation; NumPy, SciPy
  and SQLAlchemy, and every other distribution the closure loads, by version and the
  digest of its ``RECORD`` file's bytes, with every file ``RECORD`` lists with a hash
  verified against it and every loaded module under its names served from those
  verified files; the site-packages startup hooks; the interpreter flags that change
  semantics; and SQLite's library version. The ``decimal`` module's names must be the C
  implementation's own. Any mismatch refuses.
- **Decimal** (DR8, RR9): one frozen context, the interpreter default's own parameters.
  ``decimal.DefaultContext`` must hold it, because every owner context built at call
  time (``Context(prec=N)``) takes its other parameters from it. The two owner-local
  contexts built at import, the V1 corpus's and source integrity's, are verified
  against their frozen full parameters, and no other context may exist at module level
  in the loaded tree. Every public R1 callable runs inside the frozen context, so an
  ambient change cannot reach an owner invocation, and refuses when the default or an
  owner-local context has changed (S4B-4). The corpus process's launcher pins the
  default before any first-party module is imported (RR9, S4B-6).
- **The trace** (R2-7): the acceptance demonstration's calls from R1 into first-party
  code stay inside the inventory: a function by its inventory name, a method by its
  class's module, which must be an inventory module. A call belongs to R1 when the
  nearest first-party frame above it is R1's, whatever standard-library or third-party
  frames lie between (S4B-3).
"""

from __future__ import annotations

import _abc
import ast
import base64
import contextlib
import contextvars
import csv
import dataclasses
import decimal
import functools
import hashlib
import importlib
import importlib.machinery
import importlib.metadata
import inspect
import io
import json
import os
import sys
import sysconfig
import types
from collections.abc import Callable, Iterator, Mapping, Sequence
from pathlib import Path
from typing import Any, TypeVar, get_args, get_origin

DRIFT_CONTRACT_VERSION = "PROSPECTIVE_R1_DRIFT_RUNTIME_DECIMAL_V1"
MANIFEST_VERSION = "PROSPECTIVE_R1_ENVIRONMENT_MANIFEST_V1"

BASELINE_COMMIT = "946e393b9750aa775054ac49316c4e5465152966"
PACKAGE = "btc_predictor"
TEST_PACKAGE = "btc_predictor.tests"

CHANGE_MODIFIED = "MODIFIED"
CHANGE_ADDED = "ADDED"
NOT_MATERIAL = "NOT_MATERIAL"
MATERIAL = "MATERIAL"

# refusal reasons (DR8: each refusal test asserts its exact reason)
R1_MODULE_SET_CHANGED = "DRIFT_R1_MODULE_SET_CHANGED"
REFERENCE_FORM_UNSUPPORTED = "DRIFT_REFERENCE_FORM_UNSUPPORTED"
REFERENCE_INVENTORY_CHANGED = "DRIFT_REFERENCE_INVENTORY_CHANGED"
ENTRY_POINT_UNRESOLVED = "DRIFT_ENTRY_POINT_UNRESOLVED"
CLOSURE_CHANGED = "DRIFT_CLOSURE_CHANGED"
FILE_MISSING = "DRIFT_FILE_MISSING"
UNLISTED_DIFFERENCE = "DRIFT_UNLISTED_DIFFERENCE"
MODULE_ORIGIN = "DRIFT_MODULE_ORIGIN"
TRACE_OUTSIDE_INVENTORY = "DRIFT_TRACE_OUTSIDE_INVENTORY"
RUNTIME_MISMATCH = "RUNTIME_MISMATCH"
RUNTIME_RECORD_MISMATCH = "RUNTIME_RECORD_FILE_MISMATCH"
DECIMAL_DEFAULT_CHANGED = "DECIMAL_DEFAULT_CONTEXT_CHANGED"
DECIMAL_OWNER_CONTEXT_CHANGED = "DECIMAL_OWNER_CONTEXT_CHANGED"
DECIMAL_PIN_TOO_LATE = "DECIMAL_PIN_AFTER_OWNER_IMPORT"
DECIMAL_UNPINNED = "DECIMAL_ENTRY_POINT_UNPINNED"
DECIMAL_SCOPE_CHANGED = "DECIMAL_SCOPE_CONTEXT_CHANGED"
LAUNCH_REQUIRED = "DRIFT_LAUNCH_REQUIRED"
UNBOUND_MODULE = "DRIFT_UNBOUND_MODULE_LOADED"
VALUES_CHANGED = "DRIFT_VALUES_CHANGED"
REFUSAL_REASONS = (
    R1_MODULE_SET_CHANGED,
    REFERENCE_FORM_UNSUPPORTED,
    REFERENCE_INVENTORY_CHANGED,
    ENTRY_POINT_UNRESOLVED,
    CLOSURE_CHANGED,
    FILE_MISSING,
    UNLISTED_DIFFERENCE,
    MODULE_ORIGIN,
    TRACE_OUTSIDE_INVENTORY,
    RUNTIME_MISMATCH,
    RUNTIME_RECORD_MISMATCH,
    DECIMAL_DEFAULT_CHANGED,
    DECIMAL_OWNER_CONTEXT_CHANGED,
    DECIMAL_PIN_TOO_LATE,
    DECIMAL_UNPINNED,
    DECIMAL_SCOPE_CHANGED,
    LAUNCH_REQUIRED,
    UNBOUND_MODULE,
    VALUES_CHANGED,
)


class DriftRefused(BaseException):
    """The bound environment differs from the frozen one; ``reason`` names how.

    It derives from ``BaseException`` so that no owner's or adapter's ordinary exception
    handling (``except ValueError``, ``except Exception``) can turn a drift refusal into a
    typed scope refusal or an unholdable value: it always stops the construction or
    replay.
    """

    def __init__(self, reason: str, detail: str) -> None:
        if reason not in REFUSAL_REASONS:
            raise ValueError(f"unknown drift refusal reason {reason!r}")
        self.reason = reason
        self.detail = detail
        super().__init__(f"{reason}: {detail}")


# ---------------------------------------------------------------------------
# R1's own modules, anchored separately by their own hashes at the freeze
# ---------------------------------------------------------------------------

R1_PREFIX = "btc_predictor.research.prospective_r1_"
R1_MODULES: tuple[str, ...] = (
    "btc_predictor.research.prospective_integration_corpus_v2_r1",
    "btc_predictor.research.prospective_r1_acceptance",
    "btc_predictor.research.prospective_r1_bars",
    "btc_predictor.research.prospective_r1_calendar",
    "btc_predictor.research.prospective_r1_capture",
    "btc_predictor.research.prospective_r1_chronology",
    "btc_predictor.research.prospective_r1_composition",
    "btc_predictor.research.prospective_r1_drift",
    "btc_predictor.research.prospective_r1_etf",
    "btc_predictor.research.prospective_r1_launch",
    "btc_predictor.research.prospective_r1_ledger",
    "btc_predictor.research.prospective_r1_liquidation",
    "btc_predictor.research.prospective_r1_metrics",
    "btc_predictor.research.prospective_r1_reference",
    "btc_predictor.research.prospective_r1_sql",
)
VERIFIER_MODULE = "btc_predictor.research.prospective_r1_drift"
LAUNCHER_MODULE = "btc_predictor.research.prospective_r1_launch"
# the parent and entry point (stage 5b), named as the brief names it, outside the companions' prefix
PARENT_MODULE = "btc_predictor.research.prospective_integration_corpus_v2_r1"

# the import machinery an R1 module may reach, only unaliased and only at a frozen site
_MACHINERY_MODULES = frozenset({
    "builtins", "ctypes", "gc", "imp", "importlib", "inspect", "marshal", "pickle", "pkgutil", "runpy", "sys", "types",
    "zipimport",
})
_ALLOWED_MACHINERY_IMPORTS = frozenset({
    "gc", "importlib", "importlib.machinery", "importlib.metadata", "importlib.util", "inspect", "sys", "types",
})
# the attributes of a machinery module any R1 code may read; every other use is a frozen site
_PLAIN_MACHINERY = {
    "gc": frozenset(),
    "importlib": frozenset(),
    "inspect": frozenset({"isasyncgenfunction", "iscoroutinefunction", "isfunction", "isgeneratorfunction"}),
    "sys": frozenset({
        "argv", "builtin_module_names", "executable", "exit", "flags", "getprofile", "implementation", "setprofile",
        "stdlib_module_names", "version",
    }),
    "types": frozenset({"MappingProxyType", "ModuleType"}),
}
_DYNAMIC_NAMES = frozenset({"__import__", "compile", "eval", "exec", "globals", "locals", "vars"})
# getattr and its kin are plain with a constant, non-reflective name; otherwise a site (S4B-R1-3)
_ATTRIBUTE_FUNCTIONS = frozenset({"delattr", "getattr", "hasattr", "setattr"})
_ATTRIBUTE_WRITERS = frozenset({"delattr", "setattr"})  # always a site, whatever the name (S4B-R2-3)
_ATTRIBUTE_FACTORIES = frozenset({"attrgetter", "methodcaller"})
# attributes that reach a namespace, a frame, code, or a function a pin wraps (S4B-R1-3)
_REFLECTION_ATTRIBUTES = frozenset({
    "__builtins__", "__closure__", "__code__", "__delattr__", "__dict__", "__func__", "__getattribute__",
    "__globals__", "__loader__", "__self__", "__setattr__", "__spec__", "__subclasses__", "__wrapped__", "ag_frame",
    "cr_frame", "f_back",
    "f_builtins", "f_code", "f_globals", "f_locals", "gi_frame", "tb_frame", "tb_next",
})
# what writes a Decimal context (S4B-R1-1): only the launcher's pin and the verifier's scope may
_DECIMAL_WRITERS = frozenset({"clear_flags", "clear_traps", "localcontext", "setcontext"})
_CONTEXT_FIELDS = frozenset({"Emax", "Emin", "capitals", "clamp", "flags", "prec", "rounding", "traps"})
# every use of the import machinery in R1, by module and enclosing function, as its exact
# expressions (S4B-2): the census's companion lookup, the launcher's pin and import root,
# and the verifier's inspection of what is loaded
VALUES_SHA256: dict[str, str] = {
    "btc_predictor": "0c8d0326cd03828b04f21e7920a058039e325baecb7209d112fa0867b0531d25",
    "btc_predictor.backtest": "580f457df7145058ef23427db06bf4bf3de9fd350123f54f1d0d8aff440d6fee",
    "btc_predictor.backtest.costs": "b5de70da05d862000432f3632273df45b93f679c082ef0b802bf6efe241b0d4a",
    "btc_predictor.backtest.engine": "82824ad8c9f92acae18c57b8f6a00fa300f0433dd14cedfd35315bace258933f",
    "btc_predictor.backtest.parameter_surfaces": "7fb71478aa7f503107e26fafe8d1d48eab4c4464ae1907118259f7ca7f0878ff",
    "btc_predictor.backtest.regime_performance": "70fd40b4c6ea083a8da32c391730301aa7d17cb0c0d554a5616eaa181a9c55ae",
    "btc_predictor.backtest.setup_performance": "270a655e1b641f2305741492d423a651d6a318eb9385da7c25465bebe279d045",
    "btc_predictor.backtest.threshold_sweeps": "d416e20b0adc2fe3b31e5a2fd0e2e038a34bba5753f5a7342430c1850aea849b",
    "btc_predictor.backtest.walk_forward": "9d935b056350b30c27f6861e75e869334ca7828b2ae5eb1913d69f3c0985dd33",
    "btc_predictor.config": "20cfde324c068282cce44973f29817f0d6e48bc06c1dddb3ba7e07378eeb6a59",
    "btc_predictor.config.application": "dfb14e8a0afb041f20bda9992c89353396a319f49bddd5be4f8b4cc61f38f0c2",
    "btc_predictor.config.runtime": "15c1f8a5e7eefaf41c93dc34bac7d4ad278f4e1a0e6f68f1d42ff8a55ad659f5",
    "btc_predictor.config.strategy": "8436a7947516cfb4b9dabc6b631f252bc7947d29d2901f5e5c07a7f4fd0c793a",
    "btc_predictor.data": "c22aa9f1972da1b94b9078a94a240216b29ec6b87aee6d473607761f7f21a9af",
    "btc_predictor.data.audit": "26592c954b6224cb260c2c775fca465bd26ad56abb1137f472ca35209eb8601f",
    "btc_predictor.data.bitfinex": "9041c1d392f75b1f343c002e15e229c23e2098c5a1122988dcf8c82305de9bb0",
    "btc_predictor.data.bitstamp": "725c723ff5135298a1ff3b897cd14655008a5421dc17e1df4a4dee24e31d3de0",
    "btc_predictor.data.coinbase": "0b1cb708f3ebd6cc3dce00dff17a3fcb10ad9106edba0a57a7f799261d407c64",
    "btc_predictor.data.derivatives": "fa53617c2db77478f9765243ecc54b53abed02ac8fe0b3762c8f0d9c943e5801",
    "btc_predictor.data.etf_flows": "653b911ff9c482064168f16abc98d1c9a612c06594209de23025a5d2c7e08a4e",
    "btc_predictor.data.generic_series": "ad705536405104d33754770e6d36e39840ef041150e71cfbf92f017ed30acf12",
    "btc_predictor.data.ohlcv": "f2ff7c3dc0c871dfa30790ac6326976529afd3ee8bc4c08381a03b96da399022",
    "btc_predictor.data.quality": "2492bbab1f41986ea3cca1ef608db92e55940e7348eda345945a71a052ece041",
    "btc_predictor.db": "f9f2ef41a618969d033cafad8700ea66e1a1e96fa8682b40bc9b59e82075988d",
    "btc_predictor.db.alembic": "912ac4ddae8ba7f0fe4d576858359e54806f44fb4763a8eecccee2407660d8c8",
    "btc_predictor.db.base": "2a5bf2c24e77b341a1384016453578a9904b8c85f0a1a2b56d91733bfcd895af",
    "btc_predictor.db.connections": "0f2112d409905fe82a92b868ed92aa2600bc88aa83b82ff871f671a5fab789ad",
    "btc_predictor.db.derived": "f52de452c1eb5ec55973aca87e440e5839cd266ed8b7a5d1a535311d8c1ad53b",
    "btc_predictor.db.portfolio": "fd322c506ecbc7bd00d8a4ea66212005f8e2eb6e6359203b805b2535c92c1a17",
    "btc_predictor.db.raw": "d670b69d6f6b5ff704624f3574239164499ec5897dfe6751edaa6f2c8381e386",
    "btc_predictor.db.research": "fe7facedc6df22671eee395ccf29a6ee4e11885e2cd72a58074ae943739f54e1",
    "btc_predictor.db.signals": "a26f35890b9654bcb35eb7a9c682804401effdeb6e6c2487c1532ee2afe78512",
    "btc_predictor.db.system": "8e4f1beeb8d145c23ab3496c8955820d94311a846686dbdde8a788b8ea21780a",
    "btc_predictor.features": "e4a48362f5be0af4f79b3b5301b00b0c54c3759418a4dbcfec316e5215675678",
    "btc_predictor.features._scoring": "539c13e6df0c073a67970d18f33aa1cb32f54754cfcf7ff1ec8a91ea7b01b0e5",
    "btc_predictor.features.add": "1d27eb8beb2cd60955ad1b0f3fa16e44b083fe371e2f544fb0e3aa70578774d9",
    "btc_predictor.features.entry": "3b22a87c8580effee5117d7c930b858842c51f309e993ae871a2db2f8c82d71b",
    "btc_predictor.features.flow": "644ac1ce34a986d9d9483a71884956430693a790379cfdc05c08dfe9dc5a90c4",
    "btc_predictor.features.hold": "94ecebe1f1d651cd56a37beac3de8f4676c99303e377b8dca00493b42b39ee55",
    "btc_predictor.features.momentum": "bb262919c1f6fbf79ba0ccffe6f6fb7373a2a6fa3ab75d2e35e15137ad297a44",
    "btc_predictor.features.positioning": "55eb551c95f6d96ac95da0fd67135b1f1cbad65c73a1c6384b01c6a8738f3fc8",
    "btc_predictor.features.regime": "4a046a8990f69e69604121dbe3cfe342c1f076f9617215279ca2b3657f1eaf12",
    "btc_predictor.features.rolling": "1c0a6bff14526335ef8c07157dd0857d790d905f702a3ee88840d8a5f78dda31",
    "btc_predictor.features.scoring_contracts": "f9f892c650f1d0eda7a0d7ce01c260953f3df6d95b0e8448ab942adfe23c9395",
    "btc_predictor.features.setup": "bc46cd809ee3437a06ab1a7d455cdaf3266f4e50d69983dec89a3b08e9ffb0d4",
    "btc_predictor.features.structure": "930d037e39a4d1a37be22b2a003187151da1ef6b280151e61e664a521978a544",
    "btc_predictor.features.trend": "d2d39afc518d0b0ce5e5bfe5774d9b1293d3518c7a4a32423dbca0cd0e97110d",
    "btc_predictor.features.volatility": "ba32f71125bd6e835783f30025fe41b9282fae0f075cd334d8fd461558e3f12a",
    "btc_predictor.levels": "63a5d0dd9d402065d2185ef8327163a0d07df943fa21089a9ef19cd265f74d95",
    "btc_predictor.levels.anchored_vwap": "6e81a8dbe53a2920dabd667fadc22c689ef62ea44bd64f4196e95c5c91a82eec",
    "btc_predictor.levels.breakout": "b65450b7f89644cd65e721a14f0ce9fc580cc4b6c196d2b5e84e2d710ae63031",
    "btc_predictor.levels.clustering": "f632ed81781aab953d6671f87e6f5274ca9c84416de5ff1d0687c80053fad28f",
    "btc_predictor.levels.strength": "875d947ea35559907cafc99646d97779994843720524f3cb3ef653db723a2c6d",
    "btc_predictor.levels.swing": "cbfaa7bd013c357109d2a00c7d47cf7dc796661a811a0fc18e1646d1ed80b319",
    "btc_predictor.levels.volume_profile": "f241dd7817f79ccbc27de780e59aaa2f944e282d4bbac411d636d89e55665c7f",
    "btc_predictor.logging": "477d8d0f63193810099a2acc0703af0ef830c92848cf3584e93abe208459292a",
    "btc_predictor.portfolio": "318510eea5d527fbd3f7b610c2471fe69f85a1369b3fc7b10770b2c60d7175ad",
    "btc_predictor.portfolio.account": "bf8480a5d79b003fd9c03980438026c2ac1aa8173cc6f0fc4ffcf49db266960c",
    "btc_predictor.portfolio.accounting": "0ac60ab4109868085866bbc1f1400a247fe4312d6799a8cf5bf340cfbdc64f99",
    "btc_predictor.portfolio.add_execution": "04374e17ec9354774ec60e2588e0369d98b9c82f7f6450307a5c5334e0b30a0a",
    "btc_predictor.portfolio.entry_execution": "018df45469f5c15aa9322db9fe1e0ec857844faa10f26631e17842d17f4ecff9",
    "btc_predictor.portfolio.exit_execution": "2b8e38ff4ee876aaee74b3caf55d87b7ee405742f6f8a4c4ef704be5c156e35c",
    "btc_predictor.portfolio.lifecycle_persistence": "656725605a2907f126540adeaa372c9bd88af387d98150de914f260cc87eb111",
    "btc_predictor.portfolio.state_machine": "5989c301587af531830a92c19eccbeed8c814d73424d3bded9450a4147dc9fcd",
    "btc_predictor.portfolio.stop_execution": "8b92f91e8e8f99ca67995c930ec1a484a905729684dadca83a812ee37102cc4e",
    "btc_predictor.portfolio.trim_execution": "4f635e0e4979c47aaffabce780d6122ca705e3199ea7bdd351271448202ee09f",
    "btc_predictor.quant": "62f154c275109a12581e272886dbf8fb77e73f6687a0a22ea90e3dee38671c8f",
    "btc_predictor.quant.arrays": "dc7cd4feac6cc8363857db14bb25ca4d2ac74fc6b9ec429cf8c2aba11997438d",
    "btc_predictor.quant.comparisons": "97b34234cf7dec49cef83086ad87b89690fd3f24a9d25189885bfbe3148d7ea1",
    "btc_predictor.quant.distances": "fc8d2b2aca797005879eb528019f9ec3112824972ae49114c45a1681b219545b",
    "btc_predictor.quant.portfolio": "360938f232ed2b46c0f50f5956b9dc6f6466a000f565d5945175aad738376d5c",
    "btc_predictor.quant.risk": "07b6c898318a519d78680b89e4e67e981e3f946efac7875857135442dd576eea",
    "btc_predictor.quant.rolling": "81eb3a2af24500886f1960b1214f97014a603f5274b548c953aadcc90375b793",
    "btc_predictor.quant.scoring": "6bb9cbdb7529eed19cc815267b102f31ea34b815386fce0badfc3b50c8cea06c",
    "btc_predictor.quant.simulation": "8406c8340261e3b0926f93a078a8d20361a2451f006389f10ab47886d9837621",
    "btc_predictor.quant.transforms": "859ee444bc7672df87f45a1829ec50729b30b087f6346279295e7effd22808d7",
    "btc_predictor.research": "111aa6ba93b1f15611c6aff7115d1fb755057998fd860fa9127f86b6ab391a24",
    "btc_predictor.research.component_ablation": "9b9732ae900ad3c629c6cd9e31d86e495c436b535e873d75d68f0547fc6d1b66",
    "btc_predictor.research.decision_state": "7d1ec49c675c7a3ec8ce29d2ced5087195317a44e3112933bb9370eef4e5490b",
    "btc_predictor.research.feature_interactions": "80e46b9c89deb5ba4ba0fc753b79e76265edca13bbdf49d5ef59e2122c7b3926",
    "btc_predictor.research.feature_matrix": "bcef1876f7f0a711d9af2c558516b0f4048fafad01b6ea2399645c1ce076cc77",
    "btc_predictor.research.monte_carlo_risk": "8dbbf21377a6319197f407d39d5e7ea8b69be97bdd8458c02d88de7e7bc67e48",
    "btc_predictor.research.paper_trade_outcomes": "cb883fff7ac050065f6d72bcf189a7422eccb3b9a56e23437a15fde6f0ba0cf6",
    "btc_predictor.research.predictor_diagnostics": "e3e72564d2b5424c9453ebbd1ccf8b877f3e4c98208b4be4def3980283cc6771",
    "btc_predictor.research.price_source_policy": "0037ece75ab473ec5e9a7d966df2b9398bbf59b04b7d18ca76d02eb5481f6fee",
    "btc_predictor.research.prospective_integration_corpus": "5a90d92c197bf92a4e569ac795108df894ee4887b3a8afc31b3766a242139476",
    "btc_predictor.research.prospective_source_integrity": "7458c55af894008b3a5fe5a9481fab0e845d19d8a19348d554521bb621e2b00d",
    "btc_predictor.research.reference_composite": "7c02ef738fbf354a2b22fad55fb98bc6485760388443d086d97487e02657b8a8",
    "btc_predictor.research.reference_composite_v2": "a76853b9bf4835cdce5258861f40a6b28924b3299ab360b944e3c2afe7d3840d",
    "btc_predictor.research.strategy_comparison": "517ae5aab106a4f0a807d8556d8ef191cf206c303af8a239d1dfe3e7558f1d7e",
    "btc_predictor.research.strategy_promotion": "49785eb8f0b1c25e504db78926545e69cfd99aca8ea2fe67db9d381d938c466a",
    "btc_predictor.research.us_equity_market_closures_v2": "8e0174ece3db3643559d2b4a3c4dd2f81b259451f9e55363937cc9959ce62569",
    "btc_predictor.risk": "e83ee1dc46632e47a84ec8ca8c9e1d80d0c6848f99c871a017b8ec6347dc1732",
    "btc_predictor.risk.budget": "d54e38e36e713ef8be16f887fdc4bbde95af57fe28f72f7e6a18c5874c4d6384",
    "btc_predictor.risk.buffer": "24c1c4add7f97e1fb8c71573a5d177907bb0f1843a6e4f646a5f2611ab901ecc",
    "btc_predictor.risk.exposure": "b5966ce3ea9c518a1b1ef87c58a9c617001c1330e800e184bbd3012be24e31fe",
    "btc_predictor.risk.invalidation": "97dcac42a791f8d2a08d403f8d7b00619f8bd6ae1f4aa661bf149813d1819c09",
    "btc_predictor.risk.reward": "bbbfa7110f183352b354eeb02a44a1c4dfa76e618668287f13916341e8eb2075",
    "btc_predictor.risk.sizing": "ab94161c261920a9369c208762cabbf3b26be38f349e75a485f3fe94cdff792c",
    "btc_predictor.risk.stop": "a9850e06447c3eb5900f3dee305230d90d59e399934628a2af478bf15d148268",
    "btc_predictor.risk.trailing": "b1111e71543845d660aec0b4c71dd102e9e24ab7eb7da69c71e8bbb42a410475",
    "btc_predictor.risk.tranches": "4d3a1515ed1b6a546096af696540bd098b3fa46e182ae35eb77d4b2af7b7b55d",
    "btc_predictor.signals": "6125697deda141afc1f68834fac92cb477bd657284f45973533c4790ff5e02c6",
    "btc_predictor.signals.add_requirements": "c768c2e4826e25d589f0877da85cc0a830e46cf4fe10d14bd96eb78cf295c175",
    "btc_predictor.signals.breakout_retest": "7b4387f7013e17acdc57403daab5a3080ea81fd8bce9789975167a89c80e84ac",
    "btc_predictor.signals.data_quality": "b56b7fda8913da46bdd2f963c30b59f50463d8024ffcce1ced5970eaa91231fa",
    "btc_predictor.signals.exit_rules": "29591723680f540efa3af7b1f894417da95a2b30c4e36cb4d6a87b62212aba72",
    "btc_predictor.signals.hard_veto": "b56219eb1f5b4b91a5bc80215b780c3d311f79488ef299088702557c69b35a47",
    "btc_predictor.signals.higher_low": "c02bea48c05fbda67675d354124367faf48c0edc8b7648b0d37f5dcc38a74d95",
    "btc_predictor.signals.no_chase": "0dfae6cf825dfea46c619b9eb064bda2a616811af7a5f8d4695e25471d844fd5",
    "btc_predictor.signals.reason_codes": "234118a7f4898cf3bd7c0c54181faeb90f5033bf2beed45a99f3718c0b5b53bd",
    "btc_predictor.signals.reclaim": "31b947ec2c4e9c7c4fd8680049824e7030341089c06f189fcdf4ad0655482e3e",
    "btc_predictor.signals.trim": "505667d8d49b7a87457aca5148fbc1d345b3f9df175025522115655fa1e24c13",
}

# each R1 module's imports from outside the package, frozen: a new standard-library or
# third-party import refuses, so no reflective module enters unseen (S4B-R1-3)
R1_IMPORTS: dict[str, tuple[str, ...]] = {
    "btc_predictor.research.prospective_integration_corpus_v2_r1": (
        "__future__:annotations",
        "dataclasses:dataclass",
        "json",
        "pathlib:Path",
        "re",
        "typing:Any",
        "typing:Callable",
        "typing:Mapping",
    ),
    "btc_predictor.research.prospective_r1_acceptance": (
        "__future__:annotations",
        "dataclasses",
        "dataclasses:InitVar",
        "dataclasses:dataclass",
        "datetime:UTC",
        "datetime:date",
        "datetime:datetime",
        "datetime:timedelta",
        "decimal:Decimal",
        "json",
        "math",
        "re",
        "typing:Any",
        "typing:Mapping",
        "typing:Sequence",
    ),
    "btc_predictor.research.prospective_r1_bars": (
        "__future__:annotations",
        "copy",
        "dataclasses:InitVar",
        "dataclasses:dataclass",
        "datetime:datetime",
        "datetime:timedelta",
        "decimal:Decimal",
        "json",
        "typing:Any",
        "typing:Mapping",
        "typing:Sequence",
    ),
    "btc_predictor.research.prospective_r1_calendar": (
        "__future__:annotations",
        "collections.abc:Callable",
        "collections.abc:Mapping",
        "collections.abc:Sequence",
        "dataclasses:InitVar",
        "dataclasses:dataclass",
        "datetime:date",
        "datetime:datetime",
        "datetime:timedelta",
        "datetime:timezone",
        "typing:Any",
    ),
    "btc_predictor.research.prospective_r1_capture": (
        "__future__:annotations",
        "collections.abc:Callable",
        "collections.abc:Mapping",
        "collections.abc:Sequence",
        "copy",
        "dataclasses",
        "dataclasses:InitVar",
        "dataclasses:dataclass",
        "dataclasses:field",
        "datetime:UTC",
        "datetime:date",
        "datetime:datetime",
        "datetime:timedelta",
        "importlib",
        "json",
        "typing:Any",
    ),
    "btc_predictor.research.prospective_r1_chronology": (
        "__future__:annotations",
        "collections:ChainMap",
        "collections:Counter",
        "collections:UserDict",
        "collections:UserList",
        "collections:defaultdict",
        "copy",
        "dataclasses:InitVar",
        "dataclasses:dataclass",
        "datetime:date",
        "datetime:datetime",
        "datetime:timedelta",
        "datetime:timezone",
        "decimal:Decimal",
        "gc",
        "json",
        "types:MappingProxyType",
        "typing:Any",
        "typing:Callable",
        "typing:Mapping",
        "typing:Protocol",
        "typing:Sequence",
    ),
    "btc_predictor.research.prospective_r1_composition": (
        "__future__:annotations",
        "dataclasses",
        "dataclasses:dataclass",
        "dataclasses:field",
        "datetime:UTC",
        "datetime:date",
        "datetime:datetime",
        "datetime:timedelta",
        "decimal:Decimal",
        "functools",
        "hashlib",
        "json",
        "typing:Any",
        "typing:Mapping",
        "typing:Sequence",
    ),
    "btc_predictor.research.prospective_r1_drift": (
        "__future__:annotations",
        "_abc",
        "ast",
        "base64",
        "collections.abc:Callable",
        "collections.abc:Iterator",
        "collections.abc:Mapping",
        "collections.abc:Sequence",
        "contextlib",
        "contextvars",
        "csv",
        "dataclasses",
        "decimal",
        "functools",
        "hashlib",
        "importlib",
        "importlib.machinery",
        "importlib.metadata",
        "inspect",
        "io",
        "json",
        "os",
        "pathlib:Path",
        "sqlite3",
        "sys",
        "sysconfig",
        "types",
        "typing:Any",
        "typing:TypeVar",
        "typing:get_args",
        "typing:get_origin",
    ),
    "btc_predictor.research.prospective_r1_etf": (
        "__future__:annotations",
        "collections.abc:Mapping",
        "collections.abc:Sequence",
        "copy",
        "dataclasses:InitVar",
        "dataclasses:dataclass",
        "datetime:UTC",
        "datetime:date",
        "datetime:datetime",
        "datetime:timedelta",
        "decimal:Decimal",
        "json",
        "typing:Any",
    ),
    "btc_predictor.research.prospective_r1_launch": (
        "decimal",
        "importlib.util",
        "json",
        "pathlib:Path",
        "sys",
    ),
    "btc_predictor.research.prospective_r1_ledger": (
        "__future__:annotations",
        "collections.abc:Callable",
        "collections.abc:Mapping",
        "collections.abc:Sequence",
        "dataclasses:dataclass",
        "datetime:date",
        "typing:Any",
    ),
    "btc_predictor.research.prospective_r1_liquidation": (
        "__future__:annotations",
        "collections.abc:Callable",
        "copy",
        "dataclasses:InitVar",
        "dataclasses:dataclass",
        "datetime:UTC",
        "datetime:date",
        "datetime:datetime",
        "datetime:time",
        "datetime:timedelta",
        "decimal:Decimal",
        "json",
        "typing:Any",
        "typing:Mapping",
        "typing:Sequence",
    ),
    "btc_predictor.research.prospective_r1_metrics": (
        "__future__:annotations",
        "datetime:datetime",
        "datetime:timedelta",
        "decimal:Decimal",
        "json",
        "typing:Any",
        "typing:Mapping",
        "typing:Protocol",
        "typing:Sequence",
    ),
    "btc_predictor.research.prospective_r1_reference": (
        "__future__:annotations",
        "copy",
        "dataclasses",
        "dataclasses:InitVar",
        "dataclasses:dataclass",
        "datetime:date",
        "datetime:datetime",
        "datetime:timedelta",
        "datetime:timezone",
        "decimal:Decimal",
        "json",
        "struct",
        "typing:Any",
        "typing:Mapping",
        "typing:Protocol",
        "typing:Sequence",
    ),
    "btc_predictor.research.prospective_r1_sql": (
        "__future__:annotations",
        "collections.abc:Callable",
        "collections.abc:Mapping",
        "collections.abc:Sequence",
        "copy",
        "dataclasses:dataclass",
        "dataclasses:fields",
        "datetime:UTC",
        "datetime:date",
        "datetime:datetime",
        "datetime:timedelta",
        "decimal:Decimal",
        "sqlalchemy.exc:IntegrityError",
        "sqlalchemy.pool:StaticPool",
        "sqlalchemy:Date",
        "sqlalchemy:DateTime",
        "sqlalchemy:Numeric",
        "sqlalchemy:Select",
        "sqlalchemy:String",
        "sqlalchemy:Table",
        "sqlalchemy:create_engine",
        "sqlalchemy:event",
        "sqlalchemy:insert",
        "typing:Any",
    ),
}

DYNAMIC_SITES: dict[tuple[str, str], tuple[str, ...]] = {
    ("btc_predictor.research.prospective_r1_capture", "companion_adapter"): (
        "importlib.import_module(module_name)",
    ),
    ("btc_predictor.research.prospective_r1_chronology", "__init__"): (
        "object.__setattr__(self, '_items', _index(items, attempt=True))",
        "object.__setattr__(self, '_records', _UNHOLDABLE if records is _UNHOLDABLE else _index(records))",
    ),
    ("btc_predictor.research.prospective_r1_chronology", "__setattr__"): (
        "object.__setattr__(self, name, value)",
    ),
    ("btc_predictor.research.prospective_r1_chronology", "_convert"): (
        "gc.get_referents(value)",
    ),
    ("btc_predictor.research.prospective_r1_chronology", "_index_entries"): (
        "gc.get_referents(items)",
    ),
    ("btc_predictor.research.prospective_r1_chronology", "_own_state"): (
        "object.__getattribute__(value, '__dict__')",
    ),
    ("btc_predictor.research.prospective_r1_composition", "__post_init__"): (
        "getattr(self, name)",
        "getattr(self, name)",
        "object.__setattr__(self, 'bitstamp_hourly_volume', volumes)",
        "object.__setattr__(self, 'decision_bar', _immutable_row(self.decision_bar, OhlcvBar))",
        "object.__setattr__(self, 'decision_time', _utc(self.decision_time, 'decision_time'))",
        "object.__setattr__(self, 'decision_time', decision)",
        "object.__setattr__(self, 'etf_days', days)",
        "object.__setattr__(self, 'liquidation_percentile', text)",
        "object.__setattr__(self, 'reference_available', available)",
        "object.__setattr__(self, name, bars)",
        "object.__setattr__(self, name, rows)",
    ),
    ("btc_predictor.research.prospective_r1_composition", "_immutable_row"): (
        "getattr(row, item.name)",
    ),
    ("btc_predictor.research.prospective_r1_composition", "detector_missing_inputs"): (
        "getattr(result.inputs, item.name)",
    ),
    ("btc_predictor.research.prospective_r1_drift", "<module>"): (
        "types.AsyncGeneratorType",
        "types.BuiltinFunctionType",
        "types.CellType",
        "types.ClassMethodDescriptorType",
        "types.CodeType",
        "types.CoroutineType",
        "types.EllipsisType",
        "types.FrameType",
        "types.FunctionType",
        "types.GeneratorType",
        "types.GenericAlias",
        "types.GetSetDescriptorType",
        "types.MemberDescriptorType",
        "types.MethodDescriptorType",
        "types.MethodType",
        "types.MethodWrapperType",
        "types.NoneType",
        "types.NotImplementedType",
        "types.SimpleNamespace",
        "types.TracebackType",
        "types.UnionType",
        "types.WrapperDescriptorType",
        "vars(BoundImportGuard)",
    ),
    ("btc_predictor.research.prospective_r1_drift", "_admit_spec"): (
        "module.__spec__",
    ),
    ("btc_predictor.research.prospective_r1_drift", "_canonical_value"): (
        "getattr(value, field.name)",
        "getattr(value, slot)",
        "getattr(value, slot)",
        "hasattr(value, '__dict__')",
        "types.BuiltinFunctionType",
        "types.BuiltinFunctionType",
        "types.FunctionType",
        "types.FunctionType",
        "types.MethodType",
        "vars(value)",
    ),
    ("btc_predictor.research.prospective_r1_drift", "_check_import_record"): (
        "sys.modules['builtins']",
        "sys.modules['builtins']",
        "vars(module)",
        "vars(module)",
        "vars(module)",
        "vars(sys.modules['builtins'])",
    ),
    ("btc_predictor.research.prospective_r1_drift", "_check_launch_command"): (
        "sys.modules",
        "sys.modules.get('__main__')",
        "sys.orig_argv",
        "sys.pycache_prefix",
    ),
    ("btc_predictor.research.prospective_r1_drift", "_class_form"): (
        "vars(cls)",
        "vars(cls)",
        "vars(cls)",
    ),
    ("btc_predictor.research.prospective_r1_drift", "_code_form"): (
        "types.CodeType",
        "types.CodeType",
    ),
    ("btc_predictor.research.prospective_r1_drift", "_code_names"): (
        "types.CodeType",
        "types.CodeType",
    ),
    ("btc_predictor.research.prospective_r1_drift", "_decimal_implementation"): (
        "getattr(c_module, attribute, None)",
        "sys.modules.get('_decimal')",
        "vars(decimal)",
    ),
    ("btc_predictor.research.prospective_r1_drift", "_derived"): (
        "sys.modules.get(module_name)",
        "vars(module)",
    ),
    ("btc_predictor.research.prospective_r1_drift", "_dialect_options_form"): (
        "vars(options)",
    ),
    ("btc_predictor.research.prospective_r1_drift", "_dispatch_form"): (
        "getattr(dispatch, event)",
    ),
    ("btc_predictor.research.prospective_r1_drift", "_distribution_record"): (
        "importlib.metadata.PackageNotFoundError",
        "importlib.metadata.distribution(name)",
        "sys.modules.items()",
    ),
    ("btc_predictor.research.prospective_r1_drift", "_exact_names"): (
        "getattr(value, part, None)",
    ),
    ("btc_predictor.research.prospective_r1_drift", "_fileless_admitted"): (
        "getattr(module, '__loader__', None)",
        "getattr(module, '__spec__', None)",
        "importlib.machinery.BuiltinImporter",
        "importlib.machinery.FrozenImporter",
        "vars(module)",
    ),
    ("btc_predictor.research.prospective_r1_drift", "_globals_identity"): (
        "getattr(function, '__globals__', None)",
        "sys.modules.get(getattr(function, '__module__', None) or '')",
        "vars(module)",
    ),
    ("btc_predictor.research.prospective_r1_drift", "_identity"): (
        "sys.modules.get(module_name)",
        "target.__func__",
        "vars(target)",
    ),
    ("btc_predictor.research.prospective_r1_drift", "_instance_state"): (
        "getattr(value, '__dict__', {})",
        "getattr(value, slot)",
        "vars(klass)",
    ),
    ("btc_predictor.research.prospective_r1_drift", "_member_form"): (
        "held.__func__",
        "types.GetSetDescriptorType",
        "types.MemberDescriptorType",
        "vars(held)",
        "vars(held)",
    ),
    ("btc_predictor.research.prospective_r1_drift", "_metadata_form"): (
        "vars(value)",
    ),
    ("btc_predictor.research.prospective_r1_drift", "_module_form"): (
        "sys.modules.get(name)",
    ),
    ("btc_predictor.research.prospective_r1_drift", "_module_location"): (
        "getattr(module, '__spec__', None)",
    ),
    ("btc_predictor.research.prospective_r1_drift", "_reference_form"): (
        "getattr(value, '__closure__', None)",
        "getattr(value, '__code__', None)",
        "getattr(value, '__globals__', None)",
        "getattr(value, '__self__', None)",
        "getattr(value, '__wrapped__', None)",
        "sys.modules",
        "sys.modules['builtins']",
        "sys.modules[home]",
        "types.CodeType",
        "types.FunctionType",
        "types.MethodType",
        "value.__builtins__",
        "value.__func__",
        "value.__self__",
        "vars(sys.modules['builtins'])",
        "vars(sys.modules[home])",
        "vars(value)",
    ),
    ("btc_predictor.research.prospective_r1_drift", "_runtime_state"): (
        "sys.modules",
    ),
    ("btc_predictor.research.prospective_r1_drift", "_schema_attribute"): (
        "vars(type(item))",
    ),
    ("btc_predictor.research.prospective_r1_drift", "_schema_item_form"): (
        "vars(item)",
    ),
    ("btc_predictor.research.prospective_r1_drift", "_sqlalchemy_default"): (
        "getattr(value, option)",
    ),
    ("btc_predictor.research.prospective_r1_drift", "_sqlalchemy_form"): (
        "vars(value)",
    ),
    ("btc_predictor.research.prospective_r1_drift", "_sqlalchemy_memo"): (
        "vars(klass)",
        "vars(klass)",
    ),
    ("btc_predictor.research.prospective_r1_drift", "_sqlalchemy_type"): (
        "vars(value)",
    ),
    ("btc_predictor.research.prospective_r1_drift", "_text_form"): (
        "vars(value)",
    ),
    ("btc_predictor.research.prospective_r1_drift", "_typing_form"): (
        "getattr(value, part, None)",
        "sys.modules.get(value.__module__)",
        "sys.modules['typing']",
        "vars(module)",
        "vars(sys.modules['typing'])",
    ),
    ("btc_predictor.research.prospective_r1_drift", "_views"): (
        "getattr(collection, part, None)",
        "getattr(view, part, None)",
    ),
    ("btc_predictor.research.prospective_r1_drift", "check_decimal"): (
        "getattr(module, attribute, None)",
        "sys.modules.get(module_name)",
    ),
    ("btc_predictor.research.prospective_r1_drift", "check_guard"): (
        "sys.meta_path",
        "sys.meta_path[0]",
        "vars(BoundImportGuard)",
    ),
    ("btc_predictor.research.prospective_r1_drift", "check_loaded_tree"): (
        "getattr(module, '__spec__', None)",
        "getattr(module, attribute)",
        "getattr(value, '__code__', None)",
        "hasattr(module, attribute)",
        "importlib.machinery.SourceFileLoader",
        "sys.modules.get(name)",
        "sys.modules['btc_predictor.research.prospective_r1_capture']",
        "sys.modules[module_name]",
    ),
    ("btc_predictor.research.prospective_r1_drift", "check_module_contexts"): (
        "sys.modules.get(name)",
        "vars(module)",
    ),
    ("btc_predictor.research.prospective_r1_drift", "check_pins"): (
        "getattr(target, part, None)",
        "sys.modules.get(module_name)",
        "vars(target)",
    ),
    ("btc_predictor.research.prospective_r1_drift", "check_process"): (
        "sys.modules",
    ),
    ("btc_predictor.research.prospective_r1_drift", "check_trace"): (
        "getattr(sys.modules.get(module), head, None)",
        "sys.modules.get(module)",
    ),
    ("btc_predictor.research.prospective_r1_drift", "decimal_scope"): (
        "decimal.localcontext(frozen_context())",
    ),
    ("btc_predictor.research.prospective_r1_drift", "find_spec"): (
        "sys.meta_path",
    ),
    ("btc_predictor.research.prospective_r1_drift", "frozen_context"): (
        "getattr(decimal, name)",
    ),
    ("btc_predictor.research.prospective_r1_drift", "install_import_guard"): (
        "sys.meta_path.insert(0, _GUARD)",
    ),
    ("btc_predictor.research.prospective_r1_drift", "module_values"): (
        "sys.modules.get(value.__name__)",
        "types.FunctionType",
        "vars(module)",
        "vars(module)",
        "vars(module)",
        "vars(module)",
    ),
    ("btc_predictor.research.prospective_r1_drift", "profile"): (
        "caller.f_back",
        "caller.f_globals.get('__name__')",
        "caller.f_globals.get('__name__')",
        "frame.f_back",
        "frame.f_code.co_qualname",
        "frame.f_globals.get('__name__')",
    ),
    ("btc_predictor.research.prospective_r1_drift", "resolved_inventory"): (
        "getattr(module, entry, None)",
        "sys.modules.get(module_name)",
    ),
    ("btc_predictor.research.prospective_r1_drift", "values_manifest"): (
        "sys.modules.get(name)",
    ),
    ("btc_predictor.research.prospective_r1_drift", "verify_environment"): (
        "importlib.import_module(name)",
        "importlib.import_module(name)",
    ),
    ("btc_predictor.research.prospective_r1_launch", "<module>"): (
        "sys.pycache_prefix = ...",
    ),
    ("btc_predictor.research.prospective_r1_launch", "_first_party_loaded"): (
        "sys.modules",
    ),
    ("btc_predictor.research.prospective_r1_launch", "main"): (
        "importlib.util.module_from_spec(spec)",
        "importlib.util.spec_from_file_location(name, here.parent / 'prospective_r1_drift.py')",
        "sys.modules[PARENT]",
        "sys.modules[name]",
        "sys.path",
        "sys.path.append(str(here.parents[2]))",
        "sys.path.append(str(venv / 'lib' / f'python{version[0]}.{version[1:]}' / 'site-packages'))",
        "sys.path[:]",
    ),
    ("btc_predictor.research.prospective_r1_launch", "pin"): (
        "decimal.setcontext(decimal.Context(prec=frozen['prec'], rounding=frozen['rounding'], Emin=frozen['Emin'], Emax=frozen['Emax'], capitals=frozen['capitals'], clamp=frozen['clamp'], flags=[], traps=traps))",
        "default.Emax = ...",
        "default.Emin = ...",
        "default.capitals = ...",
        "default.clamp = ...",
        "default.clear_flags()",
        "default.clear_traps()",
        "default.prec = ...",
        "default.rounding = ...",
        "default.traps[trap] = ...",
        "getattr(decimal, name)",
    ),
    ("btc_predictor.research.prospective_r1_reference", "_typed"): (
        "getattr(value, field.name)",
    ),
    ("btc_predictor.research.prospective_r1_reference", "builder_registry"): (
        "getattr(builder, member, None)",
    ),
}

MIXED_MODULE_RULE = (
    "a module is bound whole by its file digest: a module that mixes scientific owners with "
    "other code, such as the V1 corpus with its selectors or the raw table definitions, is "
    "taken whole, never split by function"
)
TRACE_RULE = (
    "each call from an R1 frame into first-party code outside R1 and the tests is inside the "
    "inventory: a function by its inventory name, as written or as defined; a method of an inventory "
    "class, or of a class an inventory module defines; and a dataclass-generated method in an "
    "inventory module, an inventory function's or class's defining module counting as one"
)


def package_root() -> Path:
    """The directory holding the ``btc_predictor`` package this module was loaded from."""

    return Path(__file__).resolve().parents[2]


def _first_party(name: str | None) -> bool:
    return bool(name) and (name == PACKAGE or name.startswith(PACKAGE + "."))  # type: ignore[union-attr]


def _resolve(root: Path, name: str) -> str | None:
    """A first-party module's file, relative to ``root``: a package before a module, as the finder does."""

    base = name.replace(".", "/")
    if (root / base / "__init__.py").is_file():
        return f"{base}/__init__.py"
    if (root / f"{base}.py").is_file():
        return f"{base}.py"
    return None


def _sha256(data: bytes) -> str:
    return hashlib.sha256(data).hexdigest()


def _file_sha256(root: Path, path: str) -> str:
    target = root / path
    if not target.is_file():
        raise DriftRefused(FILE_MISSING, f"{path} is not a file under {root}")
    return _sha256(target.read_bytes())


def _parse(root: Path, name: str) -> tuple[str, ast.Module]:
    path = _resolve(root, name)
    if path is None:
        raise DriftRefused(FILE_MISSING, f"{name} has no source file under {root}")
    return path, ast.parse((root / path).read_bytes(), filename=path)


def check_r1_modules(root: Path | None = None) -> None:
    root = root or package_root()
    research = root / "btc_predictor" / "research"
    found = tuple(
        sorted(
            [f"btc_predictor.research.{path.stem}" for path in research.glob("prospective_r1_*.py")]
            + ([PARENT_MODULE] if (research / (PARENT_MODULE.rsplit(".", 1)[1] + ".py")).is_file() else [])
        )
    )
    if found != R1_MODULES:
        raise DriftRefused(R1_MODULE_SET_CHANGED, f"the R1 modules are {found}, not the frozen {R1_MODULES}")


# ---------------------------------------------------------------------------
# The reference inventory (R2-7)
# ---------------------------------------------------------------------------


def _unsupported(module: str, node: ast.AST, what: str) -> DriftRefused:
    return DriftRefused(REFERENCE_FORM_UNSUPPORTED, f"{module} line {getattr(node, 'lineno', '?')}: {what}")


def _function_spans(tree: ast.Module) -> list[tuple[int, int, str]]:
    spans = []
    for node in ast.walk(tree):
        if isinstance(node, (ast.FunctionDef, ast.AsyncFunctionDef)):
            spans.append((node.lineno, node.end_lineno or node.lineno, node.name))
    return spans


def _enclosing_function(spans: list[tuple[int, int, str]], line: int) -> str:
    inner = [span for span in spans if span[0] <= line <= span[1]]
    return min(inner, key=lambda span: span[1] - span[0])[2] if inner else "<module>"


def _parents(tree: ast.Module) -> dict[int, ast.AST]:
    return {id(child): node for node in ast.walk(tree) for child in ast.iter_child_nodes(node)}


def _machinery_expression(node: ast.AST, parents: dict[int, ast.AST]) -> str:
    """The expression a machinery name is used in: the call, subscript or attribute it heads."""

    current = node
    while True:
        parent = parents.get(id(current))
        if isinstance(parent, ast.Attribute) and parent.value is current:
            current = parent
        elif isinstance(parent, ast.Call) and parent.func is current:
            return ast.unparse(parent)
        elif isinstance(parent, ast.Subscript) and parent.value is current:
            return ast.unparse(parent)
        else:
            return ast.unparse(current)


def _scan_machinery(name: str, tree: ast.Module) -> dict[tuple[str, str], list[str]]:
    """Every dynamic resolution or context write in one R1 module, by enclosing function (S4B-2, S4B-R1-1, S4B-R1-3).

    Recorded as sites:
    - each use of the import machinery;
    - each call of a dynamic builtin;
    - each attribute read by a computed or reflective name;
    - each reflective attribute;
    - each Decimal context write.

    A dynamic builtin, an attribute function or a context writer taken as a value refuses.
    """

    spans = _function_spans(tree)
    parents = _parents(tree)
    found: dict[tuple[str, str], list[str]] = {}
    imported: set[str] = set()
    for node in ast.walk(tree):
        if isinstance(node, ast.Import):
            for alias in node.names:
                top = alias.name.split(".")[0]
                if top in _MACHINERY_MODULES:
                    if alias.asname is not None or alias.name not in _ALLOWED_MACHINERY_IMPORTS:
                        raise _unsupported(name, node, f"the import machinery imported as {alias.name}"
                                           + (f" under {alias.asname}" if alias.asname else ""))
                    imported.add(top)
        elif isinstance(node, ast.ImportFrom) and (node.module or "").split(".")[0] in _MACHINERY_MODULES:
            plain = _PLAIN_MACHINERY.get(node.module or "", frozenset())
            taken = sorted(alias.name for alias in node.names if alias.name not in plain or alias.asname is not None)
            if taken:
                raise _unsupported(name, node, f"{taken[0]} from-imported from the import machinery ({node.module})")
        elif isinstance(node, ast.ImportFrom):
            taken = {alias.name for alias in node.names} & (_DECIMAL_WRITERS | _ATTRIBUTE_FACTORIES)
            if taken:
                raise _unsupported(name, node, f"{sorted(taken)[0]} imported by name")
    callables = _DYNAMIC_NAMES | _ATTRIBUTE_FUNCTIONS
    for node in ast.walk(tree):
        site = (name, _enclosing_function(spans, getattr(node, "lineno", 0)))
        parent = parents.get(id(node))
        if isinstance(node, ast.Name) and node.id == "__builtins__":
            raise _unsupported(name, node, "the builtins reached by name")
        if isinstance(node, ast.Name) and node.id in callables:
            if not (isinstance(parent, ast.Call) and parent.func is node):
                raise _unsupported(name, node, f"{node.id} used as a value")
            if node.id in _ATTRIBUTE_FUNCTIONS and node.id not in _ATTRIBUTE_WRITERS:
                attribute = parent.args[1] if len(parent.args) > 1 else None
                if isinstance(attribute, ast.Constant) and isinstance(attribute.value, str) and attribute.value not in _REFLECTION_ATTRIBUTES:
                    continue  # a constant, plain attribute name
            found.setdefault(site, []).append(ast.unparse(parent))
        if isinstance(node, ast.Attribute) and node.attr in _MACHINERY_MODULES and not (
            isinstance(node.value, ast.Name) and node.value.id in imported
        ):
            raise _unsupported(name, node, f"the import machinery reached as an attribute ({ast.unparse(node)})")
        if isinstance(node, ast.Attribute) and node.attr == "__init__" and not (
            isinstance(node.value, ast.Call) and isinstance(node.value.func, ast.Name) and node.value.func.id == "super"
        ):
            found.setdefault(site, []).append(_machinery_expression(node, parents))  # a re-initialised object
        if isinstance(node, ast.Attribute):
            if node.attr in _REFLECTION_ATTRIBUTES or node.attr in _ATTRIBUTE_FACTORIES or (
                node.attr in _DECIMAL_WRITERS and isinstance(node.ctx, ast.Load)
            ):
                found.setdefault(site, []).append(_machinery_expression(node, parents))
            elif node.attr in _CONTEXT_FIELDS and not isinstance(node.ctx, ast.Load):
                found.setdefault(site, []).append(f"{ast.unparse(node)} = ...")
        if isinstance(node, ast.Subscript) and not isinstance(node.ctx, ast.Load):
            if isinstance(node.value, ast.Attribute) and node.value.attr in ("flags", "traps"):
                found.setdefault(site, []).append(f"{ast.unparse(node)} = ...")
        if isinstance(node, ast.Name) and node.id in imported:
            if not (isinstance(parent, ast.Attribute) and parent.value is node):
                raise _unsupported(name, node, f"the module {node.id} used other than by its attributes")
            if not isinstance(parent.ctx, ast.Load):
                found.setdefault(site, []).append(f"{ast.unparse(parent)} = ...")  # a machinery attribute set: a site
            elif parent.attr not in _PLAIN_MACHINERY.get(node.id, frozenset()):
                found.setdefault(site, []).append(_machinery_expression(node, parents))
    return {site: sorted(expressions) for site, expressions in found.items()}


def module_imports(tree: ast.Module) -> tuple[str, ...]:
    """An R1 module's imports from outside the package: ``module`` or ``module:name``, sorted."""

    entries = set()
    for node in ast.walk(tree):
        if isinstance(node, ast.Import):
            entries.update(alias.name if alias.asname is None else f"{alias.name} as {alias.asname}" for alias in node.names
                           if not _first_party(alias.name))
        elif isinstance(node, ast.ImportFrom) and not _first_party(node.module) and node.level == 0:
            entries.update(f"{node.module}:{alias.name}" + (f" as {alias.asname}" if alias.asname else "") for alias in node.names)
    return tuple(sorted(entries))


def scan_references(root: Path | None = None) -> dict[str, tuple[str, ...]]:
    """The first-party names outside R1 that R1's modules reference, by module (R2-7).

    The machinery check runs with it: every use of the import machinery in R1 must be one
    of the frozen sites, expression for expression (S4B-2).
    """

    root = root or package_root()
    check_r1_modules(root)
    r1 = frozenset(R1_MODULES)
    trees = {name: _parse(root, name)[1] for name in R1_MODULES}
    references: dict[str, set[str]] = {}
    owner_aliases: dict[str, dict[str, str]] = {}
    r1_aliases: dict[str, dict[str, str]] = {}
    r1_imports: dict[str, list[tuple[ast.ImportFrom, str, str]]] = {}
    machinery: dict[tuple[str, str], tuple[str, ...]] = {}
    bound_modules: dict[str, set[str]] = {}
    import_bound: dict[str, set[str]] = {}  # NS2-3: every local name an import statement binds
    for name, tree in trees.items():
        owners: dict[str, str] = {}
        ours: dict[str, str] = {}
        from_r1: list[tuple[ast.ImportFrom, str, str]] = []
        imported_modules: set[str] = set()
        bound_here: set[str] = set()
        for node in ast.walk(tree):
            if isinstance(node, (ast.Import, ast.ImportFrom)):
                bound_here.update(
                    (alias.asname or alias.name.split(".")[0]) if isinstance(node, ast.Import) else (alias.asname or alias.name)
                    for alias in node.names
                )
            if isinstance(node, ast.Import):
                imported_modules.update(alias.asname or alias.name.split(".")[0] for alias in node.names)
                for alias in node.names:
                    if _first_party(alias.name):
                        raise _unsupported(name, node, f"a plain import of {alias.name}")
            elif isinstance(node, ast.ImportFrom):
                if node.level:
                    raise _unsupported(name, node, "a relative import")
                module = node.module or ""
                if not _first_party(module):
                    continue
                for alias in node.names:
                    if alias.name == "*":
                        raise _unsupported(name, node, f"a star import from {module}")
                    full = f"{module}.{alias.name}"
                    local = alias.asname or alias.name
                    if full in r1:
                        ours[local] = full
                    elif module in r1:
                        from_r1.append((node, module, alias.name))  # judged once every module's aliases are known
                    elif _resolve(root, full) is not None:
                        owners[local] = full
                    else:
                        references.setdefault(module, set()).add(alias.name)
        owner_aliases[name] = owners
        r1_aliases[name] = ours
        r1_imports[name] = from_r1
        bound_modules[name] = imported_modules | set(owners) | set(ours)
        import_bound[name] = bound_here
        machinery.update({site: tuple(expressions) for site, expressions in _scan_machinery(name, tree).items()})
        if module_imports(tree) != R1_IMPORTS.get(name):
            added = sorted(set(module_imports(tree)) - set(R1_IMPORTS.get(name, ())))
            raise DriftRefused(REFERENCE_FORM_UNSUPPORTED, f"{name} imports outside its frozen imports: {added}")
    if machinery != DYNAMIC_SITES:
        moved = sorted(set(machinery.items()) ^ set(DYNAMIC_SITES.items()))
        raise DriftRefused(REFERENCE_FORM_UNSUPPORTED, f"the import machinery is used outside its frozen sites: {moved}")
    for name, tree in trees.items():
        owners = owner_aliases[name]
        ours = r1_aliases[name]
        for node, module, imported in r1_imports[name]:
            if imported in bound_modules[module]:
                raise _unsupported(name, node, f"a module re-exported from {module} ({imported})")
        # NS2-3: an assignment, augmented assignment or deletion whose target is rooted at any name an import
        # binds (a module, or an object imported by name from one) refuses, at any depth of attribute or
        # subscript; a machinery module's own writes are frozen sites (_scan_machinery)
        written_roots = bound_modules[name] | import_bound[name]
        for node in ast.walk(tree):
            if isinstance(node, (ast.Attribute, ast.Subscript)) and not isinstance(node.ctx, ast.Load):
                root_node = node.value
                while isinstance(root_node, (ast.Attribute, ast.Subscript)):
                    root_node = root_node.value
                if isinstance(root_node, ast.Name) and root_node.id in written_roots and root_node.id not in _MACHINERY_MODULES:
                    raise _unsupported(name, node, f"a write into imported state ({ast.unparse(node)})")
        used: set[int] = set()
        for node in ast.walk(tree):
            if not (isinstance(node, ast.Attribute) and isinstance(node.value, ast.Name)):
                continue
            base = node.value.id
            if base in owners:
                if not isinstance(node.ctx, ast.Load):
                    raise _unsupported(name, node, f"an owner attribute written ({base}.{node.attr})")
                references.setdefault(owners[base], set()).add(node.attr)
                used.add(id(node.value))
            elif base in ours:
                target = ours[base]
                if node.attr in bound_modules.get(target, set()):
                    raise _unsupported(name, node, f"a module reached through {target} ({base}.{node.attr})")
                used.add(id(node.value))
        for node in ast.walk(tree):
            if isinstance(node, ast.Name) and (node.id in owners or node.id in ours) and id(node) not in used:
                kind = "owner" if node.id in owners else "R1"
                raise _unsupported(name, node, f"the {kind} module {(owners | ours)[node.id]} used other than by attribute")
    return {module: tuple(sorted(names)) for module, names in sorted(references.items())}


def check_inventory(root: Path | None = None) -> None:
    found = scan_references(root)
    if found != REFERENCE_INVENTORY:
        added = sorted((m, n) for m, names in found.items() for n in names if n not in REFERENCE_INVENTORY.get(m, ()))
        removed = sorted((m, n) for m, names in REFERENCE_INVENTORY.items() for n in names if n not in found.get(m, ()))
        raise DriftRefused(REFERENCE_INVENTORY_CHANGED, f"the scan adds {added} and drops {removed}")


# ---------------------------------------------------------------------------
# The closure (Q4, RR7)
# ---------------------------------------------------------------------------


_DYNAMIC_IMPORT_MODULES = frozenset({"builtins", "imp", "importlib", "pkgutil", "runpy", "sys", "zipimport"})
# attribute names through which a closure module could reach the import machinery or a context writer
_CLOSURE_REFUSED_ATTRIBUTES = frozenset({
    "__import__", "builtins", "import_module", "importlib", "meta_path", "modules", "path_hooks",
    "path_importer_cache", "setcontext", "sys",
})


def _first_party_imports(root: Path, name: str, path: str, tree: ast.Module, *, r1: bool = False) -> set[str]:
    """The first-party modules a file imports, refusing, outside R1, any import the scan cannot see."""

    package = name if path.endswith("/__init__.py") else name.rpartition(".")[0]
    found: set[str] = set()
    for node in ast.walk(tree):
        if r1:
            pass  # R1's own modules follow the reference rules (scan_references)
        elif isinstance(node, ast.Name) and node.id in ("__import__", "compile", "eval", "exec"):
            raise DriftRefused(CLOSURE_CHANGED, f"{name} line {node.lineno} reaches code the closure scan cannot see ({node.id})")
        elif isinstance(node, ast.Attribute) and (node.attr in _CLOSURE_REFUSED_ATTRIBUTES or node.attr in ("clear_traps", "clear_flags")):
            raise DriftRefused(CLOSURE_CHANGED, f"{name} line {node.lineno} reaches {node.attr}, which the closure may not use")
        elif isinstance(node, ast.ImportFrom) and any(alias.name == "setcontext" for alias in node.names):
            raise DriftRefused(CLOSURE_CHANGED, f"{name} line {node.lineno} imports setcontext, under whatever name")
        elif isinstance(node, ast.Call) and _closure_constant_attribute(node) is not None:
            raise DriftRefused(CLOSURE_CHANGED, f"{name} line {node.lineno} reaches {_closure_constant_attribute(node)} by name")
        elif isinstance(node, ast.Name) and node.id == "setcontext":
            raise DriftRefused(CLOSURE_CHANGED, f"{name} line {node.lineno} reaches setcontext, which the closure may not use")
        elif isinstance(node, ast.Attribute) and node.attr in _CONTEXT_FIELDS and not isinstance(node.ctx, ast.Load):
            raise DriftRefused(CLOSURE_CHANGED, f"{name} line {node.lineno} writes a Decimal context's {node.attr}")
        elif isinstance(node, ast.Subscript) and not isinstance(node.ctx, ast.Load) and isinstance(node.value, ast.Attribute) and node.value.attr in ("flags", "traps"):
            raise DriftRefused(CLOSURE_CHANGED, f"{name} line {node.lineno} writes a Decimal context's {node.value.attr}")
        elif isinstance(node, ast.Name) and node.id == "__builtins__":
            raise DriftRefused(CLOSURE_CHANGED, f"{name} line {node.lineno} reaches the builtins by name")
        elif isinstance(node, (ast.Import, ast.ImportFrom)):
            modules = [alias.name for alias in node.names] if isinstance(node, ast.Import) else [node.module or ""]
            dynamic = sorted(module for module in modules if module.split(".")[0] in _DYNAMIC_IMPORT_MODULES)
            if dynamic:
                raise DriftRefused(CLOSURE_CHANGED, f"{name} line {node.lineno} imports {dynamic[0]}, which imports by name")
        targets: list[str] = []
        if isinstance(node, ast.Import):
            targets = [alias.name for alias in node.names]
        elif isinstance(node, ast.ImportFrom):
            if node.level:
                parts = package.split(".")
                if node.level - 1 >= len(parts):
                    raise DriftRefused(CLOSURE_CHANGED, f"{name}: a relative import above the package")
                parts = parts[: len(parts) - (node.level - 1)]
                module = ".".join(parts + ([node.module] if node.module else []))
            else:
                module = node.module or ""
            if _first_party(module) and _resolve(root, module) is None:
                raise DriftRefused(FILE_MISSING, f"{name} imports {module}, which has no source file under {root}")
            targets = [module] + [f"{module}.{alias.name}" for alias in node.names if alias.name != "*"]
        if isinstance(node, ast.Import):
            for target in targets:
                if _first_party(target) and _resolve(root, target) is None:
                    raise DriftRefused(FILE_MISSING, f"{name} imports {target}, which has no source file under {root}")
        for target in targets:
            if not _first_party(target):
                continue
            parts = target.split(".")
            for end in range(1, len(parts) + 1):
                candidate = ".".join(parts[:end])
                if _resolve(root, candidate) is not None:
                    found.add(candidate)
    return found


def _closure_constant_attribute(call: ast.Call) -> str | None:
    """The refused attribute a getattr-like call or setter names by a constant, if any."""

    func = call.func
    named = func.id if isinstance(func, ast.Name) else func.attr if isinstance(func, ast.Attribute) else None
    if named not in ("delattr", "getattr", "hasattr", "setattr", "__setattr__", "__delattr__", "__getattribute__"):
        return None
    index = 1 if named in ("delattr", "getattr", "hasattr", "setattr", "__setattr__", "__delattr__") else 0
    if named in ("__setattr__", "__delattr__", "__getattribute__") and isinstance(func, ast.Attribute):
        index = 1 if isinstance(func.value, ast.Name) and func.value.id == "object" else 0
    if index >= len(call.args) or not isinstance(call.args[index], ast.Constant) or not isinstance(call.args[index].value, str):
        return None
    attribute = call.args[index].value
    writes = named in ("setattr", "__setattr__", "delattr", "__delattr__")
    if attribute in _CLOSURE_REFUSED_ATTRIBUTES or (writes and attribute in _CONTEXT_FIELDS):
        return attribute
    return None


def static_closure(root: Path | None = None) -> tuple[str, ...]:
    """Every first-party module importing R1's modules can run, R1's own excluded.

    The scan is complete because no closure module imports by name: one that calls
    ``__import__``, ``compile``, ``eval`` or ``exec``, reaches ``__builtins__``, or imports
    any of ``builtins``, ``imp``, ``importlib``, ``pkgutil``, ``runpy`` or ``zipimport``,
    in any form, refuses. R1's own modules follow the reference rules and their frozen
    machinery sites.
    """

    root = root or package_root()
    check_r1_modules(root)
    r1 = frozenset(R1_MODULES)
    pending: list[str] = []
    for name in R1_MODULES:
        parts = name.split(".")
        pending.extend(".".join(parts[:end]) for end in range(1, len(parts)))  # the packages the import runs
        path, tree = _parse(root, name)
        pending.extend(_first_party_imports(root, name, path, tree, r1=True))
    closure: set[str] = set()
    while pending:
        name = pending.pop()
        if name in r1 or name in closure:
            continue
        path, tree = _parse(root, name)
        closure.add(name)
        pending.extend(_first_party_imports(root, name, path, tree))
    return tuple(sorted(closure))


def check_closure(root: Path | None = None) -> None:
    found = static_closure(root)
    if found != CLOSURE_MODULES:
        added = sorted(set(found) - set(CLOSURE_MODULES))
        removed = sorted(set(CLOSURE_MODULES) - set(found))
        raise DriftRefused(CLOSURE_CHANGED, f"the closure adds {added} and drops {removed}")


# ---------------------------------------------------------------------------
# The drift table (R2-7) and the bound files
# ---------------------------------------------------------------------------


def bound_paths(root: Path | None = None) -> tuple[str, ...]:
    """Every file the drift check compares with the baseline: the closure's and the configuration's."""

    root = root or package_root()
    paths = []
    for name in CLOSURE_MODULES:
        path = _resolve(root, name)
        if path is None:
            raise DriftRefused(FILE_MISSING, f"{name} has no source file under {root}")
        paths.append(path)
    return tuple(sorted(set(paths) | set(BOUND_FILES)))


def drift_manifest(root: Path | None = None) -> dict[str, Any]:
    """Each bound file's digest, every difference from the baseline being a reviewed entry."""

    root = root or package_root()
    check_inventory(root)
    check_closure(root)
    files = {path: _file_sha256(root, path) for path in bound_paths(root)}
    stale = sorted(set(DRIFT_TABLE) - set(files))
    if stale:
        raise DriftRefused(UNLISTED_DIFFERENCE, f"the drift table lists files outside the bound set: {stale}")
    for path, sha256 in files.items():
        baseline = BASELINE_SHA256.get(path)
        entry = DRIFT_TABLE.get(path)
        if entry is None:
            if baseline is None:
                raise DriftRefused(UNLISTED_DIFFERENCE, f"{path} did not exist at {BASELINE_COMMIT[:7]} and is not listed")
            if sha256 != baseline:
                raise DriftRefused(UNLISTED_DIFFERENCE, f"{path} differs from {BASELINE_COMMIT[:7]} and is not listed")
            continue
        if sha256 != entry["sha256"]:
            raise DriftRefused(UNLISTED_DIFFERENCE, f"{path} differs from its reviewed drift entry")
        if (entry["change"] == CHANGE_ADDED) != (baseline is None):
            raise DriftRefused(UNLISTED_DIFFERENCE, f"{path}'s drift entry has the wrong change kind")
    r1_files = {}
    for name in R1_MODULES:
        path = _resolve(root, name)
        assert path is not None  # check_r1_modules found every file
        r1_files[path] = _file_sha256(root, path)
    return {
        "baseline_commit": BASELINE_COMMIT,
        "bound_files": files,
        "drift_table_sha256": _sha256(_canonical(DRIFT_TABLE)),
        "r1_files": r1_files,
    }


def check_loaded_tree(root: Path | None = None) -> None:
    """Every loaded closure and R1 module came from its bound file; every inventory name resolves in the closure."""

    root = root or package_root()
    for name in CLOSURE_MODULES + R1_MODULES:
        if name == LAUNCHER_MODULE:
            continue  # it runs as __main__ (check_launch)
        module = sys.modules.get(name)
        if module is None:
            raise DriftRefused(MODULE_ORIGIN, f"{name} is not loaded")
        path = _resolve(root, name)
        expected = (root / path).resolve() if path else None
        spec = getattr(module, "__spec__", None)
        origin = getattr(spec, "origin", None)
        loader = getattr(spec, "loader", None)
        if (
            expected is None
            or not isinstance(origin, str)
            or Path(origin).resolve() != expected
            or Path(getattr(module, "__file__", "") or "").resolve() != expected
            or type(loader) is not importlib.machinery.SourceFileLoader
        ):
            raise DriftRefused(MODULE_ORIGIN, f"{name} was not loaded from its bound source {path}")
    closure_files = {(root / _resolve(root, name)).resolve() for name in CLOSURE_MODULES}  # type: ignore[operator]
    closure = frozenset(CLOSURE_MODULES)
    for module_name, names in REFERENCE_INVENTORY.items():
        module = sys.modules[module_name]
        for attribute in names:
            if not hasattr(module, attribute):
                raise DriftRefused(ENTRY_POINT_UNRESOLVED, f"{module_name}.{attribute} does not resolve")
            value = getattr(module, attribute)
            code = getattr(value, "__code__", None)
            if code is not None and Path(code.co_filename).resolve() not in closure_files:
                raise DriftRefused(ENTRY_POINT_UNRESOLVED, f"{module_name}.{attribute} is not defined in the closure")
            if isinstance(value, type) and value.__module__ not in closure:
                raise DriftRefused(ENTRY_POINT_UNRESOLVED, f"{module_name}.{attribute} is not a class of the closure")
    capture = sys.modules["btc_predictor.research.prospective_r1_capture"]
    outside = sorted(set(capture.COMPANION_MODULES.values()) - set(R1_MODULES))
    if outside:
        raise DriftRefused(REFERENCE_FORM_UNSUPPORTED, f"the companion lookup names modules outside R1: {outside}")


# ---------------------------------------------------------------------------
# The material values (DR6, RR7, Q54)
# ---------------------------------------------------------------------------

VALUES_RULE = (
    "each closure module's values are bound by value (Q54). Its boundary (Q56): every value that can differ "
    "between two launches with identical bound files and runtime, that is whatever import-time code takes "
    "from outside the bound set (the environment, the working directory, files, the clock, randomness, "
    "import order), and the definitional state of every closure value, third-party objects included, every "
    "attribute by its exact class; an alteration of a third-party object's private internal state that no "
    "bound code performs is outside it, as the trusted bootstrap of Q55 is. Bound: every module-level name a "
    "module holds, as its runtime value after import, double-underscore names included (__all__, "
    "__annotations__, __doc__, __name__, __package__), an imported module as the very module loaded under "
    "its name; aside are a package's record of a loaded submodule, which follows import order, and the "
    "import system's records, which follow where the tree is: __file__ and __spec__, bound by the loaded-tree "
    "check, __builtins__ checked as the interpreter's, __loader__ as the spec's, __path__ as the package's own "
    "directory of text entries, present exactly when its spec makes it a package and naming the spec's search "
    "locations, and __cached__, which no load reads, since the launch reads no bytecode; every name written as "
    "text into a form as exact text: module names, imported modules' included, class, function, member, "
    "field, attribute, code, enum-member, type-alias, type-variable, special-form and descriptor names, and "
    "a pattern's text; every "
    "public attribute read as it is, never copied first, so a container of another class refuses; every function by "
    "its whole code (constants, nested code, names and exception table), its defaults, its closure cells, "
    "its globals, marked as its own module's namespace or else bound by every name its code reads, its "
    "builtins as the interpreter's, and its simple name, docstring, annotations, type parameters and "
    "attribute dict; every "
    "class by its every member (methods, static and class methods, properties, cached properties, slots of "
    "its own, nested classes, class constants, the dataclass field mapping and parameters, the ABC registry; "
    "only the ABC caches are left out; properties with their docstring, cached properties with the attribute "
    "they cache under), its bases, metaclass, method resolution order, simple name and type parameters (its "
    "flags aside, one of which the type cache sets as the process runs). Every reference, and every value whose form "
    "is chosen by its class, carries its exact class, marked by whether it is the object its module and "
    "qualified name resolve to, one of the interpreter's own types, or a derived type. Values are read in a "
    "typed canonical form, independent of the process, the ambient Decimal context and the tree: numbers, "
    "text and bytes exactly, their subclasses by their attributes and set slots too, Decimal by its tuple, "
    "Decimal contexts, dates, enums, a path as in the tree, absolute or relative, containers by their exact "
    "type only, dataclass instances and first-party objects by their state, arrays by their dtype, shape and bytes, "
    "dtypes by their text, full description, metadata, alignment, byte order and flags, numpy scalars, "
    "patterns by kind, ufuncs by their name, arity, loops and the module holding them, typing constructs by "
    "their origin and arguments and a type alias by its value; a SQLAlchemy schema object by its exact class "
    "and every attribute it holds (column types by every attribute, defaults, conditional DDL rules, dialect "
    "options with their effective defaults and factory, SQL text, event listeners), a cache SQLAlchemy fills "
    "as an object is used by its presence, and each cache filled as the tables are built, each column "
    "collection's structures and each resolved foreign key agreeing with their source. A value with no "
    "canonical form refuses, so nothing is bound by its type alone; a value nested too deeply refuses. A "
    "digest per module is frozen and verified in the launched corpus process once the closure is imported, "
    "before any R1 module is imported, any table is used or any owner is invoked from R1"
)
_VALUE_DEPTH = 32
# the dataclasses module's stateless singletons (MISSING, KW_ONLY, the default-factory marker)
_DATACLASS_SENTINELS = frozenset({"_HAS_DEFAULT_FACTORY_CLASS", "_KW_ONLY_TYPE", "_MISSING_TYPE"})
# the one entry of a class's namespace left out of its form: the ABC machinery's caches, which
# isinstance checks fill as they run; its registry of registered subclasses is bound instead (NR5-1)
_CLASS_BOOKKEEPING = frozenset({"_abc_impl"})


# the SQLAlchemy schema objects bound by every attribute they hold (NS2-2)
_SCHEMA_ITEMS = (
    "Table", "Column", "CheckConstraint", "PrimaryKeyConstraint", "UniqueConstraint", "ForeignKeyConstraint", "Index",
    "ForeignKey",
)
_OMIT = object()  # an attribute left out of a form, by a stated rule
# SQLAlchemy's memoizing descriptors: an instance attribute shadowing one is a cache it fills from bound state as
# the object is used (a label, a comparator), and its record of them, _memoized_keys, too
_SQLALCHEMY_MEMOS = frozenset({"memoized_attribute", "_memoized_property", "memoized_property", "ro_memoized_property",
                               "memoized_instancemethod"})


def _sqlalchemy_form(value: Any, root: Path, depth: int) -> Any | None:
    """A SQLAlchemy object by its material definition (NR1-1), or ``None`` for another object.

    A schema object (table, column, constraint, index, foreign key) is bound by every attribute it holds,
    each by its exact class and its state (NS2-2): a column type by every attribute (NR7-1), the conditional
    DDL rules, the dialect options, the event listeners. Only the global creation counter is left out, the
    order it gives being bound instead, and the caches SQLAlchemy fills from bound state, each of which must
    agree with its source. Another SQLAlchemy object refuses.
    """

    kind = type(value)
    if not kind.__module__.startswith("sqlalchemy"):
        return None
    if kind.__module__ == "sqlalchemy.sql.schema" and kind.__name__ in _SCHEMA_ITEMS:
        return _schema_item_form(value, root, depth)
    if kind.__module__ == "sqlalchemy.sql.schema" and kind.__name__ == "MetaData":
        return _metadata_form(value, root, depth)
    if kind.__module__.startswith("sqlalchemy.sql.sqltypes") or kind.__module__.startswith("sqlalchemy.types"):
        return _sqlalchemy_type(value, root, depth)
    if kind.__module__ == "sqlalchemy.orm.decl_api" and kind.__name__ == "registry":
        # a declarative registry, by its metadata and the classes it maps, each marked by its identity
        mapped = sorted([_qualified(m.class_), _identity(m.class_)] for m in value.mappers)
        return ["sqlalchemy.registry", _kind(value), _canonical_value(value.metadata, root, depth + 1), mapped]
    if kind.__module__ == "sqlalchemy.sql.functions" and kind.__name__ == "_FunctionGenerator":
        return ["sqlalchemy.func", _kind(value), _canonical_value(dict(vars(value)), root, depth + 1)]  # NR3-2
    if kind.__module__ == "sqlalchemy.sql.elements" and kind.__name__ == "TextClause":
        return _text_form(value, root, depth)
    raise DriftRefused(VALUES_CHANGED, f"the SQLAlchemy object {kind.__qualname__} has no canonical form")


def _schema_kind(value: Any) -> str | None:
    kind = type(value)
    if kind.__module__ == "sqlalchemy.sql.schema" and kind.__name__ in (*_SCHEMA_ITEMS, "MetaData"):
        return kind.__name__
    return None


def _schema_pointer(value: Any) -> Any:
    """A schema object another one refers to, by its exact class and its name, never in full (no cycles)."""

    kind = _schema_kind(value)
    if kind == "Table":
        return ["-> table", _kind(value), str(value.fullname)]
    if kind == "Column":
        table = getattr(value, "table", None)
        return ["-> column", _kind(value), None if table is None else str(table.fullname), str(value.key)]
    if kind == "MetaData":
        return ["-> metadata", _kind(value), sorted(str(name) for name in value.tables)]
    if kind is not None:
        name = getattr(value, "name", None)
        return ["-> " + kind, _kind(value), None if name is None else str(name)]
    raise DriftRefused(VALUES_CHANGED, f"the SQLAlchemy reference {type(value).__qualname__} has no canonical form")


def _schema_sequence(items: Any, root: Path, depth: int) -> Any:
    """Column arguments and expressions, in order: a name as text, a column by its pointer, an expression as SQL."""

    out = []
    for item in items:
        if isinstance(item, str) and type(item) is str:
            out.append(["str", item])
        elif _schema_kind(item) is not None:
            out.append(_schema_pointer(item))
        else:
            out.append(["expression", _kind(item), str(item)])
    return out


def _schema_item_form(item: Any, root: Path, depth: int) -> Any:
    """A schema object by every attribute it holds, by the rules of _schema_attribute (NS2-2)."""

    if depth > _VALUE_DEPTH:
        raise DriftRefused(VALUES_CHANGED, "a schema object nests too deeply to be bound exactly")
    state = []
    for attribute, held in sorted(vars(item).items()):
        form = _schema_attribute(item, attribute, held, root, depth + 1)
        if form is not _OMIT:
            state.append([attribute, form])
    return ["sqlalchemy.schema", _kind(item), state]


def _agrees(item: Any, attribute: str, agreed: bool) -> Any:
    if not agreed:
        raise DriftRefused(VALUES_CHANGED, f"the {type(item).__qualname__} cache {attribute} disagrees with its source")
    return _OMIT


def _schema_attribute(item: Any, attribute: str, held: Any, root: Path, depth: int) -> Any:
    """One attribute of a schema object, in full, by pointer, or left out by a stated rule."""

    kind = _schema_kind(item)
    full = functools.partial(_schema_item_form, root=root, depth=depth + 1)
    if attribute == "dispatch":
        form = _dispatch_form(held, item, root, depth)
        return _OMIT if form is None else form
    if attribute == "_creation_order":
        return _OMIT  # SQLAlchemy's process-wide counter; the order it gives is bound by the table (constraints)
    if attribute == "type" and kind == "Column":
        return _sqlalchemy_type(held, root, depth)
    if attribute in ("default", "server_default", "onupdate", "server_onupdate", "computed", "identity"):
        return _sqlalchemy_default(held, root, depth)
    if attribute in ("table", "parent", "metadata", "constraint", "_table_column", "_sentinel_column"):
        return None if held is None else _schema_pointer(held)  # a back-reference, by pointer
    if attribute == "_columns":
        _check_column_collection(item, held)  # NS2R1-2: its order, its keyed lookup, its set and its proxy index agree
        if kind == "Table":  # the table's columns, in order and in full, each attached to this very table
            for column in held:
                if column.table is not item:
                    raise DriftRefused(VALUES_CHANGED, f"the column {column.key} is not attached to its table")
            return [full(column) for column in held]
        return _schema_sequence(held, root, depth)
    if attribute == "c" and kind == "Table":
        return _agrees(item, attribute, _views(held, item._columns))  # a read-only view of _columns, sharing its state
    if attribute == "constraints" and kind == "Table":
        for constraint in held:
            if constraint.parent is not item:
                raise DriftRefused(VALUES_CHANGED, f"the constraint {constraint.name} is not attached to its table")
        return [full(constraint) for constraint in sorted(held, key=lambda constraint: constraint._creation_order)]
    if attribute == "primary_key" and kind == "Table":
        # NS2R1-4: the very primary-key constraint among the constraints, the only one, bound there
        keys = [constraint for constraint in item.constraints if _schema_kind(constraint) == "PrimaryKeyConstraint"]
        return _agrees(item, attribute, len(keys) == 1 and keys[0] is held)
    if attribute == "foreign_keys" and kind == "Table":
        derived = {key for column in item.columns for key in column.foreign_keys}
        return _agrees(item, attribute, held == derived)  # the columns' foreign keys, bound with each column
    if attribute == "indexes" and kind == "Table":
        for index in held:
            if index.table is not item:
                raise DriftRefused(VALUES_CHANGED, f"the index {index.name} is not attached to its table")
        return sorted((full(index) for index in held), key=_canonical_text)
    if attribute in ("constraints", "foreign_keys") and kind == "Column":
        for related in held:
            if attribute == "foreign_keys" and related.parent is not item:
                raise DriftRefused(VALUES_CHANGED, f"the foreign key {related._colspec} is not attached to its column")
        return sorted((full(related) for related in held), key=_canonical_text)
    if attribute == "elements" and kind == "ForeignKeyConstraint":
        for element in held:
            if element.constraint is not item:
                raise DriftRefused(VALUES_CHANGED, f"the foreign key {element._colspec} is not attached to its constraint")
        return [full(element) for element in held]
    if attribute in ("_pending_colargs", "_table_bound_expressions", "expressions"):
        return _schema_sequence(held, root, depth)
    if attribute == "sqltext":
        return _text_form(held, root, depth)
    if attribute == "dialect_options":
        return _dialect_options_form(held, item, root, depth)  # NS2R1-3: every dialect's set and effective defaults
    if attribute in ("_proxies", "base_columns", "proxy_set") and kind == "Column":
        expected = [] if attribute == "_proxies" else frozenset({item})
        return _agrees(item, attribute, held == expected)  # a table column proxies only itself
    if attribute == "column" and kind == "ForeignKey":
        # resolved from the bound column spec: it must be the very column the spec names
        table = getattr(held, "table", None)
        agreed = table is not None and f"{table.fullname}.{held.key}" == item.target_fullname and table.c.get(held.key) is held
        # NS2R1R2-3: and its table the very one the foreign key's own metadata holds under that name
        parent_table = getattr(item.parent, "table", None)
        metadata = getattr(parent_table, "metadata", None)
        agreed = agreed and metadata is not None and metadata.tables.get(table.key) is table
        return _agrees(item, attribute, agreed)
    if attribute == "_column_tokens" and kind == "ForeignKey":
        source = vars(type(item)).get("_column_tokens")
        return _agrees(item, attribute, source is not None and source.fget(item) == held)
    if attribute == "columns" and kind in ("CheckConstraint", "PrimaryKeyConstraint", "UniqueConstraint", "ForeignKeyConstraint", "Index"):
        return _agrees(item, attribute, _views(held, item._columns))  # a read-only view of _columns, sharing its state
    if attribute == "_create_rule":
        return None if held is None else _reference_form(held, root, depth)  # NS2-2: whether its DDL is emitted
    if attribute == "_ddl_if":
        return None if held is None else ["ddl if", _canonical_value(held.dialect, root, depth),
                                          None if held.callable_ is None else _reference_form(held.callable_, root, depth),
                                          _canonical_value(held.state, root, depth)]
    if attribute == "info":
        return _OMIT if held == {} else _canonical_value(held, root, depth)  # empty: SQLAlchemy's lazy default
    if attribute == "_extra_dependencies":
        return sorted((_schema_pointer(table) for table in held), key=_canonical_text)
    if _sqlalchemy_memo(type(item), attribute):
        # NS2R1-1: a cache SQLAlchemy fills as the object is used, bound by its presence. The launched process
        # binds the values before anything uses a table, so a cache filled before the check refuses; one filled
        # while the tables are built is handled above, each agreeing with its source
        return ["cache filled"]
    return _canonical_value(held, root, depth)


def _views(view: Any, collection: Any) -> bool:
    """Whether a read-only column collection views this very collection and shares its every structure."""

    return getattr(view, "_parent", None) is collection and all(
        getattr(view, part, None) is getattr(collection, part, None) for part in ("_collection", "_index", "_colset", "_proxy_index")
    )


def _check_column_collection(owner: Any, collection: Any) -> None:
    """A column collection's ordered entries, keyed lookup, column set and proxy index must agree (NS2R1-2)."""

    kind = type(collection)
    if not (kind.__module__ == "sqlalchemy.sql.base" and kind.__name__ == "DedupeColumnCollection"):
        raise DriftRefused(VALUES_CHANGED, f"the {type(owner).__qualname__} column collection {kind.__qualname__} is not SQLAlchemy's")
    entries = collection._collection
    expected: dict[Any, Any] = {}
    for position, (key, column, _metrics) in enumerate(entries):
        if key != column.key:  # NS2R1R2-1: each entry under its column's own key
            raise DriftRefused(VALUES_CHANGED, f"the {type(owner).__qualname__} column collection holds {column.key} under {key}")
        expected[position] = (key, column)
        expected.setdefault(key, (key, column))
    index = collection._index
    agreed = set(index) == set(expected) and all(
        type(index[name]) is tuple and len(index[name]) == 2 and index[name][0] == expected[name][0] and index[name][1] is expected[name][1]
        for name in expected
    )
    agreed = agreed and {id(column) for column in collection._colset} == {id(entry[1]) for entry in entries}
    # the proxy index, filled all at once as the collection is first searched: empty, or every entry's column
    # by its own metrics only (NS2R1R2-1: never partly)
    proxies = collection._proxy_index
    agreed = agreed and (not proxies or (
        {id(column) for column in proxies} == {id(entry[1]) for entry in entries}
        and all({id(metric) for metric in metrics} == {id(entry[2]) for entry in entries if entry[1] is column}
                for column, metrics in proxies.items())
    ))
    if not agreed:
        raise DriftRefused(VALUES_CHANGED, f"the {type(owner).__qualname__} column collection disagrees with its entries")


def _dialect_options_form(options: Any, owner: Any, root: Path, depth: int) -> Any:
    """Every dialect's options, set and effective default, by dialect (NS2R1-3). With no dialect read yet it is
    SQLAlchemy's lazy default, left out as an empty info is."""

    kind = type(options)
    if not (kind.__module__ == "sqlalchemy.util._collections" and kind.__name__ == "PopulateDict"):
        raise DriftRefused(VALUES_CHANGED, f"the dialect options {kind.__qualname__} are not SQLAlchemy's")
    # NS2R1R2-2: the factory that makes a dialect's entry on first read must be the owner class's own
    if set(vars(options)) != {"creator"} or options.creator != type(owner)._kw_reg_for_dialect_cls:
        raise DriftRefused(VALUES_CHANGED, f"the {type(owner).__qualname__} dialect options are not made by its class")
    if not options:
        return _OMIT
    dialects = []
    for dialect, arguments in sorted(dict.items(options)):
        argument_kind = type(arguments)
        if not (argument_kind.__module__ == "sqlalchemy.sql.base" and argument_kind.__name__ == "_DialectArgDict"):
            raise DriftRefused(VALUES_CHANGED, f"the {dialect} dialect options {argument_kind.__qualname__} are not SQLAlchemy's")
        dialects.append([str(dialect), _canonical_value(dict(arguments._non_defaults), root, depth + 1),
                         _canonical_value(dict(arguments._defaults), root, depth + 1)])
    return ["dialect options", dialects]


def _sqlalchemy_memo(kind: type, attribute: str) -> bool:
    """Whether the class's attribute is one of SQLAlchemy's memoizing descriptors."""

    for klass in kind.__mro__:
        if attribute in vars(klass):
            static = type(vars(klass)[attribute])
            return static.__module__.startswith("sqlalchemy.util") and static.__name__ in _SQLALCHEMY_MEMOS
    return False


def _metadata_form(value: Any, root: Path, depth: int) -> Any:
    """A metadata object by every attribute: each table in full, and the foreign keys still pending resolution."""

    state = []
    for attribute, held in sorted(vars(value).items()):
        if attribute == "tables":
            form = sorted([str(name), _canonical_value(table, root, depth + 1)] for name, table in held.items())
        elif attribute == "dispatch":
            form = _dispatch_form(held, value, root, depth + 1)
            if form is None:
                continue
        elif attribute == "_fk_memos":
            form = sorted(
                [_canonical_value(key, root, depth + 1), [_schema_pointer(fk) for fk in keys]] for key, keys in held.items()
            )
        else:
            form = _canonical_value(held, root, depth + 1)
        state.append([attribute, form])
    return ["sqlalchemy.MetaData", _kind(value), state]


def _text_form(value: Any, root: Path, depth: int) -> Any:
    """A SQL text clause by its exact class, its text, its bound parameters, its options and what it was cloned from."""

    kind = type(value)
    if not (kind.__module__ == "sqlalchemy.sql.elements" and kind.__name__ == "TextClause"):
        raise DriftRefused(VALUES_CHANGED, f"the SQL text {kind.__qualname__} has no canonical form")
    if depth > _VALUE_DEPTH:
        raise DriftRefused(VALUES_CHANGED, "a SQL text nests too deeply to be bound exactly")
    state = []
    for attribute, held in sorted(vars(value).items()):
        if attribute == "_is_clone_of":
            form = None if held is None else _text_form(held, root, depth + 1)
        elif attribute == "_bindparams":
            form = sorted([str(key), _kind(parameter), repr(parameter.value), repr(parameter.type)] for key, parameter in held.items())
        elif attribute == "_propagate_attrs":
            form = _canonical_value(dict(held), root, depth + 1)
        else:
            form = _canonical_value(held, root, depth + 1)
        state.append([attribute, form])
    return ["sqlalchemy.text", _kind(value), state]


def _sqlalchemy_type(value: Any, root: Path, depth: int) -> Any:
    """A column type by its exact class and every attribute it holds, its event listeners by their forms (NR7-1)."""

    kind = type(value)
    if not (kind.__module__.startswith("sqlalchemy.sql.sqltypes") or kind.__module__.startswith("sqlalchemy.types")):
        raise DriftRefused(VALUES_CHANGED, f"the column type {kind.__module__}.{kind.__qualname__} is not a SQLAlchemy type")
    state = []
    for name, held in sorted(vars(value).items()):
        if _sqlalchemy_memo(kind, name):
            state.append([name, ["cache filled"]])  # NS2R1-1: by its presence, as a schema object's caches are
            continue
        form = _dispatch_form(held, value, root, depth + 1) if name == "dispatch" else _canonical_value(held, root, depth + 1)
        if form is not None or name != "dispatch":
            state.append([name, form])
    return ["sqlalchemy.type", _kind(value), state]


_SQLALCHEMY_IDENTITY_OPTIONS = (
    "always", "on_null", "start", "increment", "minvalue", "maxvalue", "nominvalue", "nomaxvalue", "cycle", "cache", "order",
)


def _sqlalchemy_default(value: Any, root: Path, depth: int) -> Any:
    """A column default, server default, computed column or identity, by its exact class and its definition."""

    if value is None:
        return None
    kind = type(value)
    if kind.__module__ == "sqlalchemy.sql.schema" and kind.__name__ == "Identity":
        return [_kind(value), [[option, _canonical_value(getattr(value, option), root, depth + 1)] for option in _SQLALCHEMY_IDENTITY_OPTIONS]]
    if kind.__module__ == "sqlalchemy.sql.schema" and kind.__name__ in ("ScalarElementColumnDefault", "CallableColumnDefault", "ColumnDefault"):
        arg = value.arg
        return [_kind(value), _reference_form(arg, root, depth + 1) if callable(arg) else _canonical_value(arg, root, depth + 1)]
    if kind.__module__ == "sqlalchemy.sql.schema" and kind.__name__ in ("DefaultClause", "Computed"):
        text = getattr(value, "arg", None) if kind.__name__ == "DefaultClause" else getattr(value, "sqltext", None)
        return [_kind(value), str(text), getattr(value, "persisted", None), getattr(value, "for_update", None)]
    raise DriftRefused(VALUES_CHANGED, f"the SQLAlchemy default {kind.__qualname__} has no canonical form")


def _dispatch_form(dispatch: Any, owner: Any, root: Path, depth: int) -> Any:
    """A SQLAlchemy event dispatcher by every listener of every event (NR7-1). Its class, which SQLAlchemy makes
    and no name resolves to, must be the very class of its owner's class-level dispatcher."""

    kind = type(dispatch)
    if type(getattr(type(owner), "dispatch", None)) is not kind:
        raise DriftRefused(VALUES_CHANGED, f"the {type(owner).__qualname__} dispatcher is not its class's own")
    events = []
    for event in dispatch._event_names:
        listeners = [_listener_form(listener, root, depth + 1) for listener in getattr(dispatch, event)]
        if listeners:
            events.append([event, listeners])
    if not events:
        return None  # no listener on any event: SQLAlchemy's lazily made default, left out as an empty info is
    return ["sqlalchemy.dispatch", _qualified(kind), events]


def _listener_form(listener: Any, root: Path, depth: int) -> Any:
    kind = type(listener)
    if kind.__module__ == "sqlalchemy.util.langhelpers" and kind.__name__ == "portable_instancemethod":
        # a method of a schema object, by its name and its target's exact class
        return [_kind(listener), str(listener.name), _kind(listener.target), _canonical_value(dict(listener.kwargs), root, depth + 1)]
    return _reference_form(listener, root, depth + 1)


def _code_form(code: types.CodeType, root: Path, depth: int) -> Any:
    """A code object by everything that makes its behaviour: its bytecode, its exception table (NR4-2), its
    constants (NR3-1), nested code, names, variables and flags; only its line table, which locates
    tracebacks, is left out."""

    if depth > _VALUE_DEPTH:
        raise DriftRefused(VALUES_CHANGED, "code nests too deeply to be bound exactly")
    _exact_text(code.co_name, code.co_qualname, *code.co_names, *code.co_varnames, *code.co_freevars, *code.co_cellvars)
    constants = [
        _code_form(constant, root, depth + 1) if isinstance(constant, types.CodeType) else _canonical_value(constant, root, depth + 1)
        for constant in code.co_consts
    ]
    return [
        "code", code.co_qualname, code.co_name, code.co_firstlineno, code.co_argcount, code.co_posonlyargcount, code.co_kwonlyargcount,
        code.co_stacksize, code.co_nlocals,
        code.co_flags, _sha256(code.co_code), _sha256(code.co_exceptiontable), constants, list(code.co_names),
        list(code.co_varnames), list(code.co_freevars), list(code.co_cellvars),
    ]


_REFERENCE_PATH: contextvars.ContextVar[tuple[int, ...]] = contextvars.ContextVar("r1_reference_path", default=())


def _reference_form(value: Any, root: Path | None = None, depth: int = 0) -> Any:
    """A callable or class by identity and, for Python code, by its whole code, defaults and closure (NR2-2, NR3-1).

    A ufunc is bound by its name, arity and loops, a wrapper by what it wraps, a bound method by its
    object (NR3-2). A reference met again on its own path is a cycle, bound by its name.
    """

    root = root or package_root()
    if depth > _VALUE_DEPTH:
        raise DriftRefused(VALUES_CHANGED, "a reference nests too deeply to be bound exactly")
    _exact_names(value)  # NS2R1R6-1
    name = f"{getattr(value, '__module__', None)}.{getattr(value, '__qualname__', getattr(value, '__name__', '?'))}"
    path = _REFERENCE_PATH.get()
    if id(value) in path:
        return ["cycle", name]
    token = _REFERENCE_PATH.set(path + (id(value),))
    try:
        kind = type(value)
        if kind is types.MethodType:  # NR4-3: its function and its receiver
            return ["bound", name, _reference_form(value.__func__, root, depth + 1), _canonical_value(value.__self__, root, depth + 1)]
        code = getattr(value, "__code__", None) if kind is types.FunctionType else None  # NR7-1: a function, exactly
        if isinstance(code, types.CodeType):
            identity = [_identity(value), _globals_identity(value)]  # NR6-1: its own module's namespace, or marked
            cells = [
                ["empty"] if _cell_empty(cell) else _canonical_value(cell.cell_contents, root, depth + 1)
                for cell in (getattr(value, "__closure__", None) or ())
            ]
            foreign = []
            if identity[1] == "foreign":  # NR6-1: a namespace not its module's, bound by every global it reads
                namespace = getattr(value, "__globals__", None) or {}
                foreign = [[global_name, _canonical_value(namespace[global_name], root, depth + 1)]
                           for global_name in sorted(_code_names(code)) if global_name in namespace]
            if value.__builtins__ is not vars(sys.modules["builtins"]):
                raise DriftRefused(VALUES_CHANGED, f"{name}'s builtins are not the interpreter's")
            # NS2R1R4-2: its every other public attribute: simple name, docstring, annotations, type
            # parameters and attribute dict (a wrapper's __wrapped__ among them)
            # NS2R1R5-1: each read as it is, never copied first, so a container of another class refuses
            public = [value.__name__, _canonical_value(value.__doc__, root, depth + 1),
                      _canonical_value(value.__annotations__, root, depth + 1),
                      _canonical_value(value.__type_params__, root, depth + 1),
                      _canonical_value(vars(value), root, depth + 1)]
            return [
                "reference", name, identity, foreign, _code_form(code, root, depth + 1),  # a function, exactly
                _canonical_value(value.__defaults__, root, depth + 1),
                _canonical_value(value.__kwdefaults__, root, depth + 1), cells, public,
            ]
        if kind.__module__ == "numpy" and kind.__name__ == "ufunc":
            # a ufunc carries no qualified name: it is bound by its name, arity and loops, and by the module of
            # _UFUNC_HOMES that holds this very ufunc under its name, or marked as held by none
            homes = [home for home in _UFUNC_HOMES if home in sys.modules and vars(sys.modules[home]).get(value.__name__) is value]
            held = homes[0] if homes else "unnamed"
            return ["ufunc", _kind(value), value.__name__, held, value.nin, value.nout, list(getattr(value, "types"))]
        wrapped = getattr(value, "__wrapped__", None) if not isinstance(value, type) else None
        if wrapped is None and kind.__module__.startswith("numpy") and not isinstance(value, type):
            wrapped = getattr(value, "_implementation", None)
        if wrapped is not None and wrapped is not value:
            return ["wrapper", name, _identity(value), _kind(value), _reference_form(wrapped, root, depth + 1)]
        if kind is functools.partial:
            return ["partial", _reference_form(value.func, root, depth + 1), _canonical_value(value.args, root, depth + 1),
                    _canonical_value(value.keywords, root, depth + 1)]
        bound = getattr(value, "__self__", None)
        if bound is not None and not isinstance(bound, types.ModuleType) and not isinstance(value, type):
            return ["bound", name, _kind(value), _canonical_value(bound, root, depth + 1)]
        if isinstance(value, type):
            identity = _identity(value)
            if identity == "local" and _first_party(getattr(value, "__module__", None)):
                return ["class", name, identity, _kind(value), _class_form(value, root, depth + 1)]  # made in a function
            return ["class", name, identity, _kind(value)]  # NR5-2: the very class its name names; its metaclass
        return ["reference", name, _identity(value), _kind(value)]
    finally:
        _REFERENCE_PATH.reset(token)


def _identity(value: Any) -> str:
    """``named`` when the object is what its module and qualified name resolve to, ``local`` when made inside a
    function, and ``unnamed`` otherwise: a substitute under a borrowed name is never bound as the original (NR5-2).

    Resolution reads each namespace on the way, and at a class member looks through a property's getter,
    setter and deleter, a static or class method's function and a cached property's function (NR6-3).
    """

    module_name, qualname = getattr(value, "__module__", None), getattr(value, "__qualname__", None)
    if not isinstance(module_name, str) or not isinstance(qualname, str):
        return "unnamed"
    if "<locals>" in qualname:
        return "local"
    target: Any = sys.modules.get(module_name)
    if isinstance(value, type) and value in _INTERPRETER_TYPES and not isinstance(target, types.ModuleType):
        return "interpreter"
    for part in qualname.split("."):
        if isinstance(target, (type, types.ModuleType)):
            target = vars(target).get(part)
        else:
            return _derived(value)
    candidates = [target]
    if target is not value and isinstance(value, type) and value in _INTERPRETER_TYPES:
        return "interpreter"  # NR7-1: one of the interpreter's own types, which no name resolves to
    if isinstance(target, property):
        candidates = [target.fget, target.fset, target.fdel]
    elif isinstance(target, (staticmethod, classmethod)):
        candidates = [target.__func__]
    elif isinstance(target, functools.cached_property):
        candidates = [target.func]
    return "named" if any(candidate is value for candidate in candidates) else _derived(value)


# the modules a ufunc in the closure is held by: numpy's own, and scipy's special functions
_UFUNC_HOMES = ("numpy", "scipy.special")
# the types reached only as the type of an object a module holds, which no name resolves to: numpy's dtype
# metaclass and its array-function dispatcher
_DERIVED_TYPES = (("numpy", "dtype"), ("numpy", "concatenate"))
# the interpreter's own types, which no module and qualified name resolve to (``builtins.function``)
_INTERPRETER_TYPES = frozenset((
    types.FunctionType, types.CodeType, types.MappingProxyType, types.SimpleNamespace, types.CellType,
    types.GeneratorType, types.CoroutineType, types.AsyncGeneratorType, types.MethodType, types.BuiltinFunctionType,
    types.WrapperDescriptorType, types.MethodWrapperType, types.MethodDescriptorType, types.ClassMethodDescriptorType,
    types.ModuleType, types.TracebackType, types.FrameType, types.GetSetDescriptorType, types.MemberDescriptorType,
    types.GenericAlias, types.UnionType, types.EllipsisType, types.NoneType, types.NotImplementedType,
))


def _exact_names(value: Any) -> None:
    """NS2R1R6-1: a module's, class's or function's names are written into the forms as text, so each must be
    text of the exact class; a name of another class refuses, never written as the same text."""

    for part in ("__module__", "__qualname__", "__name__"):
        held = getattr(value, part, None)
        if held is not None and type(held) is not str:
            raise DriftRefused(VALUES_CHANGED, f"a {part} is text of another class ({type(held).__qualname__})")


def _exact_text(*values: Any) -> None:
    """Names read as plain text (class members, fields, module attributes, code names) must be exact text."""

    for value in values:
        if type(value) is not str:
            raise DriftRefused(VALUES_CHANGED, f"a name is text of another class ({type(value).__qualname__})")


def _qualified(kind: Any) -> str:
    """NS2R1R8-1: a class's qualified name for a form, its names checked as exact text first. Every form that
    writes a class's qualified name builds it here, so none is written without the check."""

    _exact_names(kind)
    return f"{kind.__module__}.{kind.__qualname__}"


def _kind(value: Any) -> list[str]:
    """An object's exact class, by its qualified name and its identity: a value whose form is chosen by its
    class's name, or by an ``isinstance`` test, is never bound as one of a class borrowing that name (NR7-1)."""

    kind = type(value)
    _exact_names(kind)
    return [_qualified(kind), _identity(kind)]


def _derived(value: Any) -> str:
    """``derived`` for a type of _DERIVED_TYPES, the type of the very object its module holds; ``unnamed`` otherwise."""

    if isinstance(value, type):
        for module_name, attribute in _DERIVED_TYPES:
            module = sys.modules.get(module_name)
            if module is not None and type(vars(module).get(attribute)) is value:
                return "derived"
    return "unnamed"


def _code_names(code: types.CodeType) -> set[str]:
    """Every global or attribute name a code object and its nested code read."""

    names = set(code.co_names)
    for constant in code.co_consts:
        if isinstance(constant, types.CodeType):
            names |= _code_names(constant)
    return names


def _globals_identity(function: Any) -> str:
    """``home`` when a function's globals are its own module's namespace, ``foreign`` otherwise (NR6-1)."""

    module = sys.modules.get(getattr(function, "__module__", None) or "")
    return "home" if module is not None and getattr(function, "__globals__", None) is vars(module) else "foreign"


def _cell_empty(cell: Any) -> bool:
    try:
        cell.cell_contents
    except ValueError:
        return True
    return False


def _canonical_value(value: Any, root: Path, depth: int = 0) -> Any:
    """A value in a typed canonical form, the same in every process, every context and from every tree."""

    if depth > _VALUE_DEPTH:
        raise DriftRefused(VALUES_CHANGED, "a value nests too deeply to be bound exactly")  # NR1-2: never collapsed
    kind = type(value)
    if value is None or kind is bool:
        return [kind.__name__, value]
    if kind is int:
        return ["int", str(value)]
    if kind is float:
        return ["float", value.hex()]
    if kind is complex:
        return ["complex", value.real.hex(), value.imag.hex()]
    if kind is str:
        return ["str", value]
    if kind is bytes:
        return ["bytes", value.hex()]
    if kind is decimal.Decimal:
        sign, digits, exponent = value.as_tuple()  # NR1-2: independent of the ambient context
        return ["Decimal", sign, "".join(map(str, digits)), str(exponent)]
    if kind is decimal.Context:
        return ["Context", _canonical_value(context_parameters(value), root, depth + 1)]
    if kind.__module__ == "fractions" and kind.__name__ == "Fraction":
        return ["Fraction", _kind(value), str(value.numerator), str(value.denominator)]
    if kind.__module__ == "datetime":
        return [kind.__name__, _kind(value), repr(value)]
    if kind.__module__ == "enum" or any(base.__module__ == "enum" and base.__name__ == "Enum" for base in kind.__mro__):
        if hasattr(value, "name") and hasattr(value, "value"):
            _exact_text(value.name)
            return ["enum", _qualified(kind), _identity(kind), value.name, _canonical_value(value.value, root, depth + 1)]
    if isinstance(value, (str, int, float, bytes)):  # a subclass, by its type and its plain value (quoted_name)
        plain = (str, int, float, bytes)[[isinstance(value, base) for base in (str, int, float, bytes)].index(True)]
        return ["subclass", _qualified(kind), _identity(kind), _canonical_value(plain(value), root, depth + 1),
                _instance_state(value, root, depth + 1)]
    if isinstance(value, os.PathLike):
        path = Path(os.fspath(value))
        if path.is_absolute() and path.is_relative_to(root):  # NS2-1: inside the tree, absolute, never a relative path
            return ["path", _kind(value), "in tree", str(path.relative_to(root))]
        return ["path", _kind(value), "absolute" if path.is_absolute() else "relative", str(path)]
    # NR7-1: containers by their exact type; a subclass, which may hold other state, has no form here
    if kind is tuple or kind is list:
        return [kind.__name__, [_canonical_value(item, root, depth + 1) for item in value]]
    if kind is frozenset or kind is set:
        return [kind.__name__, sorted((_canonical_value(item, root, depth + 1) for item in value), key=_canonical_text)]
    if kind is dict or kind is types.MappingProxyType:
        items = [[_canonical_value(key, root, depth + 1), _canonical_value(item, root, depth + 1)] for key, item in value.items()]
        return [kind.__name__, sorted(items, key=_canonical_text)]
    if isinstance(value, (tuple, list, frozenset, set, dict, types.MappingProxyType)):
        raise DriftRefused(VALUES_CHANGED, f"the container subclass {kind.__module__}.{kind.__qualname__} has no canonical form")
    if dataclasses.is_dataclass(value) and not isinstance(value, type):
        fields = [[field.name, _canonical_value(getattr(value, field.name), root, depth + 1)] for field in dataclasses.fields(value)]
        return ["dataclass", _qualified(kind), _identity(kind), fields]  # NR6-2: the very class
    form = _sqlalchemy_form(value, root, depth)
    if form is not None:
        return form
    if kind.__module__ == "numpy" and kind.__name__ == "ndarray":
        return ["ndarray", _kind(value), _canonical_value(value.dtype, root, depth + 1), list(value.shape), _sha256(value.tobytes())]
    if kind.__module__.startswith("numpy") and kind.__name__.endswith("DType"):
        # NS2R1R3-1: its text, its full description, its metadata, its alignment, byte order and flags
        return ["dtype", _kind(value), str(value), _canonical_value(value.descr, root, depth + 1),
                _canonical_value(value.metadata, root, depth + 1), bool(value.isalignedstruct), value.byteorder, int(value.flags)]
    if kind.__module__ == "numpy" and hasattr(value, "item") and hasattr(value, "dtype"):
        return ["numpy", _kind(value), _canonical_value(value.dtype, root, depth + 1), _canonical_value(value.item(), root, depth + 1)]
    if kind.__module__ == "numpy" and kind.__name__ == "ufunc":
        return _reference_form(value, root, depth + 1)  # NR3-2: a ufunc has no __qualname__
    if kind.__module__ == "re" and kind.__name__ == "Pattern":
        if isinstance(value.pattern, str):
            _exact_text(value.pattern)
            return ["pattern", _kind(value), "str", value.pattern, value.flags]  # NR1-2: text and bytes never collide
        return ["pattern", _kind(value), "bytes", value.pattern.hex(), value.flags]
    if isinstance(value, types.ModuleType):
        return _module_form(value)
    if kind.__module__ in ("types", "typing", "collections.abc") or kind.__name__ in ("UnionType", "TypeAliasType", "GenericAlias"):
        if not isinstance(value, (types.FunctionType, types.BuiltinFunctionType, type)):
            return _typing_form(value, root, depth)
    if isinstance(value, (types.FunctionType, types.BuiltinFunctionType, types.MethodType, type, functools.partial)) or (
        callable(value) and hasattr(value, "__qualname__")
    ):
        return _reference_form(value, root, depth + 1)  # a ufunc, an array-function dispatcher, a builtin, a class
    if _first_party(kind.__module__) and hasattr(value, "__dict__"):
        state = [[key, _canonical_value(item, root, depth + 1)] for key, item in sorted(vars(value).items())]
        return ["object", _qualified(kind), _identity(kind), state]
    if kind.__module__ == "__future__" and kind.__name__ == "_Feature":
        return ["future", _kind(value), repr(value)]
    if kind.__module__ == "dataclasses" and kind.__name__ == "Field":  # NR5-1: every slot of a field
        return ["dataclass field", _kind(value), [[slot, _canonical_value(getattr(value, slot), root, depth + 1)] for slot in kind.__slots__]]
    if kind.__module__ == "dataclasses" and kind.__name__ == "_DataclassParams":
        return ["dataclass params", _kind(value), [[slot, _canonical_value(getattr(value, slot), root, depth + 1)] for slot in kind.__slots__]]
    if kind.__module__ == "dataclasses" and kind.__name__ == "_FIELD_BASE":
        _exact_text(value.name)
        return ["dataclass field kind", _kind(value), value.name]
    if kind is object or (kind.__module__ == "dataclasses" and kind.__name__ in _DATACLASS_SENTINELS):
        return ["sentinel", *_kind(value)]  # a stateless singleton marker, by its exact type
    if kind is range:
        return ["range", value.start, value.stop, value.step]
    if value is Ellipsis:
        return ["ellipsis"]
    # NR3-2: no value is bound by its type alone; one with no canonical form refuses until it has one
    raise DriftRefused(VALUES_CHANGED, f"a value of type {kind.__module__}.{kind.__qualname__} has no canonical form")


def _instance_state(value: Any, root: Path, depth: int) -> Any:
    """Everything an instance holds besides its plain value: its attributes and its set slots (NS2-2, a
    ``quoted_name``'s quoting). A slot SQLAlchemy fills as a memo of a method (``lower``, ``upper``) is left out."""

    kind = type(value)
    state = [[name, _canonical_value(held, root, depth + 1)] for name, held in sorted(getattr(value, "__dict__", {}).items())]
    slots = []
    for klass in kind.__mro__:
        declared = vars(klass).get("__slots__", ())
        slots.extend([declared] if isinstance(declared, str) else declared)
    for slot in sorted(set(slots) - {"__dict__", "__weakref__"}):
        if f"_memoized_method_{slot}" in dir(kind) or f"_memoized_attr_{slot}" in dir(kind):
            continue
        try:
            held = getattr(value, slot)
        except AttributeError:
            state.append([slot, ["unset"]])
            continue
        state.append([slot, _canonical_value(held, root, depth + 1)])
    return state


def _module_form(module: types.ModuleType) -> Any:
    """A module by its name, marked by whether it is the module the interpreter loaded under that name (NR7-1)."""

    name = getattr(module, "__name__", None)
    _exact_names(module)  # NS2R1R7-1: an imported module's name as exact text too
    loaded = isinstance(name, str) and sys.modules.get(name) is module
    return ["module", name if isinstance(name, str) else None, "loaded" if loaded else "unloaded", _kind(module)]


def _typing_form(value: Any, root: Path, depth: int) -> Any:
    """A typing construct by its exact class and what it is made of, every class in it by its identity, and never
    by its repr (NR7-1): a type alias by its value, a special form by whether ``typing`` holds it under its name,
    a type variable by its bound and constraints, and any other construct by its origin and its arguments."""

    if depth > _VALUE_DEPTH:
        raise DriftRefused(VALUES_CHANGED, "a typing construct nests too deeply to be bound exactly")
    kind = type(value)
    path = _REFERENCE_PATH.get()
    if id(value) in path:
        return ["cycle", _kind(value), getattr(value, "__name__", None)]
    token = _REFERENCE_PATH.set(path + (id(value),))
    try:
        _exact_names(value)  # a type alias's and a type variable's names as exact text
        if kind.__name__ == "TypeAliasType":
            parameters = [_canonical_value(parameter, root, depth + 1) for parameter in value.__type_params__]
            module = sys.modules.get(value.__module__)
            held = "named" if module is not None and vars(module).get(value.__name__) is value else "unnamed"
            return ["type alias", _kind(value), value.__module__, value.__name__, held, parameters,
                    _canonical_value(value.__value__, root, depth + 1)]
        if kind.__name__ in ("_SpecialForm", "_LiteralSpecialForm"):
            name = getattr(value, "_name", None)
            if name is not None:
                _exact_text(name)
            held = "named" if isinstance(name, str) and vars(sys.modules["typing"]).get(name) is value else "unnamed"
            return ["special form", _kind(value), name, held]
        if kind.__name__ in ("TypeVar", "ParamSpec", "TypeVarTuple"):
            bound = getattr(value, "__bound__", None)
            constraints = getattr(value, "__constraints__", ())
            variance = [getattr(value, part, None) for part in ("__covariant__", "__contravariant__", "__infer_variance__")]
            return ["type variable", _kind(value), value.__name__, _canonical_value(bound, root, depth + 1),
                    _canonical_value(constraints, root, depth + 1), variance]
        origin, arguments = get_origin(value), get_args(value)
        if origin is None:
            raise DriftRefused(VALUES_CHANGED, f"the typing construct {kind.__module__}.{kind.__qualname__} has no canonical form")
        return ["typing", _kind(value), _canonical_value(origin, root, depth + 1),
                [_canonical_value(argument, root, depth + 1) for argument in arguments]]
    finally:
        _REFERENCE_PATH.reset(token)


def _canonical_text(form: Any) -> str:
    return json.dumps(form, sort_keys=True, separators=(",", ":"))


def _member_form(held: Any, owner: type, root: Path, depth: int) -> Any:
    """A class member by what it does: a method's or a property's code, a slot, a nested class, or its value (NR4-1)."""

    # NR7-1: every member form carries the member's exact class, so a subclass of property is not a property
    if isinstance(held, (staticmethod, classmethod)):  # its function, and its attributes (name, docstring...)
        return [type(held).__name__, _kind(held), _reference_form(held.__func__, root, depth + 1),
                _canonical_value(vars(held), root, depth + 1)]
    if isinstance(held, property):  # its getter, setter and deleter, and its docstring
        return ["property", _kind(held), *(None if part is None else _reference_form(part, root, depth + 1) for part in (held.fget, held.fset, held.fdel)),
                _canonical_value(held.__doc__, root, depth + 1)]
    if isinstance(held, functools.cached_property):  # its function, the attribute it caches under, its docstring
        return ["cached_property", _kind(held), _reference_form(held.func, root, depth + 1), held.attrname,
                _canonical_value(held.__doc__, root, depth + 1), _canonical_value(vars(held), root, depth + 1)]
    kind = type(held)
    if kind is types.MemberDescriptorType or kind is types.GetSetDescriptorType:
        _exact_text(held.__name__)
        return ["descriptor", _kind(held), held.__name__, held.__objclass__ is owner]  # a slot of this very class
    if kind.__module__ == "collections" and kind.__name__ == "_tuplegetter":
        return ["tuplegetter", _kind(held), _canonical_value(held.__reduce__()[1], root, depth + 1)]
    if isinstance(held, type) and held.__module__ == owner.__module__ and held.__qualname__.startswith(owner.__qualname__ + "."):
        return _class_form(held, root, depth + 1)  # a nested class, in full
    return _canonical_value(held, root, depth + 1)  # a method, a constant, an enum member: fail-closed


def _class_form(cls: type, root: Path, depth: int = 0) -> Any:
    """A class the module defines, by every member of its namespace, its bases and metaclass, and its fields."""

    if depth > _VALUE_DEPTH:
        raise DriftRefused(VALUES_CHANGED, "a class nests too deeply to be bound exactly")
    _exact_names(cls)  # NS2R1R6-1: its names, and its members' and fields' names, as exact text
    _exact_text(*vars(cls))
    members = [
        [member, _member_form(held, cls, root, depth)] for member, held in sorted(vars(cls).items()) if member not in _CLASS_BOOKKEEPING
    ]
    if "_abc_impl" in vars(cls):  # the subclasses registered with it, which isinstance answers by
        registry = _abc._get_dump(cls)[0]
        members.append(["abc registry", sorted(
            [_qualified(ref()), _identity(ref())] for ref in registry if ref() is not None
        )])
    fields = []
    if dataclasses.is_dataclass(cls):
        for field in dataclasses.fields(cls):
            default = ["missing"] if field.default is dataclasses.MISSING else _canonical_value(field.default, root, depth + 1)
            factory = None if field.default_factory is dataclasses.MISSING else _reference_form(field.default_factory, root, depth + 1)
            _exact_text(field.name)
            fields.append([field.name, default, factory, field.init, field.compare, field.kw_only is True])
    bases = [[_qualified(base), _identity(base)] for base in cls.__bases__]
    order = [[_qualified(klass), _identity(klass)] for klass in cls.__mro__]
    # NS2R1R4-1: its simple name and type parameters too; its layout follows from its bases and slots, and
    # its flags, one of which the type cache sets as the process runs, are left out
    public = [cls.__name__, _canonical_value(cls.__type_params__, root, depth + 1), order]
    return ["class", cls.__qualname__, bases, _kind(cls), members, fields, public]  # its metaclass, by identity (NR7-1)


# the import system's records in a module's namespace, which follow where the tree is (NS2R1R4-3): its file,
# spec and loader, bound by check_loaded_tree; its builtins, which must be the interpreter's, its loader, which
# must be the spec's, and its package path, which must be its own directory, checked here; and its bytecode
# cache path, which no load reads, since the launch reads no bytecode
_IMPORT_RECORDS = frozenset({"__builtins__", "__cached__", "__file__", "__loader__", "__path__", "__spec__"})


def _check_import_record(module: Any, attribute: str, value: Any) -> None:
    """The records no other check binds must be the interpreter's: its builtins, and the spec's own loader."""

    if attribute == "__builtins__" and value is not vars(sys.modules["builtins"]) and value is not sys.modules["builtins"]:
        raise DriftRefused(VALUES_CHANGED, f"{module.__name__}'s builtins are not the interpreter's")
    if attribute == "__loader__" and value is not getattr(vars(module).get("__spec__"), "loader", None):
        raise DriftRefused(VALUES_CHANGED, f"{module.__name__}'s loader is not its spec's")
    if attribute == "__path__":  # NS2R1R4-3: a package's path is its own directory, the one its file is in
        file = vars(module).get("__file__")
        locations = getattr(vars(module).get("__spec__"), "submodule_search_locations", None) or []
        if (type(value) is not list or not isinstance(file, str) or any(type(entry) is not str for entry in value)  # NS2R1R5-2
                or [Path(entry).resolve() for entry in value] != [Path(file).resolve().parent]
                or [Path(entry).resolve() for entry in value] != [Path(entry).resolve() for entry in locations]):
            raise DriftRefused(VALUES_CHANGED, f"{module.__name__}'s package path is not its own directory")


def module_values(module: Any, root: Path | None = None) -> list[Any]:
    """One closure module's values, by name: its constants, its functions' code and defaults, its classes in full (Q54)."""

    root = root or package_root()
    name = module.__name__
    _exact_names(module)
    _exact_text(*vars(module))  # NS2R1R6-1: every attribute name as exact text
    # NS2R1R6-2: a module holds a package path exactly when its spec makes it a package
    locations = getattr(vars(module).get("__spec__"), "submodule_search_locations", None)
    if (locations is not None) != ("__path__" in vars(module)):
        raise DriftRefused(VALUES_CHANGED, f"{name}'s package path disagrees with its spec")
    entries: list[Any] = []
    for attribute, value in sorted(vars(module).items()):
        if attribute in _IMPORT_RECORDS:  # NS2R1R3-2: bound by the loaded-tree and process checks instead
            _check_import_record(module, attribute, value)
            continue
        if isinstance(value, types.ModuleType):  # NR7-1: an imported module, the very one loaded under its name
            if value.__name__ == f"{name}.{attribute}" and sys.modules.get(value.__name__) is value:
                continue  # the import system's record of a loaded submodule, present as import order has it
            entries.append([attribute, "module", _module_form(value)])
            continue
        if isinstance(value, types.FunctionType):
            kind = "function" if value.__module__ == name else "reference"  # NR2-2: an imported function too
            entries.append([attribute, kind, _reference_form(value, root)])  # code, defaults and closure
            continue
        if isinstance(value, type):
            if value.__module__ != name:
                entries.append([attribute, "reference", _reference_form(value, root)])  # an imported class
                continue
            entries.append([attribute, "class", _class_form(value, root)])  # NR4-1: every member
            continue
        entries.append([attribute, "value", _canonical_value(value, root)])  # callables by their identity too
    return entries


def values_manifest(root: Path | None = None) -> dict[str, str]:
    """Each closure module's values digest, from the modules as loaded."""

    root = root or package_root()
    digests = {}
    for name in CLOSURE_MODULES:
        module = sys.modules.get(name)
        if module is None:
            raise DriftRefused(VALUES_CHANGED, f"{name} is not loaded")
        digests[name] = _sha256(_canonical_text(module_values(module, root)).encode())
    return digests


def check_values(root: Path | None = None) -> dict[str, str]:
    """The closure's values as frozen (Q54); verified in the launched process before any owner runs."""

    found = values_manifest(root)
    changed = sorted(name for name in CLOSURE_MODULES if found[name] != VALUES_SHA256.get(name))
    if changed:
        raise DriftRefused(VALUES_CHANGED, f"the values of {changed} differ from their frozen digests")
    return found


# ---------------------------------------------------------------------------
# The trace (R2-7)
# ---------------------------------------------------------------------------

_Result = TypeVar("_Result")


def trace_owner_calls(fn: Callable[..., _Result], /, *args: Any, **kwargs: Any) -> tuple[_Result, tuple[tuple[str, str, bool], ...]]:
    """Run ``fn``, recording each call from R1 into first-party code outside R1 and the tests.

    A call is R1's when the nearest first-party frame above it is an R1 frame, so an
    owner reached through a standard-library or third-party frame (a dispatcher, a
    ``sorted`` key, an engine callback) is recorded too (S4B-3). Each call is
    ``(module, qualified name, pinned)``, where ``pinned`` says the owner was invoked
    under the frozen Decimal context.
    """

    r1 = frozenset(R1_MODULES)
    calls: set[tuple[str, str, bool]] = set()

    def profile(frame: Any, event: str, arg: Any) -> None:
        if event != "call":
            return
        callee = frame.f_globals.get("__name__")
        if not isinstance(callee, str) or not _first_party(callee) or callee in r1:
            return
        if callee == TEST_PACKAGE or callee.startswith(TEST_PACKAGE + "."):
            return
        caller = frame.f_back
        while caller is not None and not _first_party(caller.f_globals.get("__name__")):
            caller = caller.f_back  # a standard-library or third-party frame between (S4B-3)
        if caller is None or caller.f_globals.get("__name__") not in r1:
            return
        calls.add((callee, frame.f_code.co_qualname, _settings(decimal.getcontext()) == _FROZEN_SETTINGS))

    previous = sys.getprofile()
    sys.setprofile(profile)
    try:
        result = fn(*args, **kwargs)
    finally:
        sys.setprofile(previous)
    return result, tuple(sorted(calls))


def resolved_inventory() -> tuple[frozenset[tuple[str, str]], frozenset[str]]:
    """Each inventory name as written and as defined, and the modules defining them.

    A name R1 imports through a package's re-export (``btc_predictor.data.EtfFlow``)
    runs in the module that defines it (``btc_predictor.data.etf_flows``), so a
    function or class counts under both. Every inventory module counts, and so does
    every module defining an inventory function or class.
    """

    names = {(module, name) for module, entries in REFERENCE_INVENTORY.items() for name in entries}
    modules = set(REFERENCE_INVENTORY)
    for module_name, entries in REFERENCE_INVENTORY.items():
        module = sys.modules.get(module_name)
        if module is None:
            raise DriftRefused(ENTRY_POINT_UNRESOLVED, f"{module_name} is not loaded")
        for entry in entries:
            value = getattr(module, entry, None)
            if isinstance(value, type) or inspect.isfunction(value):
                names.add((value.__module__, value.__qualname__))
                modules.add(value.__module__)
    return frozenset(names), frozenset(modules)


def check_trace(calls: Sequence[tuple[str, str, bool]] | Sequence[tuple[str, str]]) -> None:
    names, modules = resolved_inventory()
    outside = []
    for call in calls:
        module, qualname = call[0], call[1]
        if module not in modules:
            outside.append(f"{module}.{qualname}")
            continue
        head, _, rest = qualname.partition(".")
        if (module, head) in names:
            continue  # an inventory function by name, or a method of an inventory class
        last = qualname.rsplit(".", 1)[-1]
        if head == "__create_fn__" and last.startswith("__") and last.endswith("__"):
            continue  # a dataclass-generated method, run in its class's module
        owner = getattr(sys.modules.get(module), head, None)
        if rest and isinstance(owner, type) and owner.__module__ == module:
            continue  # a method of a class the module defines, on an object an owner returned
        outside.append(f"{module}.{qualname}")
    if outside:
        raise DriftRefused(TRACE_OUTSIDE_INVENTORY, f"calls outside the inventory: {sorted(set(outside))}")


# ---------------------------------------------------------------------------
# Decimal (DR8, RR9)
# ---------------------------------------------------------------------------

_SIGNALS = (
    decimal.Clamped,
    decimal.DivisionByZero,
    decimal.FloatOperation,
    decimal.Inexact,
    decimal.InvalidOperation,
    decimal.Overflow,
    decimal.Rounded,
    decimal.Subnormal,
    decimal.Underflow,
)
FROZEN_DECIMAL_CONTEXT: dict[str, Any] = {
    "Emax": 999999,
    "Emin": -999999,
    "capitals": 1,
    "clamp": 0,
    "flags": (),
    "prec": 28,
    "rounding": "ROUND_HALF_EVEN",
    "traps": ("DivisionByZero", "InvalidOperation", "Overflow"),
}
# the owner-local contexts built at import, each a Context(prec=60) over the frozen default
OWNER_DECIMAL_CONTEXTS: dict[tuple[str, str], dict[str, Any]] = {
    ("btc_predictor.research.prospective_integration_corpus", "_CONTEXT"): {**FROZEN_DECIMAL_CONTEXT, "prec": 60},
    ("btc_predictor.research.prospective_source_integrity", "DECIMAL_CONTEXT"): {**FROZEN_DECIMAL_CONTEXT, "prec": 60},
}


def context_parameters(context: decimal.Context) -> dict[str, Any]:
    """A context's full parameters: precision, rounding, exponent limits, clamping, capitals, traps and flags."""

    return {
        "Emax": context.Emax,
        "Emin": context.Emin,
        "capitals": context.capitals,
        "clamp": context.clamp,
        "flags": tuple(sorted(signal.__name__ for signal in _SIGNALS if context.flags[signal])),
        "prec": context.prec,
        "rounding": context.rounding,
        "traps": tuple(sorted(signal.__name__ for signal in _SIGNALS if context.traps[signal])),
    }


def _settings(context: decimal.Context) -> dict[str, Any]:
    """A context's parameters but its flags, which arithmetic inside the context sets."""

    return {key: value for key, value in context_parameters(context).items() if key != "flags"}


_FROZEN_SETTINGS = {key: value for key, value in FROZEN_DECIMAL_CONTEXT.items() if key != "flags"}


def frozen_context() -> decimal.Context:
    """A fresh context holding the frozen parameters, none of them inherited from the default."""

    frozen = FROZEN_DECIMAL_CONTEXT
    return decimal.Context(
        prec=frozen["prec"],
        rounding=frozen["rounding"],
        Emin=frozen["Emin"],
        Emax=frozen["Emax"],
        capitals=frozen["capitals"],
        clamp=frozen["clamp"],
        flags=[],
        traps=[getattr(decimal, name) for name in frozen["traps"]],
    )


def check_decimal() -> None:
    """The default and every owner-local context hold their frozen parameters."""

    default = context_parameters(decimal.DefaultContext)
    if default != FROZEN_DECIMAL_CONTEXT:
        raise DriftRefused(DECIMAL_DEFAULT_CHANGED, f"decimal.DefaultContext is {default}")
    for (module_name, attribute), expected in OWNER_DECIMAL_CONTEXTS.items():
        module = sys.modules.get(module_name)
        if module is None:
            continue  # not imported: built later, under the default just checked
        context = getattr(module, attribute, None)
        if type(context) is not decimal.Context or context_parameters(context) != expected:
            raise DriftRefused(DECIMAL_OWNER_CONTEXT_CHANGED, f"{module_name}.{attribute} is not its frozen context")


def check_module_contexts() -> None:
    """No module-level Decimal context in the loaded tree beyond the frozen owner-local ones."""

    found = set()
    for name in CLOSURE_MODULES + R1_MODULES:
        module = sys.modules.get(name)
        if module is None:
            continue
        for attribute, value in vars(module).items():
            if isinstance(value, decimal.Context):
                found.add((name, attribute))
    if found != set(OWNER_DECIMAL_CONTEXTS):
        raise DriftRefused(DECIMAL_OWNER_CONTEXT_CHANGED, f"the module-level contexts are {sorted(found)}")


# the frozen context an enclosing pinned call entered, so a nested call runs straight on it
_ACTIVE_SCOPE: contextvars.ContextVar[decimal.Context | None] = contextvars.ContextVar("r1_decimal_scope", default=None)


@contextlib.contextmanager
def decimal_scope() -> Iterator[None]:
    """Run inside the frozen context, refusing a changed default or owner-local context.

    On exit the current context must still be the very context it entered, holding the
    frozen settings, traps included: nothing inside replaced or changed the context R1 and
    its owners ran under (S4B-R1-1).
    """

    check_decimal()
    with decimal.localcontext(frozen_context()) as local:
        token = _ACTIVE_SCOPE.set(local)
        try:
            yield
        finally:
            # on every exit, an exception's included (N1): a drift refusal supersedes it
            _ACTIVE_SCOPE.reset(token)
            _check_scope_context(local)
            check_decimal()


def _check_scope_context(active: decimal.Context) -> None:
    current = decimal.getcontext()
    if current is not active:
        raise DriftRefused(DECIMAL_SCOPE_CHANGED, f"the frozen context was replaced inside its scope: {_settings(current)}")
    if _settings(active) != _FROZEN_SETTINGS:
        raise DriftRefused(DECIMAL_SCOPE_CHANGED, f"the frozen context was changed inside its scope: {_settings(active)}")


_Function = TypeVar("_Function", bound=Callable[..., Any])

PINNING_RULE = (
    "every public callable of R1 runs inside the frozen Decimal context and refuses a changed default or "
    "owner-local context (S4B-4): each module-level function whose name does not start with an underscore, "
    "and each such method of a class at module level, with __init__, __post_init__ and __call__, properties "
    "aside, in every R1 module but the verifier and the launcher, and the verifier's contract; a call nested "
    "in an enclosing pin must find that pin's own context current, with every frozen setting and trap, and "
    "the default and owner-local contexts frozen, at its entry and at every exit, and runs straight on it; a "
    "pin's context must still be current and frozen at every exit, an exception's included; no R1 module "
    "but the launcher's pin and the "
    "verifier's scope, and no closure module, writes a Decimal context; the corpus process's launcher pins "
    "the default before any first-party module is imported"
)
_PINNED_DUNDERS = frozenset({"__call__", "__init__", "__post_init__"})
_UNPINNED_DECORATORS = frozenset({"cached_property", "functools.cached_property", "property"})


def _pinnable(node: ast.FunctionDef) -> bool:
    if node.name.startswith("_") and node.name not in _PINNED_DUNDERS:
        return False
    decorators = {ast.unparse(decorator) for decorator in node.decorator_list}
    return not decorators & _UNPINNED_DECORATORS and not any(decorator.endswith(".setter") for decorator in decorators)


def pinned_entry_points(root: Path | None = None) -> tuple[str, ...]:
    """Every R1 callable the pinning rule names, by qualified name, from the modules' own source."""

    root = root or package_root()
    names = [f"{VERIFIER_MODULE}.drift_contract"]  # the verifier's one owner invocation (N3, NR1-4)
    for module in R1_MODULES:
        if module in (VERIFIER_MODULE, LAUNCHER_MODULE):
            continue
        tree = _parse(root, module)[1]
        for node in tree.body:
            if isinstance(node, ast.AsyncFunctionDef):
                raise DriftRefused(DECIMAL_UNPINNED, f"{module}.{node.name} is a coroutine, which no scope can pin")
            if isinstance(node, ast.FunctionDef) and _pinnable(node):
                names.append(f"{module}.{node.name}")
            elif isinstance(node, ast.ClassDef):
                for member in node.body:
                    if isinstance(member, ast.AsyncFunctionDef):
                        raise DriftRefused(DECIMAL_UNPINNED, f"{module}.{node.name}.{member.name} is a coroutine, which no scope can pin")
                    if isinstance(member, ast.FunctionDef) and _pinnable(member):
                        names.append(f"{module}.{node.name}.{member.name}")
    return tuple(sorted(names))


def check_pins(root: Path | None = None) -> None:
    """Every callable the pinning rule names is pinned, as loaded."""

    for qualified in pinned_entry_points(root):
        module_name = next(module for module in R1_MODULES if qualified.startswith(module + "."))
        target: Any = sys.modules.get(module_name)
        for part in qualified.removeprefix(module_name + ".").split("."):
            target = vars(target).get(part) if isinstance(target, type) else getattr(target, part, None)
        if getattr(target, "__r1_decimal_pinned__", False) is not True:
            raise DriftRefused(DECIMAL_UNPINNED, f"{qualified} does not run inside the frozen Decimal context")


def pinned(fn: _Function) -> _Function:
    """An R1 callable run inside :func:`decimal_scope`; a nested call runs on its enclosing scope."""

    if inspect.isgeneratorfunction(fn) or inspect.iscoroutinefunction(fn) or inspect.isasyncgenfunction(fn):
        raise TypeError(f"{fn.__qualname__}: a generator or coroutine would leave its scope before it runs")

    @functools.wraps(fn)
    def wrapper(*args: Any, **kwargs: Any) -> Any:
        active = _ACTIVE_SCOPE.get()
        if active is not None:
            # nested (N1): at entry and at every exit, the enclosing pin's own context, frozen,
            # traps included, and the default and owner-local contexts
            _check_scope_context(active)
            check_decimal()
            try:
                return fn(*args, **kwargs)
            finally:
                _check_scope_context(active)
                check_decimal()
        with decimal_scope():
            return fn(*args, **kwargs)

    wrapper.__r1_decimal_pinned__ = True  # type: ignore[attr-defined]
    return wrapper  # type: ignore[return-value]


# ---------------------------------------------------------------------------
# The runtime (R3-7)
# ---------------------------------------------------------------------------


def _record_hash(data: bytes) -> str:
    return base64.urlsafe_b64encode(hashlib.sha256(data).digest()).rstrip(b"=").decode()


def _top_level_modules(paths: Sequence[str]) -> set[str]:
    """The importable top-level names a distribution's RECORD installs inside site-packages."""

    names = set()
    for path in paths:
        parts = Path(path).parts
        if not parts or parts[0] == ".." or parts[0].endswith((".dist-info", ".data", ".libs", ".pth")):
            continue
        head = parts[0]
        if len(parts) == 1:
            if head.endswith(".py"):
                head = head.removesuffix(".py")
            elif head.endswith((".so", ".pyd")):
                head = head.split(".", 1)[0]  # an extension module, name.cpython-312-...so
            else:
                continue
        if head.isidentifier():
            names.add(head)
    return names


def _distribution_record(name: str) -> tuple[dict[str, Any], frozenset[Path]]:
    """A distribution's version, its RECORD file's byte digest, and the files RECORD verifies.

    Every file RECORD lists with a hash is verified against it, and every loaded module
    under the distribution's top-level names, submodules included, must be one of those
    verified files.
    """

    try:
        distribution = importlib.metadata.distribution(name)
    except importlib.metadata.PackageNotFoundError:
        raise DriftRefused(RUNTIME_MISMATCH, f"the distribution {name} is not installed") from None
    record_files = [
        Path(str(listed.locate())).resolve()
        for listed in distribution.files or ()
        if listed.name == "RECORD" and listed.parent.name.endswith(".dist-info")
    ]
    if len(record_files) != 1 or not record_files[0].is_file():
        raise DriftRefused(RUNTIME_MISMATCH, f"{name} has no single RECORD file")
    record_bytes = record_files[0].read_bytes()  # the file's own bytes, never normalised text (S4B-5)
    base = Path(str(distribution.locate_file(""))).resolve()
    verified: set[Path] = set()
    rows = [row for row in csv.reader(io.StringIO(record_bytes.decode("utf-8"), newline="")) if row]
    for row in rows:
        path, hash_text = row[0], row[1] if len(row) > 1 else ""
        target = (base / path).resolve()
        if not hash_text:
            continue
        algorithm, _, expected = hash_text.partition("=")
        if algorithm != "sha256":
            raise DriftRefused(RUNTIME_RECORD_MISMATCH, f"{name}: {path} is listed under {algorithm}")
        if not target.is_file():
            raise DriftRefused(RUNTIME_RECORD_MISMATCH, f"{name}: {path} is missing")
        if _record_hash(target.read_bytes()) != expected:
            raise DriftRefused(RUNTIME_RECORD_MISMATCH, f"{name}: {path} differs from its RECORD hash")
        verified.add(target)
    top_level = _top_level_modules([row[0] for row in rows])
    for module_name, module in sorted(list(sys.modules.items()), key=lambda item: item[0]):
        if module_name.split(".", 1)[0] not in top_level:
            continue
        origin = getattr(module, "__file__", None)
        if origin is None:
            continue  # a namespace package: its submodules carry the files
        if Path(origin).resolve() not in verified:
            raise DriftRefused(RUNTIME_MISMATCH, f"the loaded {module_name} is not one of {name}'s verified files")
    manifest = {"record_sha256": _sha256(record_bytes), "verified_files": len(verified), "version": distribution.version}
    return manifest, frozenset(verified)


def _distribution_manifest(name: str) -> dict[str, Any]:
    return _distribution_record(name)[0]


def _tree_sha256(directory: Path, excluded: frozenset[str]) -> str:
    entries = []
    for current, dirs, files in os.walk(directory):
        dirs[:] = sorted(entry for entry in dirs if entry not in excluded)
        for file_name in sorted(files):
            full = Path(current) / file_name
            if full.is_symlink():
                entries.append([str(full.relative_to(directory)), "symlink", os.readlink(full)])
            else:
                entries.append([str(full.relative_to(directory)), "file", _sha256(full.read_bytes())])
    return _sha256(_canonical(sorted(entries)))


def _pth_imports(path: Path) -> list[str]:
    """The top-level modules a startup ``.pth`` file's import lines load, as the site module runs them."""

    names = []
    for line in path.read_text(encoding="utf-8", errors="replace").splitlines():
        if not line.startswith(("import ", "import\t")):
            continue
        try:
            tree = ast.parse(line)
        except SyntaxError:
            names.append(line)  # bound by the .pth file's own digest; never resolves to a file
            continue
        for node in tree.body:
            if isinstance(node, ast.Import):
                names.extend(alias.name.split(".")[0] for alias in node.names)
    return names


def _decimal_implementation() -> str:
    """``C`` when ``decimal`` is the C implementation and each of its names is that implementation's own."""

    c_module = sys.modules.get("_decimal")
    if c_module is None or decimal.Decimal is not c_module.Decimal:
        return "PYTHON"
    for attribute, value in vars(decimal).items():
        if not attribute.startswith("__") and getattr(c_module, attribute, None) is not value:
            return f"ALTERED:{attribute}"
    return "C"


def _site_directories() -> list[Path]:
    """The venv's site-packages, derived from the interpreter's own path, with or without the site module."""

    venv = Path(sys.executable).parent.parent
    if not (venv / "pyvenv.cfg").is_file():
        raise DriftRefused(RUNTIME_MISMATCH, "the interpreter is not a venv's")
    return [(venv / "lib" / f"python{sys.implementation.cache_tag.removeprefix('cpython-')[0]}.{sys.implementation.cache_tag.removeprefix('cpython-')[1:]}" / "site-packages").resolve()]


def _stdlib_directory() -> Path:
    return Path(sysconfig.get_paths()["stdlib"]).resolve()


def _runtime_state() -> tuple[dict[str, Any], frozenset[Path]]:
    import sqlite3  # standard library; bound with the interpreter

    interpreter = Path(os.path.realpath(sys.executable))
    hooks = {}
    for directory in _site_directories():
        for entry in sorted(directory.glob("*.pth")):
            hooks[entry.name] = _sha256(entry.read_bytes())
            for module_name in _pth_imports(entry):
                for candidate in (directory / f"{module_name}.py", directory / module_name / "__init__.py"):
                    if candidate.is_file():
                        hooks[str(candidate.relative_to(directory))] = _sha256(candidate.read_bytes())
    customizers = sorted(name for name in ("sitecustomize", "usercustomize") if name in sys.modules)
    customizer_files = sorted(
        str(candidate)
        for directory in [*_site_directories(), _stdlib_directory()]
        for candidate in (directory / f"{stem}{suffix}" for stem in ("sitecustomize", "usercustomize") for suffix in (".py", ".pyc", "/__init__.py"))
        if candidate.exists()
    )
    distributions = {}
    verified: set[Path] = set()
    for name in RUNTIME_DISTRIBUTIONS:
        distributions[name], files = _distribution_record(name)
        verified |= files
    manifest = {
        "decimal": {
            "implementation": _decimal_implementation(),
            "libmpdec_version": getattr(decimal, "__libmpdec_version__", None),
            "module_version": decimal.__version__,
        },
        "distributions": distributions,
        "implementation": sys.implementation.cache_tag,
        "interpreter_flags": {"int_max_str_digits": sys.flags.int_max_str_digits, "optimize": sys.flags.optimize},
        "interpreter_path": str(interpreter),
        "interpreter_sha256": _sha256(interpreter.read_bytes()),
        "python_version": sys.version,
        "site_customizer_files": customizer_files,
        "site_customizers": customizers,
        "sqlite_version": sqlite3.sqlite_version,
        "startup_hooks": hooks,
        "stdlib_sha256": _tree_sha256(_stdlib_directory(), frozenset({"__pycache__", "site-packages"})),
    }
    return manifest, frozenset(verified)


def runtime_manifest() -> dict[str, Any]:
    """The running interpreter, its numerical build and its libraries, as found now."""

    return _runtime_state()[0]


def _check_runtime(manifest: Mapping[str, Any]) -> None:
    for field, expected in FROZEN_RUNTIME.items():
        if manifest[field] != expected:
            raise DriftRefused(RUNTIME_MISMATCH, f"the runtime's {field} is {manifest[field]!r}, not {expected!r}")


def verify_runtime() -> dict[str, Any]:
    """The runtime manifest, refusing any field that differs from the frozen runtime."""

    manifest = runtime_manifest()
    _check_runtime(manifest)
    return manifest


# ---------------------------------------------------------------------------
# The process (S4B-1, S4B-6)
# ---------------------------------------------------------------------------

# the file-less, spec-less modules the bound SciPy build's Cython extensions create for their
# own runtime, by exact name (S4B-R1-2)
CYTHON_RUNTIME_MODULES: tuple[str, ...] = ("_cython_3_2_9", "cython_runtime")
# the launch is exactly ``python -I -S [-B] <launcher> <command>`` (S4B-R2-1, N2): isolated mode
# ignores every PYTHON* variable and the script's own directory; -S runs no site module, so no
# startup hook, .pth file or customizer runs at all; no option may import a module first, as -W
# and -X can; the launcher puts the venv's site-packages on the path itself, after its pin
BOOTSTRAP_RULE = (
    "the trusted bootstrap (Q55) is what must run before the verifier can check it: the interpreter and the "
    "standard-library modules it loads at startup; the standard-library modules the launcher and the verifier "
    "import before the runtime comparison; the launcher; and the verifier. The interpreter and its standard "
    "library are bound by the runtime manifest, the launcher and the verifier by R1's hash at the freeze; "
    "each is checked after it runs and before any evidence exists, and a mismatch refuses the run. The "
    "launcher turns off bytecode caches as its first statement, so only the interpreter's own startup can "
    "read one. Everything after the bootstrap is admitted by the guard and verified before it runs"
)
_LAUNCH_LETTERS = frozenset("BIS")
# the launcher points the bytecode cache at a directory that cannot exist, so every module it
# imports compiles from its bound source, never from a stale or substituted cache
NO_BYTECODE = "/dev/null/prospective-r1-no-bytecode"
_REQUIRED_LAUNCH_LETTERS = frozenset("IS")
# stage 5b: each launch command and the number of arguments it takes; the launcher restates it
LAUNCH_COMMANDS: dict[str, int] = {"build": 0, "freeze": 1, "restore": 1, "verify": 0}
# the environment the bound startup hooks read; under -S no hook runs, and a set one still refuses
STARTUP_HOOK_ENVIRONMENT: tuple[str, ...] = ("COVERAGE_PROCESS_CONFIG", "COVERAGE_PROCESS_START")


def _launched_directly(argv: Sequence[str], launcher: Path) -> bool:
    """The command line runs the launcher file itself, isolated and without site, importing nothing first."""

    arguments = list(argv)[1:]
    # the interpreter's options, then the launcher, then one command and exactly its arguments
    position = next((index for index, argument in enumerate(arguments) if not argument.startswith("-")), None)
    if position is None or position + 1 >= len(arguments):
        return False
    command, rest = arguments[position + 1], arguments[position + 2:]
    if Path(arguments[position]).resolve() != launcher or command not in LAUNCH_COMMANDS or len(rest) != LAUNCH_COMMANDS[command]:
        return False
    letters: set[str] = set()
    for option in arguments[:position]:
        if not option.startswith("-") or option.startswith("--") or len(option) < 2 or not set(option[1:]) <= _LAUNCH_LETTERS:
            return False
        letters.update(option[1:])
    return _REQUIRED_LAUNCH_LETTERS <= letters


def check_launch(root: Path | None = None) -> None:
    """The process was started by the launcher, which pinned before any first-party import, and is guarded."""

    _check_launch_command(root)
    check_guard()


def _check_launch_command(root: Path | None = None) -> None:
    """The launch's command line, flags, environment and pin record (everything but the guard)."""

    root = root or package_root()
    main = sys.modules.get("__main__")
    expected = (root / "btc_predictor" / "research" / "prospective_r1_launch.py").resolve()
    file = getattr(main, "__file__", None)
    if not file or Path(file).resolve() != expected:
        raise DriftRefused(LAUNCH_REQUIRED, "the process was not started by the R1 launcher")
    if not _launched_directly(sys.orig_argv, expected) or sys.flags.isolated != 1 or sys.flags.no_site != 1:
        # S4B-R1-2, S4B-R2-1, N2: a wrapper, an importing option, the environment or a startup
        # hook would run code before the launcher, where no later census could see it
        raise DriftRefused(LAUNCH_REQUIRED, "the launch is not the isolated launcher itself (python -I -S <launcher> <command>)")
    if LAUNCHER_MODULE in sys.modules:
        raise DriftRefused(LAUNCH_REQUIRED, "the launcher was imported a second time under its module name")
    if getattr(main, "COMMANDS", None) != LAUNCH_COMMANDS:
        raise DriftRefused(LAUNCH_REQUIRED, "the launcher's commands are not the verifier's")
    if getattr(main, "FROZEN_DECIMAL_CONTEXT", None) != FROZEN_DECIMAL_CONTEXT:
        raise DriftRefused(LAUNCH_REQUIRED, "the launcher pins other Decimal parameters than the frozen ones")
    record = getattr(main, "PIN_RECORD", None)
    if not isinstance(record, dict) or record.get("first_party_loaded") != []:
        raise DriftRefused(DECIMAL_PIN_TOO_LATE, "the launcher's pin did not precede every first-party import")
    if sys.pycache_prefix != NO_BYTECODE or getattr(main, "NO_BYTECODE", None) != NO_BYTECODE:
        raise DriftRefused(LAUNCH_REQUIRED, "the launch reads bytecode caches; it must compile every module from source")
    for variable in STARTUP_HOOK_ENVIRONMENT:
        if variable in os.environ:
            raise DriftRefused(LAUNCH_REQUIRED, f"{variable} is set, which a bound startup hook reads before the launcher")


@dataclasses.dataclass(frozen=True, slots=True)
class BoundImportGuard:
    """A meta-path finder admitting an import only from a bound file, before any of its code runs.

    It stands first on ``sys.meta_path`` from just after the launcher's pin. Every import
    after that point passes through it, whether a statement, ``importlib`` or ``__import__``,
    and whether it succeeds or fails (S4B-R2-1, S4B-R2-2). It finds the module's spec with
    the finders behind it and admits the spec only when it names a bound file:
    - a closure or R1 module from its own source;
    - a standard-library name from the interpreter's own tree;
    - a bound distribution's verified file or a bound startup hook;
    - a built-in, frozen or bound namespace module.

    Anything else refuses before the module is executed. The guard is frozen and slotted, so
    nothing replaces its method or its bound set on the instance; ``check_guard`` holds its
    class, its method and its set to the ones the verifier made.
    """

    root: Path
    verified: frozenset[Path]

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
        _admit_spec(fullname, spec, root=self.root, verified=self.verified)
        return spec


_GUARD: BoundImportGuard | None = None
_FIND_SPEC = vars(BoundImportGuard)["find_spec"]


def check_guard(verified: frozenset[Path] | None = None) -> None:
    """The verifier's own guard is first on the meta path, unchanged in class, method and bound set."""

    guard = _GUARD
    if guard is None or not sys.meta_path or sys.meta_path[0] is not guard or type(guard) is not BoundImportGuard:
        raise DriftRefused(LAUNCH_REQUIRED, "the import guard is not the first finder on the meta path")
    if vars(BoundImportGuard).get("find_spec") is not _FIND_SPEC:
        raise DriftRefused(LAUNCH_REQUIRED, "the import guard's method was replaced")
    if guard.root != package_root().resolve():
        raise DriftRefused(LAUNCH_REQUIRED, "the import guard admits another tree than this one")
    if verified is not None and guard.verified != verified:
        raise DriftRefused(LAUNCH_REQUIRED, "the import guard admits another set of files than the bound one")


def install_import_guard(root: Path | None = None) -> None:
    """Put the import guard first on the meta path; the launcher calls this right after its pin."""

    global _GUARD
    if _GUARD is not None:
        raise DriftRefused(LAUNCH_REQUIRED, "the import guard is already installed")
    _check_launch_command(root)  # only the launched corpus process installs the guard
    runtime, verified = _runtime_state()
    _check_runtime(runtime)  # N2: admission rests on the frozen runtime, compared before anything is admitted
    _GUARD = BoundImportGuard(root=(root or package_root()).resolve(), verified=verified)
    sys.meta_path.insert(0, _GUARD)


def _admit_spec(fullname: str, spec: Any, *, root: Path, verified: frozenset[Path]) -> None:
    origin = getattr(spec, "origin", None)
    location = Path(origin).resolve() if getattr(spec, "has_location", False) and isinstance(origin, str) else None
    if _first_party(fullname):
        allowed = (set(CLOSURE_MODULES) | set(R1_MODULES)) - {LAUNCHER_MODULE}
        path = _resolve(root, fullname) if fullname in allowed else None
        if path is None or location != (root / path).resolve():
            raise DriftRefused(UNBOUND_MODULE, f"the import of {fullname} is refused: a first-party module outside its bound files")
        return
    stdlib = _stdlib_directory()
    if location is None:
        module = types.ModuleType(fullname)
        module.__spec__ = spec
        if not _fileless_admitted(fullname, module, stdlib, verified):
            raise DriftRefused(UNBOUND_MODULE, f"the import of {fullname} is refused: it names no bound file")
        return
    _check_location(fullname, location, stdlib, verified)


def check_process(
    modules: Mapping[str, Any] | None = None, *, verified: frozenset[Path] | None = None, root: Path | None = None
) -> None:
    """Every module the process has loaded comes from a bound file (S4B-1).

    First-party modules must be the closure or R1, each from its own source (checked by
    ``check_loaded_tree``). A module of a standard-library name must come from the
    interpreter's own tree, and any other file from that tree, a bound distribution's
    verified files, or a bound startup hook. A file-less entry must be built in, frozen,
    a namespace package, a standard-library alias that is no module (``typing.io``), or a
    bound Cython extension's own runtime module.
    """

    root = root or package_root()
    modules = dict(sys.modules) if modules is None else dict(modules)
    if verified is None:
        verified = _runtime_state()[1]
    first_party = (set(CLOSURE_MODULES) | set(R1_MODULES)) - {LAUNCHER_MODULE}
    stdlib = _stdlib_directory()
    for name, module in sorted(modules.items(), key=lambda item: item[0]):
        if name == "__main__":
            continue  # the launcher itself (check_launch)
        if _first_party(name):
            if name not in first_party:
                raise DriftRefused(UNBOUND_MODULE, f"{name} is a first-party module outside the closure and R1")
            continue
        location = _module_location(name, module)
        if location is None:
            if not _fileless_admitted(name, module, stdlib, verified):
                raise DriftRefused(UNBOUND_MODULE, f"{name} is loaded from no bound file")
            continue
        _check_location(name, location, stdlib, verified)


def _check_location(name: str, location: Path, stdlib: Path, verified: frozenset[Path]) -> None:
    hooks = {(site / hook).resolve() for site in _site_directories() for hook in FROZEN_RUNTIME["startup_hooks"]}
    in_stdlib = location.is_relative_to(stdlib) and not location.is_relative_to(stdlib / "site-packages")
    if name.split(".", 1)[0] in sys.stdlib_module_names:
        if not in_stdlib:
            raise DriftRefused(UNBOUND_MODULE, f"the standard-library module {name} is loaded from outside the interpreter's tree")
        return
    if in_stdlib or location in verified or location in hooks:
        return
    raise DriftRefused(UNBOUND_MODULE, f"{name} is loaded from {location.name}, outside every bound file")


def _module_location(name: str, module: Any) -> Path | None:
    """The file a module was loaded from, by its ``__file__`` and its spec's origin, which must agree."""

    file = getattr(module, "__file__", None)
    spec = getattr(module, "__spec__", None)
    origin = getattr(spec, "origin", None) if getattr(spec, "has_location", False) else None
    paths = {Path(value).resolve() for value in (file, origin) if isinstance(value, str)}
    if len(paths) > 1:
        raise DriftRefused(UNBOUND_MODULE, f"{name}'s file and its spec's origin disagree")
    if (file is not None and not isinstance(file, str)) or (origin is not None and not isinstance(origin, str)):
        raise DriftRefused(UNBOUND_MODULE, f"{name} names its file by no path")
    return next(iter(paths), None)


def _fileless_admitted(name: str, module: Any, stdlib: Path, verified: frozenset[Path]) -> bool:
    """A file-less entry the interpreter or a bound extension made itself (S4B-R1-2)."""

    spec = getattr(module, "__spec__", None)
    loader = getattr(spec, "loader", None)
    origin = getattr(spec, "origin", None)
    if spec is not None and origin == "built-in":
        return name in sys.builtin_module_names and loader is importlib.machinery.BuiltinImporter
    if spec is not None and origin == "frozen":
        return loader is importlib.machinery.FrozenImporter
    if spec is not None and origin is None and spec.submodule_search_locations is not None and (
        loader is None or type(loader).__name__ == "NamespaceLoader"  # None at discovery, set on import (N6)
    ):
        locations = [Path(entry).resolve() for entry in (spec.submodule_search_locations or ())]
        return bool(locations) and all(
            location.is_relative_to(stdlib) or any(path.is_relative_to(location) for path in verified) for location in locations
        )
    if not isinstance(module, types.ModuleType):
        return name.split(".", 1)[0] in sys.stdlib_module_names  # a standard-library alias (typing.io)
    return (
        name in CYTHON_RUNTIME_MODULES
        and spec is None
        and getattr(module, "__loader__", None) is None
        and "__file__" not in vars(module)
    )


# ---------------------------------------------------------------------------
# The whole binding, at construction and at replay
# ---------------------------------------------------------------------------


def _canonical(value: Any) -> bytes:
    return json.dumps(value, sort_keys=True, separators=(",", ":"), ensure_ascii=False).encode()


def verify_environment() -> dict[str, Any]:
    """In the launched corpus process, verify everything and return the manifest.

    In order: the launch, its pin and its guard; the inventory, the closure and every bound
    file's digest, before any of it runs; the closure imported and its values; R1 imported;
    the Decimal default, the owner-local contexts and every pin; the runtime; the loaded tree;
    every loaded module's file; and the guard again.
    """

    root = package_root()
    check_launch(root)
    drift = drift_manifest(root)  # every bound file by its digest, before any of it is executed
    for name in CLOSURE_MODULES:
        importlib.import_module(name)  # the owners alone, each through the guard
    values = check_values(root)  # Q54, NR1-3: before any R1 module is imported or invokes an owner
    for name in R1_MODULES:
        if name != LAUNCHER_MODULE:
            importlib.import_module(name)
    check_decimal()
    check_module_contexts()
    check_pins(root)
    runtime, verified = _runtime_state()
    _check_runtime(runtime)
    check_loaded_tree(root)
    check_process(verified=verified, root=root)
    check_guard(verified)
    manifest = {"drift": drift, "runtime": runtime, "schema_version": MANIFEST_VERSION, "values": values}
    global _VERIFIED_VALUES
    _VERIFIED_VALUES = tuple(sorted(values.items()))  # S5B-4: only once every check above has passed
    return {**manifest, "manifest_sha256": _sha256(_canonical(manifest))}


_VERIFIED_VALUES: tuple[tuple[str, str], ...] | None = None  # set by verify_environment alone


def verified_values() -> dict[str, str]:
    """Stage 5b (S5B-4): the closure's values digests as this process's ``verify_environment``
    verified them, before any owner ran (Q54, Q56). Refuses outside the launched corpus process
    and before its verification passed, so no other route can state them as verified."""

    check_launch()
    check_guard()
    if _VERIFIED_VALUES is None:
        raise DriftRefused(LAUNCH_REQUIRED, "the environment was not verified in this process; the values are verified at launch")
    values = dict(_VERIFIED_VALUES)
    if values != VALUES_SHA256:
        raise DriftRefused(VALUES_CHANGED, "the values this process verified are not the frozen digests")
    return values


def recheck_environment() -> None:
    """Stage 5b: in the launched corpus process, after construction and after replay, the census again:
    the launch and its guard, every bound file's digest, the Decimal default, the owner-local contexts
    and every pin, the runtime, the loaded tree and every loaded module's file.

    The closure's values are verified at launch, before any owner runs (Q54, Q56), and not again:
    running the owners lets SQLAlchemy memoize its own private state on the bound tables (each
    ``Table``'s compiled-column caches, such as ``_cloned_set``), which changes their values form
    within a launch, identically in every launch."""

    root = package_root()
    check_launch(root)  # the launch and its guard, as verify_environment checked them
    drift_manifest(root)
    check_decimal()
    check_module_contexts()
    check_pins(root)
    runtime, verified = _runtime_state()
    _check_runtime(runtime)
    check_loaded_tree(root)
    check_process(verified=verified, root=root)
    check_guard(verified)


@pinned
def drift_contract() -> dict[str, Any]:
    from btc_predictor.research import prospective_r1_capture as C  # by the time a contract is sealed R1 is loaded

    return C._sealed(
        {
            "baseline_commit": BASELINE_COMMIT,
            "bootstrap_rule": BOOTSTRAP_RULE,
            "baseline_sha256": dict(sorted(BASELINE_SHA256.items())),
            "bound_files": list(BOUND_FILES),
            "closure_modules": list(CLOSURE_MODULES),
            "drift_table": {path: dict(sorted(entry.items())) for path, entry in sorted(DRIFT_TABLE.items())},
            "cython_runtime_modules": list(CYTHON_RUNTIME_MODULES),
            "dynamic_sites": [[module, function, list(expressions)] for (module, function), expressions in sorted(DYNAMIC_SITES.items())],
            "frozen_decimal_context": {key: list(value) if isinstance(value, tuple) else value for key, value in FROZEN_DECIMAL_CONTEXT.items()},
            "frozen_runtime": FROZEN_RUNTIME,
            "mixed_module_rule": MIXED_MODULE_RULE,
            "pinned_entry_points": list(pinned_entry_points()),
            "pinning_rule": PINNING_RULE,
            "owner_decimal_contexts": [
                [module, attribute, {key: list(value) if isinstance(value, tuple) else value for key, value in expected.items()}]
                for (module, attribute), expected in sorted(OWNER_DECIMAL_CONTEXTS.items())
            ],
            "r1_imports": {module: list(entries) for module, entries in sorted(R1_IMPORTS.items())},
            "r1_modules": list(R1_MODULES),
            "reference_inventory": {module: list(names) for module, names in REFERENCE_INVENTORY.items()},
            "refusal_reasons": list(REFUSAL_REASONS),
            "runtime_distributions": list(RUNTIME_DISTRIBUTIONS),
            "schema_version": DRIFT_CONTRACT_VERSION,
            "startup_hook_environment": list(STARTUP_HOOK_ENVIRONMENT),
            "values_rule": VALUES_RULE,
            "values_sha256": dict(sorted(VALUES_SHA256.items())),
            "trace_rule": TRACE_RULE,
        }
    )


# ---------------------------------------------------------------------------
# The frozen tables
# ---------------------------------------------------------------------------

# the configuration and data files the closure reads: the strategy configuration the
# owners consume, and T2's frozen tables, which its loader also binds by their own hashes
BOUND_FILES: tuple[str, ...] = (
    "btc_predictor/config/strategy/default.toml",
    "prospective_evidence/us_equity_market_closure_table_v2/closure_table.json",
    "prospective_evidence/us_equity_market_closure_table_v2/source_index.json",
    "prospective_evidence/us_equity_market_closure_table_v2/us_equity_market_closure_table_v2_definition.json",
)

REFERENCE_INVENTORY: dict[str, tuple[str, ...]] = {
    'btc_predictor.backtest.engine': (
        'ADD_ACTION', 'APPLIED', 'ARM_ENTRY_ACTION', 'BacktestContext', 'BacktestIntent', 'EXECUTED',
        'EXIT_ACTION', 'EXPIRED', 'MISSED', 'QUEUED', 'REFUSED', 'RESTING', 'STALE', 'TRAIL_ACTION',
        'TRIM_ACTION', 'UNEXECUTED', 'run_backtest',
    ),
    'btc_predictor.config': (
        'load_strategy_config',
    ),
    'btc_predictor.config.strategy': (
        'STRUCTURE_SCORE_CONTRACT_VERSION', 'StrategyConfig',
    ),
    'btc_predictor.data': (
        'EtfFlow', 'FundingRate', 'FuturesBasis', 'OhlcvBar', 'OpenInterest', 'PerpVolume',
    ),
    'btc_predictor.data.derivatives': (
        'FundingRate', 'FuturesBasis', 'OpenInterest', 'PerpVolume', 'latest_derivatives_available_at',
    ),
    'btc_predictor.data.generic_series': (
        'GenericSeriesObservation', 'latest_generic_series_available_at',
    ),
    'btc_predictor.data.ohlcv': (
        'CANONICAL_BTC_MARKET_BAR_SESSION', 'CANONICAL_MARKET_BAR_TIMEFRAMES', 'OhlcvBar', '_bucket_start',
        '_source_bar_is_point_in_time_available', '_validate_single_source_series',
        '_validate_unique_source_hours', 'build_canonical_market_bars', 'next_bar_timestamp',
    ),
    'btc_predictor.data.quality': (
        'validate_derivatives_quality', 'validate_ohlcv_quality',
    ),
    'btc_predictor.db.raw': (
        'ETF_FLOWS_PRIMARY_KEY', 'FUNDING_RATES_PRIMARY_KEY', 'FUTURES_BASIS_PRIMARY_KEY',
        'GENERIC_SERIES_PRIMARY_KEY', 'OPEN_INTEREST_PRIMARY_KEY', 'PERP_VOLUME_PRIMARY_KEY', 'RAW_SCHEMA',
        'etf_flows', 'funding_rates', 'futures_basis', 'generic_series', 'open_interest', 'perp_volume',
    ),
    'btc_predictor.features.add': (
        'AddScoreInput', 'calculate_add_score', 'risk_improvement_component_score',
    ),
    'btc_predictor.features.entry': (
        'EntryConvictionInput', 'calculate_entry_conviction', 'classify_entry_action',
    ),
    'btc_predictor.features.flow': (
        'CvdObservation', 'EtfFlowFeatureResult', 'FIVE_DAY_ETF_FLOW_FEATURE_ID',
        'FIVE_DAY_ETF_FLOW_WINDOW_DAYS', 'FIVE_DAY_ETF_NORM_FEATURE_ID', 'FlowScoreInput',
        'TWENTY_DAY_ETF_FLOW_FEATURE_ID', 'TWENTY_DAY_ETF_FLOW_WINDOW_DAYS', 'TWENTY_DAY_ETF_NORM_FEATURE_ID',
        '_flow_revision_sort_key', '_latest_aum_by_fund', '_latest_available_flows_by_fund_date',
        '_trailing_publication_dates', 'calculate_flow_score', 'etf_flow_acceleration', 'five_day_etf_flow',
        'spot_perp_cvd_spread', 'spot_perp_participation_from_rows', 'twenty_day_etf_flow',
    ),
    'btc_predictor.features.hold': (
        'HoldScoreInput', 'calculate_hold_score',
    ),
    'btc_predictor.features.momentum': (
        'four_week_momentum_from_daily_bars', 'price_momentum_from_daily_bars',
        'twelve_week_momentum_from_daily_bars',
    ),
    'btc_predictor.features.positioning': (
        'CrowdingFlagInput', 'MarketCapObservation', 'PositioningScoreInput',
        '_aggregate_open_interest_by_time', '_funding_average_history', '_funding_averages_by_time',
        '_futures_basis_averages_by_time', '_futures_basis_history', '_oi_growth_history',
        '_open_interest_growth_by_time', 'calculate_crowding_flag', 'calculate_positioning_score',
        'funding_health', 'futures_basis_health', 'open_interest_growth_health', 'open_interest_intensity',
    ),
    'btc_predictor.features.regime': (
        'RegimeScoreInput', 'RegimeSmoothingInput', 'calculate_regime_classification',
        'calculate_regime_score', 'calculate_regime_smoothing',
    ),
    'btc_predictor.features.rolling': (
        'rolling_percentile', 'rolling_zscore', 'true_ranges',
    ),
    'btc_predictor.features.setup': (
        'BEARISH_DISTRIBUTION_SETUP', 'BULLISH_RESET_SETUP', 'BULL_TREND_CONTINUATION_SETUP',
        'BearishDistributionInput', 'BullTrendContinuationInput', 'BullishResetInput',
        'CAPITULATION_REVERSAL_SETUP', 'CapitulationReversalInput', 'detect_bearish_distribution',
        'detect_bull_trend_continuation', 'detect_bullish_reset', 'detect_capitulation_reversal',
    ),
    'btc_predictor.features.structure': (
        'calculate_structure_score_from_clusters',
    ),
    'btc_predictor.features.trend': (
        'TrendScoreInput', 'calculate_trend_score', 'classify_weekly_structure_from_weekly_bars',
        'fifty_two_week_high_distance_from_weekly_bars', 'twenty_week_ma_distance_from_weekly_bars',
    ),
    'btc_predictor.features.volatility': (
        'CapitulationFlagInput', 'DEFAULT_VOLATILITY_PERCENTILE_WINDOW_DAYS', 'EuphoriaFlagInput',
        'OrderlinessScoreInput', 'StressFlagInput', 'VolatilityScoreInput', '_percentile_rank',
        'calculate_capitulation_flag', 'calculate_euphoria_flag', 'calculate_orderliness_score',
        'calculate_stress_flag', 'calculate_volatility_score', 'realized_volatility_from_daily_bars',
        'volatility_compression_ratio_from_results', 'volatility_percentile',
    ),
    'btc_predictor.levels.breakout': (
        'RECLAIM_LEVEL_TYPE', 'detect_breakout_reclaim_levels',
    ),
    'btc_predictor.levels.clustering': (
        'cluster_price_levels',
    ),
    'btc_predictor.levels.strength': (
        'calculate_level_strength_from_cluster',
    ),
    'btc_predictor.levels.swing': (
        'MONTHLY_SWING_HIGH', 'MONTHLY_SWING_LEVEL_FEATURE_ID', 'WEEKLY_SWING_HIGH',
        'WEEKLY_SWING_LEVEL_FEATURE_ID', 'WEEKLY_SWING_LOW', 'detect_monthly_swing_levels',
        'detect_weekly_swing_levels',
    ),
    'btc_predictor.portfolio.state_machine': (
        'ADD', 'ENTER', 'EXIT', 'POSITION_STATES', 'PRE_POSITION_STATES', 'PositionLifecycle', 'STOP_MOVE',
        'TERMINAL_POSITION_STATES', 'TRIM', 'WATCH', 'restore_position_lifecycle', 'start_position_lifecycle',
    ),
    'btc_predictor.quant.comparisons': (
        'decision_greater_equal',
    ),
    'btc_predictor.quant.portfolio': (
        'unrealized_pnl',
    ),
    'btc_predictor.quant.transforms': (
        'normal_cdf_score',
    ),
    'btc_predictor.research.feature_matrix': (
        'INITIAL_FEATURE_NAMES',
    ),
    'btc_predictor.research.prospective_integration_corpus': (
        'BTC019_TERMINAL_CLASSIFICATION', 'CANDIDATE_REFERENCE_ROLE', 'CANDIDATE_TRACK',
        'CONTROL_REFERENCE_ROLE', 'CONTROL_TRACK', 'CROSS_MARKET_METRIC', 'CURRENT_LIFECYCLE_STATE',
        'CVD_INSTRUMENT_BY_MARKET_TYPE', 'CVD_PROVIDER_BY_MARKET_TYPE', 'CVD_REQUIRED_CONTIGUOUS_HOURS',
        'CollectionNotAuthorizedError', 'DATA_QUALITY_FAIL_REASONS', 'DECISION_DELAY', 'EVENT_CROSS_MARKET',
        'EVENT_ISOLATED_VENUE', 'EVENT_NOT_CLASSIFIABLE', 'EXOGENOUS_DIVERGENCE_REASON', 'GAP_THROUGH_EVENT',
        'GAP_THROUGH_METRIC', 'GAP_THROUGH_NOT_EVALUABLE', 'INITIAL_PORTFOLIO_STATE', 'ISOLATED_VENUE_METRIC',
        'LIFECYCLE_EVALUATED', 'LIFECYCLE_SUFFICIENT', 'LIQUIDATION_INSTRUMENT',
        'LIQUIDATION_OBSERVED_FEED_STATUSES', 'LIQUIDATION_PERCENTILE_MIN_OBSERVATIONS',
        'LIQUIDATION_PERCENTILE_WINDOW_DAYS', 'LIQUIDATION_PROVIDER_ID', 'LIQUIDATION_TIMEFRAME',
        'MARKET_CAP_POLL_ATTEMPT_OFFSETS_MINUTES', 'MARKET_CAP_POLL_HARD_CUTOFF_MINUTE',
        'MARKET_CAP_POLL_HOUR', 'MARKET_CAP_POLL_MINUTE', 'MARKET_CAP_POLL_RESPONSE_TIMEOUT_SECONDS',
        'MARKET_CAP_PROVIDER_ID', 'MARKET_CAP_SERIES_ID', 'MARKET_CAP_SERIES_TYPE', 'NON_PRICE_INPUT_SOURCES',
        'NOT_COMPARABLE_REASONS', 'NOT_EVALUABLE_REASONS', 'OBSERVATION_REASON_VOCABULARY',
        'OBSERVATION_STATES', 'OUTPUT_NAMESPACE', 'PRICE_INPUT_SOURCES', 'PRIOR_OBSERVABLE_MAXIMUM_GAP',
        'PROSPECTIVE_CVD_AGGREGATE_OBSERVATION_VERSION', 'PROSPECTIVE_MARKET_CAP_OBSERVATION_VERSION',
        'PROTOCOL_VERSION', 'PROVIDER_QUORUM', 'ProspectiveCorpusError', 'ProviderObservation',
        'REFERENCE_IDENTITY_REQUIREMENTS', 'REFERENCE_ROLES', 'REFERENCE_UNAVAILABLE_REASONS',
        'REGIME_METRIC', 'REQUIRED_PROVIDER_IDS', 'RISK_SIZE_METRIC', 'SETUP_METRIC',
        'STATE_DATA_QUALITY_FAIL', 'STATE_EVALUATED', 'STATE_NOT_COMPARABLE', 'STATE_NOT_EVALUABLE',
        'STATE_REFERENCE_UNAVAILABLE', 'STOP_EVENT_CLASSIFIER_OWNER', 'STOP_HOURLY_CADENCE',
        'STOP_RELEVANT_FIELD', 'STRATEGY_DAILY_CADENCE', 'StopEvaluationSlot', 'TARGET_METRICS',
        'TRADE_ACTION_COMPARISON_OWNER_VERSION', 'TRADE_ACTION_METRIC', 'TRADE_ACTION_VOCABULARY',
        'TRADE_ELIGIBILITY_COMPOSITE_CONTRACT', 'TRADE_ELIGIBILITY_COMPOSITE_OWNER_VERSION',
        'TRADE_ELIGIBILITY_METRIC', 'UNIVERSE_ALL_SCHEDULED', 'UNIVERSE_DATA_VALID',
        'UNIVERSE_ELIGIBILITY_EVALUABLE', 'UNIVERSE_SETUP_EVALUABLE', 'UNIVERSE_STOP_ACTIVE_SLOTS',
        'UNIVERSE_TRADE_ELIGIBLE', 'WORKSTREAM', 'WORKSTREAM_NAME', '_SETUP_DETECTORS', '_at_or_beyond_stop',
        'aggregate_stage_b_metric', 'classify_stop_event', 'decision_time_for', 'decision_universe_contract',
        'historical_gate_authority', 'metric_evidence_contracts',
        'prospective_liquidation_percentile_adapter_contract', 'protocol_definition',
        'replay_prospective_cvd_aggregate_observation', 'replay_prospective_market_cap_observation',
        'required_market_cap_observation_time', 'risk_size_p95', 'scheduled_decision_slots',
        'select_contiguous_cvd_window', 'select_market_cap_revisions_for_decision', 'stop_event_taxonomy',
    ),
    'btc_predictor.research.prospective_source_integrity': (
        'PersistedEvidenceResolver', 'ProspectiveSourceIntegrityError', 'VERIFIED_LIQUIDATION_HOUR_VERSION',
        'aggregate_liquidation_utc_day', 'canonical_json', 'classify_liquidation_interval', 'digest',
        'liquidation_utc_day_census_contract', 'replay_stream_interval_completeness',
        'replay_verified_liquidation_hour',
    ),
    'btc_predictor.research.reference_composite': (
        'REQUIRED_COMPOSITE_PROVIDER_IDS',
    ),
    'btc_predictor.research.us_equity_market_closures_v2': (
        'AGREEMENTS', 'ALL_VENUES_CLOSED', 'DEFINITION_SHA256', 'PREDECESSOR_DEFINITION_SHA256',
        'TABLE_VERSION', 'VENUE_DISAGREEMENT', '_verified_table', 'load_closures',
    ),
    'btc_predictor.risk.budget': (
        'calculate_risk_budget',
    ),
    'btc_predictor.risk.buffer': (
        'atr_from_daily_bars', 'volatility_buffer_for_invalidation',
    ),
    'btc_predictor.risk.exposure': (
        'calculate_risk_at_stop',
    ),
    'btc_predictor.risk.invalidation': (
        'INVALIDATION_DIRECTIONS', 'select_structural_invalidation',
    ),
    'btc_predictor.risk.reward': (
        'MAJOR_REWARD_TIMEFRAMES', 'reward_risk_for_stop',
    ),
    'btc_predictor.risk.sizing': (
        'initial_position_size_for_trade',
    ),
    'btc_predictor.risk.stop': (
        'initial_stop_for_setup',
    ),
    'btc_predictor.risk.trailing': (
        'ConfirmedTrailingStructure', 'HIGHER_LOW', 'TRAILING_STOP_FEATURE_ID', 'trail_stop_for_position',
    ),
    'btc_predictor.risk.tranches': (
        'calculate_tranche_size', 'next_tranche_for_position',
    ),
    'btc_predictor.signals.add_requirements': (
        'add_requirements_from_results',
    ),
    'btc_predictor.signals.data_quality': (
        'apply_data_quality_gate', 'failures_from_quality_reports',
    ),
    'btc_predictor.signals.exit_rules': (
        'exit_rules_for_position',
    ),
    'btc_predictor.signals.hard_veto': (
        'HardVetoInput', 'evaluate_hard_veto',
    ),
    'btc_predictor.signals.higher_low': (
        'evaluate_higher_low_trigger',
    ),
    'btc_predictor.signals.no_chase': (
        'apply_no_chase_filter',
    ),
    'btc_predictor.signals.reclaim': (
        'evaluate_reclaim_trigger',
    ),
    'btc_predictor.signals.trim': (
        'trim_rules_from_results',
    ),
}

CLOSURE_MODULES: tuple[str, ...] = (
    "btc_predictor",
    "btc_predictor.backtest",
    "btc_predictor.backtest.costs",
    "btc_predictor.backtest.engine",
    "btc_predictor.backtest.parameter_surfaces",
    "btc_predictor.backtest.regime_performance",
    "btc_predictor.backtest.setup_performance",
    "btc_predictor.backtest.threshold_sweeps",
    "btc_predictor.backtest.walk_forward",
    "btc_predictor.config",
    "btc_predictor.config.application",
    "btc_predictor.config.runtime",
    "btc_predictor.config.strategy",
    "btc_predictor.data",
    "btc_predictor.data.audit",
    "btc_predictor.data.bitfinex",
    "btc_predictor.data.bitstamp",
    "btc_predictor.data.coinbase",
    "btc_predictor.data.derivatives",
    "btc_predictor.data.etf_flows",
    "btc_predictor.data.generic_series",
    "btc_predictor.data.ohlcv",
    "btc_predictor.data.quality",
    "btc_predictor.db",
    "btc_predictor.db.alembic",
    "btc_predictor.db.base",
    "btc_predictor.db.connections",
    "btc_predictor.db.derived",
    "btc_predictor.db.portfolio",
    "btc_predictor.db.raw",
    "btc_predictor.db.research",
    "btc_predictor.db.signals",
    "btc_predictor.db.system",
    "btc_predictor.features",
    "btc_predictor.features._scoring",
    "btc_predictor.features.add",
    "btc_predictor.features.entry",
    "btc_predictor.features.flow",
    "btc_predictor.features.hold",
    "btc_predictor.features.momentum",
    "btc_predictor.features.positioning",
    "btc_predictor.features.regime",
    "btc_predictor.features.rolling",
    "btc_predictor.features.scoring_contracts",
    "btc_predictor.features.setup",
    "btc_predictor.features.structure",
    "btc_predictor.features.trend",
    "btc_predictor.features.volatility",
    "btc_predictor.levels",
    "btc_predictor.levels.anchored_vwap",
    "btc_predictor.levels.breakout",
    "btc_predictor.levels.clustering",
    "btc_predictor.levels.strength",
    "btc_predictor.levels.swing",
    "btc_predictor.levels.volume_profile",
    "btc_predictor.logging",
    "btc_predictor.portfolio",
    "btc_predictor.portfolio.account",
    "btc_predictor.portfolio.accounting",
    "btc_predictor.portfolio.add_execution",
    "btc_predictor.portfolio.entry_execution",
    "btc_predictor.portfolio.exit_execution",
    "btc_predictor.portfolio.lifecycle_persistence",
    "btc_predictor.portfolio.state_machine",
    "btc_predictor.portfolio.stop_execution",
    "btc_predictor.portfolio.trim_execution",
    "btc_predictor.quant",
    "btc_predictor.quant.arrays",
    "btc_predictor.quant.comparisons",
    "btc_predictor.quant.distances",
    "btc_predictor.quant.portfolio",
    "btc_predictor.quant.risk",
    "btc_predictor.quant.rolling",
    "btc_predictor.quant.scoring",
    "btc_predictor.quant.simulation",
    "btc_predictor.quant.transforms",
    "btc_predictor.research",
    "btc_predictor.research.component_ablation",
    "btc_predictor.research.decision_state",
    "btc_predictor.research.feature_interactions",
    "btc_predictor.research.feature_matrix",
    "btc_predictor.research.monte_carlo_risk",
    "btc_predictor.research.paper_trade_outcomes",
    "btc_predictor.research.predictor_diagnostics",
    "btc_predictor.research.price_source_policy",
    "btc_predictor.research.prospective_integration_corpus",
    "btc_predictor.research.prospective_source_integrity",
    "btc_predictor.research.reference_composite",
    "btc_predictor.research.reference_composite_v2",
    "btc_predictor.research.strategy_comparison",
    "btc_predictor.research.strategy_promotion",
    "btc_predictor.research.us_equity_market_closures_v2",
    "btc_predictor.risk",
    "btc_predictor.risk.budget",
    "btc_predictor.risk.buffer",
    "btc_predictor.risk.exposure",
    "btc_predictor.risk.invalidation",
    "btc_predictor.risk.reward",
    "btc_predictor.risk.sizing",
    "btc_predictor.risk.stop",
    "btc_predictor.risk.trailing",
    "btc_predictor.risk.tranches",
    "btc_predictor.signals",
    "btc_predictor.signals.add_requirements",
    "btc_predictor.signals.breakout_retest",
    "btc_predictor.signals.data_quality",
    "btc_predictor.signals.exit_rules",
    "btc_predictor.signals.hard_veto",
    "btc_predictor.signals.higher_low",
    "btc_predictor.signals.no_chase",
    "btc_predictor.signals.reason_codes",
    "btc_predictor.signals.reclaim",
    "btc_predictor.signals.trim",
)

BASELINE_SHA256: dict[str, str] = {
    "btc_predictor/__init__.py": "4574cd41603677a2418e647c98ce52782039067681c61e381858b9e1ae2210ab",
    "btc_predictor/backtest/__init__.py": "8621121925a11b1ca0a6eea3010946774bf8f0dd614d53e166c67debe2dfc475",
    "btc_predictor/backtest/costs.py": "856e44c8925b4bd5a04c44085edc33700e03b6b4595826c78441e2b180330d9f",
    "btc_predictor/backtest/engine.py": "7d6425746023204e30af783339ce65341839e392ddb27291ad72c8287a8be44d",
    "btc_predictor/backtest/parameter_surfaces.py": "8c83788876bcc345dc84fe27b6979eb1f0b23804dfbfded0c4ffd58f08711922",
    "btc_predictor/backtest/regime_performance.py": "d8cc62f2ae5b33884d7f0a4586b5ff54909e47a34812b0c7e1f210458c3301be",
    "btc_predictor/backtest/setup_performance.py": "95a2fe69f5d394cd500bf71922e85e850857400065e0070a2e86737b08c7be99",
    "btc_predictor/backtest/threshold_sweeps.py": "d4fcd2608ef38c9ef03da363f13f5a0e336c95a73270b33e582bef6e0ee91a7f",
    "btc_predictor/backtest/walk_forward.py": "b360ad15c6f5417fe90d7c4f322ce566c42c9fb6dc923b920570ef5afedf910b",
    "btc_predictor/config/__init__.py": "5415c0338107654a4200594230648c1cb19cf7715914e3a6116b6fcc3a769bb5",
    "btc_predictor/config/application.py": "724fe645a6dafd0454763f0457f1bfc20ec867ee310f8e7cbc8600c681ac7e70",
    "btc_predictor/config/runtime.py": "c54e48ae49f9e0943ca9fc0d21045ae9541941ac660b361016275b6828103cf4",
    "btc_predictor/config/strategy.py": "c83eee0e50648967f0a3cab18224c96411d7e6b42c6377896fa1c20ba00dc963",
    "btc_predictor/config/strategy/default.toml": "fcd08f28a8f20091b4913e4ad195634bb25b7dd75fadafaac1697e296783a968",
    "btc_predictor/data/__init__.py": "b111d53703dab75eeeb75165b93945879ffc025363ec694acc25cc34f8277386",
    "btc_predictor/data/audit.py": "9255003cf3824757ce9a50f1153ff26d4d56b853006bf8f129114c0b997ea0d7",
    "btc_predictor/data/bitfinex.py": "0aa6bfc7ff54cf420f3e87e81a99a26a82cc95a7959707f11ce246459f158a80",
    "btc_predictor/data/bitstamp.py": "866fb37f26f1a6eb6ea1b714202ebaae2f02ed56442fd3dee11b1404743c3c93",
    "btc_predictor/data/coinbase.py": "4003ab14e7a4c0565c4fa105d307798463281bff5d269448fed9ee9c1cd047bc",
    "btc_predictor/data/derivatives.py": "f347e2d62a3bbdc6a54dc00f810a5f06cf912bc357fa41dc16d8b038e2e3f931",
    "btc_predictor/data/etf_flows.py": "3446c0b1901985abb00c0b051c32f2f2e400ac290f5d61f17fa9e66ba44b2d92",
    "btc_predictor/data/generic_series.py": "92246cffe41a9c2e4b58111863b86b425fbf0e1dd258f33198875a4151211054",
    "btc_predictor/data/ohlcv.py": "5b5e19a9f61509ff4ce7b99f4e8b8c970348e59096bc8423a79176b0141e56e3",
    "btc_predictor/data/quality.py": "abd4d422c78a13d9ce512dcd09537f9690ae60f115deffae84d8c27389958a57",
    "btc_predictor/db/__init__.py": "7f0d3dbe87600a622d576d90c196caac920dbb9a7e61d1158a4331c95d991cdc",
    "btc_predictor/db/alembic.py": "752d3690799a76dfab9e716d360cdb404cbaa6a0629f373eddb458b50ba0fcb2",
    "btc_predictor/db/base.py": "a8104d0955d029fd15391f3ac49bf1b1052eda8ace0e51d6b3de2800c531ad85",
    "btc_predictor/db/connections.py": "cf75324fadbbaaecc5b9e49237648e0d3f7c9a2c395d65f3c392efeec8682903",
    "btc_predictor/db/derived.py": "fbe1713fe4231cce2f73fcc57bfd53976fd2eee34d6d8f1119a797c23e91ef29",
    "btc_predictor/db/portfolio.py": "a535ae721cf5b2576bf28d51497e002430e9a28a2d6a90008f1fe35bf0cd0823",
    "btc_predictor/db/raw.py": "43781548ed3d6675a24deb35003e8fbf5873b3a78ff9ba19ef52fcb089755d84",
    "btc_predictor/db/signals.py": "088cd0d66ef30c6866a2c0941f3444df56a8340e6f1f1363244358b9b355f3c2",
    "btc_predictor/db/system.py": "acc206c7a16adde26eb6174eecff3c2c30f540fc9f3a9ccc3bdfc8108dc8d129",
    "btc_predictor/features/__init__.py": "3ad251b84af1751ba11ccb38f016217bcda7287d821c47ce3e1195d02ad29050",
    "btc_predictor/features/_scoring.py": "895cef905e6292dd36e2d584e9c41cb00530728b472eace6f2c8626ff1e6ec06",
    "btc_predictor/features/add.py": "996adc4ba9648c0122bcaa439a4e607b6178e1731e731a5a0329b99d885290f8",
    "btc_predictor/features/entry.py": "061975dbf8a1c18efd6d36da9812215309fa4a7bd8ef0d9ac65555510f270f1e",
    "btc_predictor/features/flow.py": "8a05e6861ba39b19acbbb736407f497a2490d2aff4128acdfc403ed5dffcb558",
    "btc_predictor/features/hold.py": "f7724f8a6b436d2223ad3071ad221604bcc0251ac317dd38de4338b563dfafc7",
    "btc_predictor/features/momentum.py": "9681b7093c5bd6fa7377f61b131911b5393b18d7f2c9b23799ea079ca52638b4",
    "btc_predictor/features/positioning.py": "b23ce0f240d82f180e24c74eb552e5e46bbd2b6fc6e6af8faa1cfa430436700e",
    "btc_predictor/features/regime.py": "0e86be6a3d0f472e686d3e6086817384488f7c24b1399581ebf3d8a05ccdb7d4",
    "btc_predictor/features/rolling.py": "2f4b8ea3330d72ad50414e558b26434ff04203082d658cd0ac93e460c948a85c",
    "btc_predictor/features/scoring_contracts.py": "ab5ff4c4ed35a974b3c7f183c076d01a2292976329a3dc6c8a9c9c2798495257",
    "btc_predictor/features/setup.py": "bef4346343ff5a3bd0d105d1604a8fbce8709aa61e3cda6189e2d51a293fd49e",
    "btc_predictor/features/structure.py": "35576215f66ae07b43c75638b4b29abd30b2fe6a868a0607664a5d54209d76b6",
    "btc_predictor/features/trend.py": "041050e9ada0c2ce1cbcff1af602fe3e4b3f22aee4289362465607068f0fe634",
    "btc_predictor/features/volatility.py": "bd81be840d70ee2266ba8d7003509c0ae771ecca8d0a083f39d2d47d6f37d27b",
    "btc_predictor/levels/__init__.py": "99e7508f39aff33e329a3245fff6b505c07cfda60589750fb67d70ebb0d22817",
    "btc_predictor/levels/anchored_vwap.py": "1e51daa94a4291b6ebee424056c1836e0c920ac845896d2a0265faa84c7952f1",
    "btc_predictor/levels/breakout.py": "d19d388ba1f2912b0efcefb11783334a9b2088d84d2eda465ee559bbae2b3d1c",
    "btc_predictor/levels/clustering.py": "4c2c35203e4dd520bcff53aea1e5a218f119de1e937e2f6f0906929f0d273ed4",
    "btc_predictor/levels/strength.py": "5d74ad41159c086c37754bdd661c8e5b01d5327ee04987a0ea636cfad97a0ab2",
    "btc_predictor/levels/swing.py": "ae7cd9ff611bfbb0d883937de69be7c050f812df7551fa254d77bdc7f9ab56eb",
    "btc_predictor/levels/volume_profile.py": "84e524f6f2b251fba9b738f6b5d5af0bbfd602518de349b4cb687ba9f5141fb3",
    "btc_predictor/logging.py": "559908e00e333c2487636fd3f54da3c5d5ffe0973b60bf183d6f390cced4af39",
    "btc_predictor/portfolio/__init__.py": "1fff3db1b4620954fa2752933d41e07a3e3b44f44ae1446ff999d27b31f6af60",
    "btc_predictor/portfolio/account.py": "6acb770d1399042d5dd214deac6b95c99842ce3f2270259d0791afa401c2d865",
    "btc_predictor/portfolio/accounting.py": "e9f007fec30d0ba5c589d47942ccacf76c51db12cc3870c970805970e5dfe219",
    "btc_predictor/portfolio/add_execution.py": "1482827a43f5f67ff74343e9a98acd688785a12ec3827fab6f4fa745ab1f84b6",
    "btc_predictor/portfolio/entry_execution.py": "87eac95a5ef4ca5fb694314d7d09d6b61d0c1eaeafc862b2da12385cdbdced73",
    "btc_predictor/portfolio/exit_execution.py": "90297cf3ef36e80f09289e5922e268a9322bd65e227c60f490797221f7925ed2",
    "btc_predictor/portfolio/lifecycle_persistence.py": "ba285de8bc9260f9f7701249cb55100e0dcfb77c953d7eaa29fa22e742acbc10",
    "btc_predictor/portfolio/state_machine.py": "88cb80d55756dfba7235d786d589c3489f38c815c23801ffc9da94903f45b09f",
    "btc_predictor/portfolio/stop_execution.py": "6c7613adbf74942405dab5a676b97c8e022500a6a069bb0537ed7eca7be92bf2",
    "btc_predictor/portfolio/trim_execution.py": "24287629714c548f40171b3b5202e9e6c510b95d5a02f2969f2393b5f9dac12e",
    "btc_predictor/quant/__init__.py": "3e731c565e559e66678a37d899da6ca9c079f99d1083438ab1b9ab8befbda230",
    "btc_predictor/quant/arrays.py": "645db15444aaec585a9a568da66fc90e0f17aa8bffce0d9a0d6245f2eaa81de5",
    "btc_predictor/quant/comparisons.py": "55aa8e923819766a6ce0c3135c9e97fdbc11611fb677d1d0289b802487bf3faf",
    "btc_predictor/quant/distances.py": "197557c355ca35674e41f40e0389217ffdcedc384a0df8035d6768a493a4a99a",
    "btc_predictor/quant/portfolio.py": "3a47d5c50741451149e9f27911b34d363d6c54d2823b2b5d4c59ada3869a5060",
    "btc_predictor/quant/risk.py": "7c0055648346de42fb221b1ab82f40189377f74904ecc11bc191449ebf57c004",
    "btc_predictor/quant/rolling.py": "a051263bb2b0b019cb75f76a2487c0b13fdd6182e1ce4c92c30382515b2c7448",
    "btc_predictor/quant/scoring.py": "2fa354c30c753fc4b402d3876502db17f153f9b19d54a5d3e4c0d608546c0780",
    "btc_predictor/quant/simulation.py": "ecd22cef06d34b9a7b6a8f13767e1a07f1dd48664c79f5dbbd6b938beb123831",
    "btc_predictor/quant/transforms.py": "ce56b842a5ca1f16fa2331b40fa2d5e3c9d94199ab6b3604f460417972d6b089",
    "btc_predictor/research/__init__.py": "7ed16cc01be76004ddbd728f6c547c04393ac97787c24b1192384f193f210059",
    "btc_predictor/research/component_ablation.py": "02f7d7e13b861c6b00cdce6cee6e5efc6e9922aaddafcc45344a6b35467f463b",
    "btc_predictor/research/decision_state.py": "ec8f5de75ca1e98aab74c802f81b0817d674d067a49e6a64dac169ee8493ac87",
    "btc_predictor/research/feature_interactions.py": "a5da8956ca4dd261c7095a5077cbc70e5910a3b3ea614a1d8dca52b3dbaa91a2",
    "btc_predictor/research/feature_matrix.py": "e67a43becd823dbcbe36f15127454774ca00a3302beb97ac6a56d87cf8940a49",
    "btc_predictor/research/monte_carlo_risk.py": "d69aa5bd3313eec51fac6569507249cb0325de16acbe384451d4fd3cf129b6a7",
    "btc_predictor/research/paper_trade_outcomes.py": "05bd7a790a17d223def02ea408e8c87c62571d0816fd35c0e64249ddc753f733",
    "btc_predictor/research/predictor_diagnostics.py": "4b23d3da3aeb2eb70ea8540f357922d28007e4727a68f5d7329ea5f319a7d72b",
    "btc_predictor/research/price_source_policy.py": "71137e8dba309a229dcc157e3df1ad29f3f9cc350c58a37c3290b8d4b0df07a0",
    "btc_predictor/research/prospective_integration_corpus.py": "03b6f19622f146b30962641cd1644fba2390012eb958d171c0cb1a6d4cc936c1",
    "btc_predictor/research/prospective_source_integrity.py": "ed5bb51c78d23a93793ecf17e5362c9cc5d2448534d5c44d40cef7da83ded6a0",
    "btc_predictor/research/reference_composite.py": "6e4ab5d0c2ce970636728cd11e964184468e684ae0da09ec84baf2e72413a7b7",
    "btc_predictor/research/reference_composite_v2.py": "cf5d534a46a989c451785da7d4d598bad8eea9824c5b1dc7cedc5912d29a4b15",
    "btc_predictor/research/strategy_comparison.py": "44636078d1371d87ac3aef0b87b367b3520e21ba4d4190674f45250b5d33ca77",
    "btc_predictor/research/strategy_promotion.py": "82c9d1fe1f3df5ff20d8f76dab0170a0a4a701a0346e42f753d37536d1f55e7d",
    "btc_predictor/risk/__init__.py": "e8f10cb1e433c4b8d7b93558a7041182e699a92cc4bf9a5b136e6bd600906976",
    "btc_predictor/risk/budget.py": "f16cafdda0515732e7a878af89a18450fbc40cedc908b7e8eb6fc7c1a1b342a9",
    "btc_predictor/risk/buffer.py": "28adc5d5e19dbdacf5c89e843bab501034035bd94d144e076e16a73059ec4c28",
    "btc_predictor/risk/exposure.py": "63b566aa6b421507268eb343245bc161c0c6e7ce5be9d492949bfef45bbad00a",
    "btc_predictor/risk/invalidation.py": "182d62c17500c0527de82fb5e6ec76b0d53ca57678440fc973b33cf4f40f2d9d",
    "btc_predictor/risk/reward.py": "490ff52e8a387a1150ca96b944fe2a25b704bb5252c42f6174b16e2fa7516aac",
    "btc_predictor/risk/sizing.py": "8c637f6d2b25e97cc98ac94188efecba3ff2875e70bf44682feca53adc8a1b3f",
    "btc_predictor/risk/stop.py": "ac65d1b90d691454ed3abb38a392e85fdb9c073bfe30a14bd6f42e7c9d7d79c6",
    "btc_predictor/risk/trailing.py": "9bdd924c6d326f38cbddd3bd0310ff6dfa9ff5287389ab58498dea149971d795",
    "btc_predictor/risk/tranches.py": "e522bf575529e00d95482efd7cbc5c34a9888821ff326b3c4eb5f34db2ceb9fa",
    "btc_predictor/signals/__init__.py": "4cec6de171f26b3420adc4e33dcf68e1da339aef5a0afc68b21b5835d5dc4869",
    "btc_predictor/signals/add_requirements.py": "3f4767d5f6308870a448cb84d96d3c95b259dbaa3f4e5218ed3362cfe3acebb8",
    "btc_predictor/signals/breakout_retest.py": "28e8649803a9d2e6502d5e38ad8570073d67d8faf6a7ad52bd442a4dedf4f999",
    "btc_predictor/signals/data_quality.py": "36eda24a209dbfc13c21cb30682efb20a0ec77b221e52fe9852f175f0caed1c7",
    "btc_predictor/signals/exit_rules.py": "d76483f348ada1cf61dfdb1c4a038c41aad4254810b176c44dc8dabcd5301fff",
    "btc_predictor/signals/hard_veto.py": "b1a9d2fae0f88a2553557e3de44d3dad172c35bf32090ef4dfc4affbeb13c5ef",
    "btc_predictor/signals/higher_low.py": "f0fac06e0a77cde3f5f258b994969e34247f76517020c77c12687d9356bd222b",
    "btc_predictor/signals/no_chase.py": "c00773594032044920e9d547f096fb3878f965085c11ab7e0be314c810432b18",
    "btc_predictor/signals/reason_codes.py": "0a8d8f374bca3d7cf0cf57c48a1c55c7b1bebb237527698bdc553483027cc850",
    "btc_predictor/signals/reclaim.py": "c95ec5ad2a75e13f7ef3937fd934bd11aedc8d3ff6d340d09570a8f95319331c",
    "btc_predictor/signals/trim.py": "11f92d0452835d760169055504c8e0b6a3c0f90257edc76e7093c9abd1b4db2d",
}

DRIFT_TABLE: dict[str, dict[str, str]] = {
    "btc_predictor/db/__init__.py": {
        "change": CHANGE_MODIFIED,
        "classification": NOT_MATERIAL,
        "reason": "re-exports the research schema's trusted-acquisition table (TRUSTED_ACQUISITION_PRIMARY_KEY, "
        "etf_calendar_trusted_acquisitions, research_metadata); no raw table, row type or query changes",
        "sha256": "727888bddc13417f2f89d400ad63205f9d9fb0e50b23940cc9487350551e25b4",
        "ticket": "POSTP1-001V2B",
    },
    "btc_predictor/db/research.py": {
        "change": CHANGE_ADDED,
        "classification": NOT_MATERIAL,
        "reason": "the research schema's own MetaData and its one ETF-calendar acquisition table; R1 reads only "
        "raw tables, each created alone from the raw MetaData, so nothing R1 derives reads it",
        "sha256": "b49c080102aea7ba04ae1f1ff02892179c2d366a1bc6d696206217f93660dfa0",
        "ticket": "POSTP1-001V2B",
    },
    "btc_predictor/research/us_equity_market_closures_v2.py": {
        "change": CHANGE_ADDED,
        "classification": MATERIAL,
        "reason": "the closure table T2 (Q15), the genesis of R1's release ledger, reviewed by POSTP1-002V2A-T2",
        "sha256": "63dc14f09f655516c70291fbe6e95683e51cec3be93a72aeb5b8cc3a41e8405b",
        "ticket": "POSTP1-001V2A-T2",
    },
    "prospective_evidence/us_equity_market_closure_table_v2/closure_table.json": {
        "change": CHANGE_ADDED,
        "classification": MATERIAL,
        "reason": "T2's frozen closure rows, read through its loader's own hash binding",
        "sha256": "6b547e2951537211d78f335de2b56962f117311ea48c411d53d2cba166376277",
        "ticket": "POSTP1-001V2A-T2",
    },
    "prospective_evidence/us_equity_market_closure_table_v2/source_index.json": {
        "change": CHANGE_ADDED,
        "classification": MATERIAL,
        "reason": "T2's frozen source index, read through its loader's own hash binding",
        "sha256": "250bbf9ef8e048ee057b9d6a4eb6a2008a6b56565323ae73fa9315305d1f9372",
        "ticket": "POSTP1-001V2A-T2",
    },
    "prospective_evidence/us_equity_market_closure_table_v2/us_equity_market_closure_table_v2_definition.json": {
        "change": CHANGE_ADDED,
        "classification": MATERIAL,
        "reason": "T2's frozen definition, read through its loader's own hash binding",
        "sha256": "c6a4b268612e5707ec1f7352766f0f3fe0a3586bba6a86ca45d61922221ae7fd",
        "ticket": "POSTP1-001V2A-T2",
    },
}

# every distribution a module the R1 import loads comes from: NumPy, SciPy and SQLAlchemy
# (R3-7), alembic (the closure's migrations module), and what those load in turn
RUNTIME_DISTRIBUTIONS: tuple[str, ...] = (
    "Mako",
    "MarkupSafe",
    "Pygments",
    "SQLAlchemy",
    "alembic",
    "greenlet",
    "numpy",
    "scipy",
    "typing_extensions",
)

# the owner's .venv312; the interpreter's real path is recorded in each manifest, not frozen
FROZEN_RUNTIME: dict[str, Any] = {
    "decimal": {"implementation": "C", "libmpdec_version": "4.0.0", "module_version": "1.70"},
    "distributions": {
        "Mako": {
            "record_sha256": "1f6152b95cde2c3543732719a29a72d840e2f601d052fd491acc6cf08d038176",
            "verified_files": 40,
            "version": "1.4.1",
        },
        "MarkupSafe": {
            "record_sha256": "cf94542b5c0d5a7bb16c08bcd035ef0c71d9bf579a9cd21e4c52626155144b3c",
            "verified_files": 11,
            "version": "3.0.3",
        },
        "Pygments": {
            "record_sha256": "9de716cadad73441cea36b1f759684e5936694da2e34943ce527a4ee726ffe7e",
            "verified_files": 350,
            "version": "2.21.0",
        },
        "SQLAlchemy": {
            "record_sha256": "c386ba92b9d4998a846119301af8e71e13c741826ad4e6ad9103bde4b390a5b9",
            "verified_files": 274,
            "version": "2.0.52",
        },
        "alembic": {
            "record_sha256": "ebbb23640b1d2a9c5554db547f0af8ce79c36320e268ed25a376851e3c40dbe7",
            "verified_files": 103,
            "version": "1.19.1",
        },
        "greenlet": {
            "record_sha256": "f9c312feed0b9d53d65029dd720620ac48866d93d59669fb78530367b954e758",
            "verified_files": 99,
            "version": "3.5.5",
        },
        "numpy": {
            "record_sha256": "7cde927bec887ea8c7a9be3d1e5c6719e504b4e11e29bddc66ed328f64dd9faa",
            "verified_files": 928,
            "version": "2.5.2",
        },
        "scipy": {
            "record_sha256": "d376f6be3fce626b65090112b4498ae3221a25f6c8cb8d5fe46dd9f31d324858",
            "verified_files": 1432,
            "version": "1.18.1",
        },
        "typing_extensions": {
            "record_sha256": "78f74ed46a377d6e1debed78b3e994ff9cfe02a529d393d7c8ab80989bd25079",
            "verified_files": 5,
            "version": "4.16.0",
        },
    },
    "implementation": "cpython-312",
    "interpreter_flags": {"int_max_str_digits": 4300, "optimize": 0},
    "interpreter_sha256": "fa67443527ed9647f760d807e2a38f26340757123e643c4639cf273ed15d5ea7",
    "python_version": "3.12.14 (main, Aug 25 2026, 14:00:49) [Clang 22.1.3 ]",
    "site_customizer_files": [],
    "site_customizers": [],
    "sqlite_version": "3.53.1",
    "startup_hooks": {
        "__editable__.bitcoin_swing_predictor-0.1.0.pth": "729bcfac740e04d0ab62e2d5cff675f2da8491369c7fd328a4d12df15298acff",
        "__editable___bitcoin_swing_predictor_0_1_0_finder.py": "31caeb8e2b1cad778d8923078526cdbb578466821b03a9c5bbe5b74f6c0ffeaf",
        "a1_coverage.pth": "ef2ed06d19867ec669c09a804060666a9cd5e383af0a9d11aa2de79b77d448e8",
    },
    "stdlib_sha256": "f9f3ba98bd0ad66f480b2fa16d2207e16b07d34e129ac5b44acd6151cebf8e3d",
}
