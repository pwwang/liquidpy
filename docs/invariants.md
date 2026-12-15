# Implicit invariants — `liquidpy`

Scope: `liquidpy` Jinja2-based Liquid engine wrappers, filter manager and standard filters.

Status legend: **proven** = step-by-step argument from cited lines (plus tests where noted); **argued-only** = argued from cited lines and/or a bounded hypothesis search, not a proof; **counterexample found** = minimized failing case saved as an `xfail` test in `tests/test_invariants.py`; **unverified** = not established.

| ID | Invariant | Location | Status | Opt-relevant | Evidence |
|----|-----------|----------|--------|--------------|----------|
| INV-1 | `FilterManager.late_bind` wraps an underlying filter function once per function object, keeping aliases sharing one wrapper and making repeated calls idempotent | `liquid/filters/manager.py:66-88` | proven | YES — late_bind exists to hot-swap filters; repeated wrapping would change identity/behaviour | Argument: checks `getattr(filt, '__liquid_late_bind__', None)` to skip already-wrapped (84-85); `wrapped` dict keyed by `id(filt)` wraps once per underlying function (81-88). Passing test `test_late_bind_idempotent_and_alias_shared`. |
| INV-2 | `EmptyDrop` satisfies the Python hash/eq contract with all values it compares equal to | `liquid/filters/standard.py:68-92` | counterexample found | No — template equality semantics; flagged as design question | Argument: `__eq__` returns `not bool(other)` (79-80) so `EmptyDrop() == 0` and `EmptyDrop() == ''` are True, while `__hash__` returns a constant hash of the class (88-89) that differs from both `hash(0)` and `hash('')`. Hence `{EmptyDrop(): 1}.get(0)` fails although equal. Minimized `xfail` test `test_emptydrop_hash_matches_equal_values`. |
| INV-3 | `_get_prop` resolves missing keys, out-of-range indices and invalid attribute lookups to `None` | `liquid/filters/standard.py:95-110` | proven | No | Argument: tries `obj[prop]`, catches TypeError/KeyError/IndexError (102-105), then `getattr(obj, prop)`, catches AttributeError/TypeError and returns None (105-110). Passing test `test_get_prop_missing_returns_none`. |
| INV-4 | Passing an existing Jinja `env` overlays it (shares globals/filters) and `sandboxed=True` is still enforced | `liquid/liquid.py:110-121` | proven | No | Argument: `env.overlay(**env_args, loader=loader)` (115) shares parent globals/filters per Jinja overlay; if sandboxed and overlay kept the parent's non-sandbox class, it reassigns `__class__` to `SandboxedEnvironment` (116-117). Passing test `test_sandboxed_overlay_env`. |
| INV-5 | A `Liquid` object's render is deterministic for a fixed template/env/data; env construction does not mutate the passed-in env's filters when `env` is None | `liquid/liquid.py:55-213` | argued-only | YES — engine construction is an import/render-time cost candidate for caching; template/env state is mutable through `env.filters` | Argument: fresh `Environment`/`SandboxedEnvironment` built per instance (118-121), filters/globals populated via `update_to_env` (126) and `filters` kwarg (196-197), string template compiled at 213. With `env=` passed, `overlay` intentionally shares parent globals/filters (see INV-4), so caching a compiled template across different `filters`/`globals` kwargs would be wrong. Argued-only from code. |

## Details
### INV-1
- Invariant: `FilterManager.late_bind` wraps an underlying filter function once per function object, keeping aliases sharing one wrapper and making repeated calls idempotent
- Location: `liquid/filters/manager.py:66-88`
- Status: **proven**
- Optimization relevance: YES — late_bind exists to hot-swap filters; repeated wrapping would change identity/behaviour
- Evidence: Argument: checks `getattr(filt, '__liquid_late_bind__', None)` to skip already-wrapped (84-85); `wrapped` dict keyed by `id(filt)` wraps once per underlying function (81-88). Passing test `test_late_bind_idempotent_and_alias_shared`.

### INV-2
- Invariant: `EmptyDrop` satisfies the Python hash/eq contract with all values it compares equal to
- Location: `liquid/filters/standard.py:68-92`
- Status: **counterexample found**
- Optimization relevance: No — template equality semantics; flagged as design question
- Evidence: Argument: `__eq__` returns `not bool(other)` (79-80) so `EmptyDrop() == 0` and `EmptyDrop() == ''` are True, while `__hash__` returns a constant hash of the class (88-89) that differs from both `hash(0)` and `hash('')`. Hence `{EmptyDrop(): 1}.get(0)` fails although equal. Minimized `xfail` test `test_emptydrop_hash_matches_equal_values`.

### INV-3
- Invariant: `_get_prop` resolves missing keys, out-of-range indices and invalid attribute lookups to `None`
- Location: `liquid/filters/standard.py:95-110`
- Status: **proven**
- Optimization relevance: No
- Evidence: Argument: tries `obj[prop]`, catches TypeError/KeyError/IndexError (102-105), then `getattr(obj, prop)`, catches AttributeError/TypeError and returns None (105-110). Passing test `test_get_prop_missing_returns_none`.

### INV-4
- Invariant: Passing an existing Jinja `env` overlays it (shares globals/filters) and `sandboxed=True` is still enforced
- Location: `liquid/liquid.py:110-121`
- Status: **proven**
- Optimization relevance: No
- Evidence: Argument: `env.overlay(**env_args, loader=loader)` (115) shares parent globals/filters per Jinja overlay; if sandboxed and overlay kept the parent's non-sandbox class, it reassigns `__class__` to `SandboxedEnvironment` (116-117). Passing test `test_sandboxed_overlay_env`.

### INV-5
- Invariant: A `Liquid` object's render is deterministic for a fixed template/env/data; env construction does not mutate the passed-in env's filters when `env` is None
- Location: `liquid/liquid.py:55-213`
- Status: **argued-only**
- Optimization relevance: YES — engine construction is an import/render-time cost candidate for caching; template/env state is mutable through `env.filters`
- Evidence: Argument: fresh `Environment`/`SandboxedEnvironment` built per instance (118-121), filters/globals populated via `update_to_env` (126) and `filters` kwarg (196-197), string template compiled at 213. With `env=` passed, `overlay` intentionally shares parent globals/filters (see INV-4), so caching a compiled template across different `filters`/`globals` kwargs would be wrong. Argued-only from code.
