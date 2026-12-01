from jinja2.environment import Environment
from jinja2.sandbox import SandboxedEnvironment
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
