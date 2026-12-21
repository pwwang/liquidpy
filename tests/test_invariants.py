import pytest
from jinja2 import Environment

from liquid import Liquid
from liquid.filters.manager import FilterManager
from liquid.filters.standard import EmptyDrop, _get_prop


def test_late_bind_idempotent_and_alias_shared():
    from liquid.filters.standard import standard_filter_manager as fm
    w1 = fm.filters["map"]
    w2 = fm.filters["liquid_map"]
    assert getattr(w1, "__liquid_late_bind__", None)
    assert w2 is w1
    fm.late_bind(["map"])
    fm.late_bind(["map", "liquid_map"])
    assert fm.filters["map"] is w1
    assert fm.filters["liquid_map"] is w1


def test_late_bind_rejects_foreign_function():
    from liquid.filters.manager import FilterManager
    fm = FilterManager()

    @fm.register("foo")
    def foo(x):
        return x
    with pytest.raises(ValueError):
        fm.late_bind(["foo"])


def test_get_prop_missing_returns_none():
    assert _get_prop({"a": 1}, "a") == 1
    assert _get_prop({"a": 1}, "b") is None
    assert _get_prop([1], 5) is None
    assert _get_prop(object(), "missing") is None
    assert _get_prop([1, 2], 1) == 2


def test_sandboxed_overlay_env():
    parent = Environment()
    liq = Liquid("{{ 1 + 1 }}", env=parent, sandboxed=True, from_file=False)
    assert liq.render() == "2"
    from jinja2.sandbox import SandboxedEnvironment
    assert isinstance(liq.env, SandboxedEnvironment)
    # parent untouched
    from jinja2 import Environment as Env
    assert type(parent) is Env


@pytest.mark.xfail(strict=True, reason=(
    "EmptyDrop.__eq__ returns True for every falsy value, but __hash__ is a "
    "constant unrelated to hash(0)/hash(''), violating the hash/eq contract."
))
def test_emptydrop_hash_matches_equal_values():
    e = EmptyDrop()
    assert e == 0 and e == ""
    assert hash(e) == hash(0) or hash(e) == hash("")
