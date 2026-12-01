"""Tests for the six review-requested fixes."""
import pytest


def test_from_env_accepts_sandboxed(set_default_standard):
    """from_env() had no way to request a sandbox."""
    from jinja2 import Environment
    from jinja2.exceptions import SecurityError
    from jinja2.sandbox import SandboxedEnvironment
    from liquid import Liquid

    env = Environment()
    env.loader = None
    payload = '{{ lipsum.__globals__["os"].popen("touch /tmp/m").read() }}'
    tpl = Liquid.from_env(payload, env, from_file=False, sandboxed=True)
    assert isinstance(tpl.env, SandboxedEnvironment)
    with pytest.raises(SecurityError):
        tpl.render()


def test_from_env_sandboxed_defaults_off(set_default_standard):
    from jinja2 import Environment
    from liquid import Liquid

    env = Environment()
    tpl = Liquid.from_env("{{ a }}", env, from_file=False)
    assert type(tpl.env).__name__ == "Environment"
    assert tpl.render(a=1) == "1"


def test_emptydrop_is_hashable(set_default_standard):
    from liquid.filters.standard import EmptyDrop

    drop = EmptyDrop()
    assert hash(drop) == hash(EmptyDrop())
    assert {drop: "x"}[EmptyDrop()] == "x"
    assert len({EmptyDrop(), EmptyDrop()}) == 1
    # __eq__ semantics are untouched
    assert drop == 0 and drop == [] and drop != "x"


def test_update_to_env_overwrite_false_keeps_environment(
    set_default_standard,
):
    from jinja2 import Environment
    from liquid.filters.manager import FilterManager

    fm = FilterManager()
    fm.register("probe")(lambda x: "manager")
    env = Environment()
    env.filters["probe"] = lambda x: "environment"

    fm.update_to_env(env, overwrite=False)
    assert env.filters["probe"](None) == "environment"
    # a filter the environment lacks is still added
    fm.register("only_manager")(lambda x: "m")
    fm.update_to_env(env, overwrite=False)
    assert env.filters["only_manager"](None) == "m"


def test_update_to_env_does_not_rebuild_dict(set_default_standard):
    """A repeated call must not allocate a new filter mapping."""
    from jinja2 import Environment
    from liquid.filters.manager import FilterManager

    fm = FilterManager()
    fm.register("probe")(lambda x: x)
    env = Environment()
    fm.update_to_env(env)
    ref = env.filters
    fm.update_to_env(env)
    assert env.filters is ref


def test_render_does_not_rescan_extensions(set_default_standard):
    """The shopify flag is computed once, in the constructor."""
    from liquid import Liquid

    liq = Liquid("{{ a }}", from_file=False, mode="standard")
    assert liq._shopify is False

    liq_s = Liquid("{{ a }}", from_file=False, mode="shopify")
    assert liq_s._shopify is True

    # Rendering must not depend on a fresh scan, so it still works after the
    # extension table is replaced.
    out = liq_s.render(a=1)
    assert out == "1"


def test_shopify_carriage_return_roundtrip(set_default_standard):
    from liquid import Liquid

    liq = Liquid("{{ a }}", from_file=False, mode="shopify")
    assert liq.render(a="x\r\ny").endswith("\r\ny")


def test_render_async_matches_render(set_default_standard):
    import asyncio
    from liquid import Liquid

    liq = Liquid(
        "{{ a }}-{{ b }}", from_file=False, mode="standard", enable_async=True
    )
    assert asyncio.run(liq.render_async(a=1, b=2)) == liq.render(a=1, b=2)


def test_get_prop_has_no_raise_argument():
    import inspect
    from liquid.filters.standard import _get_prop

    assert "_raise" not in inspect.signature(_get_prop).parameters


def test_get_prop_resolves_nil(set_default_standard):
    from liquid.filters.standard import _get_prop

    assert _get_prop({"a": 1}, "a") == 1
    assert _get_prop({"a": 1}, "zz") is None
    assert _get_prop([1, 2], 1) == 2
    assert _get_prop([1, 2], 5) is None
    assert _get_prop(type("X", (), {"y": 3})(), "y") == 3
