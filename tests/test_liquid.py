from jinja2.environment import Environment
from jinja2.sandbox import ImmutableSandboxedEnvironment, SandboxedEnvironment
from jinja2.loaders import FileSystemLoader
from jinja2.exceptions import SecurityError
from liquid.liquid import Liquid
import pytest  # noqa: F401


def test_env_args(set_default_standard):
    loader = FileSystemLoader("~")
    tpl = Liquid(
        "{$ a $}",
        variable_start_string="{$",
        variable_end_string="$}",
        x=1,
        loader=loader,
    )
    assert tpl.render(a=1) == "1"
    assert tpl.env.x == 1


def test_sandboxed_env(set_default_standard):
    tpl = Liquid(
        '{{  lipsum.__globals__["os"].popen("touch /tmp/marker").read()}}',
        from_file=False,
        sandboxed=True,
    )
    with pytest.raises(SecurityError):
        tpl.render()


def test_from_env(set_default_standard):
    loader = FileSystemLoader("~")
    env = Environment(
        loader=loader,
        variable_start_string="{$",
        variable_end_string="$}",
    )
    tpl = Liquid.from_env("{$ a $}", env)
    assert tpl.render(a=1) == "1"

    tpl = Liquid(
        "{@ a @}",
        env=env,
        # override the env's settings
        variable_start_string="{@",
        variable_end_string="@}",
    )
    assert tpl.render(a=1) == "1"


def test_async_render(set_default_standard):
    import asyncio
    tpl = Liquid('{{ a }}', enable_async=True)

    try:
        run = asyncio.run
    except AttributeError:
        loop = asyncio.get_event_loop()
        run = loop.run_until_complete

    assert run(tpl.render_async(a=1)) == "1"


def test_sandboxed_env_with_existing_env(set_default_standard):
    # `sandboxed` used to be discarded whenever `env` was also given: the
    # overlay kept the parent's plain Environment class.
    payload = '{{ lipsum.__globals__["os"].popen("touch /tmp/marker").read() }}'
    env = Environment()
    tpl = Liquid(payload, from_file=False, env=env, sandboxed=True)
    assert isinstance(tpl.env, SandboxedEnvironment)
    with pytest.raises(SecurityError):
        tpl.render()
    # The caller's environment must not be mutated into a sandbox.
    assert type(env) is Environment


def test_sandboxed_env_shares_parent_globals(set_default_standard):
    env = Environment()
    env.globals["tag"] = "PARENT"
    tpl = Liquid("{{ tag }}", from_file=False, env=env, sandboxed=True)
    assert tpl.render() == "PARENT"


@pytest.mark.parametrize("mode", ["standard", "jekyll", "shopify"])
@pytest.mark.parametrize("name", ["attr", "map", "liquid_map"])
def test_sandboxed_property_filters_block_private_attributes(mode, name):
    expr = '"" | attr("__class__")' if name == "attr" else (
        '[""] | ' + name + '("__class__") | first'
    )
    tpl = Liquid("{{ " + expr + " }}", from_file=False, mode=mode, sandboxed=True)
    assert tpl.render() in ("", "None")


def test_sandboxed_property_filters_use_custom_policy(set_default_standard):
    class RestrictedSandbox(SandboxedEnvironment):
        def is_safe_attribute(self, obj, attr, value):
            return attr != "restricted" and super().is_safe_attribute(obj, attr, value)

    class Item:
        visible = "public"
        restricted = "secret"

    template = (
        "{{ item | attr('visible') }}|{{ item | attr('restricted') }}|"
        "{{ items | map('restricted') | first }}|"
        "{{ items | where('restricted', 'secret') | bool }}|"
        "{{ mapping | attr('_key') }}"
    )
    tpl = Liquid(template, env=RestrictedSandbox(), from_file=False)
    assert tpl.render(item=Item(), items=[Item()], mapping={"_key": "value"}) == (
        "public|None|None|False|value"
    )
    assert Liquid("{{ item | attr('restricted') }}", from_file=False).render(
        item=Item()
    ) == "secret"


def test_shopify_property_filters_use_custom_policy(set_default_shopify):
    class RestrictedSandbox(SandboxedEnvironment):
        def is_safe_attribute(self, obj, attr, value):
            return attr != "restricted" and super().is_safe_attribute(obj, attr, value)

    class Item:
        restricted = "secret"

    template = (
        "{{ items | map('restricted') | first }}|"
        "{{ items | where('restricted', 'secret') | size }}|"
        "{{ items | reject('restricted', 'secret') | size }}|"
        "{{ items | join(',', 'restricted') }}|"
        "{{ items | sort('restricted') | map('restricted') | first }}"
    )
    tpl = Liquid(template, env=RestrictedSandbox(), from_file=False)
    assert tpl.render(items=[Item()]) == "|0|1|None|"


def test_sandboxed_filters_preserve_immutable_and_format_policies(set_default_standard):
    env = ImmutableSandboxedEnvironment()
    tpl = Liquid(
        "{{ items | map('append') | first }}|{{ value | attr('format')('') }}",
        env=env,
        from_file=False,
    )
    assert tpl.render(items=[[1]], value="{0.__class__}") == "None|"


def test_sandboxed_filter_out_of_range_index(set_default_standard):
    tpl = Liquid("{{ xs | attr(5) }}", from_file=False, sandboxed=True)
    assert tpl.render(xs=[1, 2]) == "None"


@pytest.mark.parametrize("kwargs", [
    {"sandboxed": True},
    {"env": SandboxedEnvironment()},
])
def test_wild_mode_rejects_sandbox(kwargs):
    with pytest.raises(ValueError, match="wild mode.*sandbox"):
        Liquid("", from_file=False, mode="wild", **kwargs)
