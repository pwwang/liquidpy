"""General property tests for historical liquidpy fixes.

Every test encodes a general invariant (round-trip, idempotence, alias
consistency, nil propagation, ordering stability, ...) rather than replaying
one reported example.
"""
import json
import math
import re
from datetime import datetime
from decimal import Decimal, ROUND_HALF_UP
from types import SimpleNamespace

import pytest
from hypothesis import HealthCheck, given, settings, strategies as st
from jinja2 import Environment
from jinja2.exceptions import SecurityError
from jinja2.sandbox import SandboxedEnvironment

from liquid import Liquid
import liquid.filters.standard as standard
from liquid.filters.manager import FilterManager
from liquid.filters.standard import EmptyDrop


ALPHA = "abcXYZ0123-_éß中"
UNICODE_ALPHA = "abcXYZ0123-_éß中🚀́"
SCALAR = st.one_of(
    st.none(),
    st.booleans(),
    st.integers(-3, 3),
    st.text(alphabet=ALPHA, max_size=3),
)
LIQUID_VALUE = st.recursive(
    SCALAR,
    lambda children: st.one_of(
        st.lists(children, max_size=3),
        st.dictionaries(
            st.text(alphabet="abc-_é", min_size=1, max_size=3),
            children,
            max_size=3,
        ),
    ),
    max_leaves=7,
)
NO_MAP_VALUE = st.recursive(
    SCALAR,
    lambda children: st.lists(children, max_size=3),
    max_leaves=7,
)

SETTINGS = settings(max_examples=50, deadline=None, database=None)


_L_CACHE = {}


def L(template, mode="standard", **kwargs):
    key = (template, mode, tuple(sorted(kwargs.items())))
    if key not in _L_CACHE:
        _L_CACHE[key] = Liquid(
            template, from_file=False, mode=mode, **kwargs
        )
    return _L_CACHE[key]


def _liquid_equal(left, right):
    """Oracle for Shopify liquid equality."""
    if isinstance(left, bool) != isinstance(right, bool):
        return False
    if isinstance(left, dict) and isinstance(right, dict):
        return left.keys() == right.keys() and all(
            _liquid_equal(left[k], right[k]) for k in left
        )
    if isinstance(left, list) and isinstance(right, list):
        return len(left) == len(right) and all(
            _liquid_equal(a, b) for a, b in zip(left, right)
        )
    return left == right


def _liquid_contains(container, value):
    if value is None or isinstance(value, bool):
        return False
    if isinstance(container, str):
        return isinstance(value, str) and value in container
    if isinstance(container, list):
        return any(_liquid_equal(item, value) for item in container)
    return False


def _truthy(value):
    return value is not None and value is not False


# --- 0.10.2 / e89c147: sandbox, truncate, nil propagation, late binding ---
UNSAFE_TEMPLATE = '{{ lipsum.__globals__["os"].getcwd() }}'


@given(payload=st.text(alphabet=ALPHA, max_size=10), value=st.integers(-5, 5))
@SETTINGS
def test_sandboxed_env_overlay(payload, value):
    env = Environment()
    env.globals["tag"] = payload
    tpl = Liquid("{{ tag }}|{{ x }}", from_file=False, env=env, sandboxed=True)
    assert isinstance(tpl.env, SandboxedEnvironment)
    assert type(env) is Environment
    assert tpl.render(x=value) == f"{payload}|{value}"
    bad = Liquid(UNSAFE_TEMPLATE, from_file=False, env=env, sandboxed=True)
    with pytest.raises(SecurityError):
        bad.render()

    env2 = Environment()
    env2.globals["tag"] = payload
    tpl2 = Liquid.from_env(
        "{{ tag }}|{{ x }}", env2, from_file=False, sandboxed=True
    )
    assert isinstance(tpl2.env, SandboxedEnvironment)
    assert type(env2) is Environment
    assert tpl2.render(x=value) == f"{payload}|{value}"
    bad2 = Liquid.from_env(
        UNSAFE_TEMPLATE, env2, from_file=False, sandboxed=True
    )
    with pytest.raises(SecurityError):
        bad2.render()


@given(
    base=st.text(min_size=1, max_size=20),
    n=st.integers(0, 12),
    ellipsis=st.text(max_size=6),
)
@SETTINGS
def test_truncate_clamps_prefix(base, n, ellipsis):
    out = L("{{ x | truncate: n, e }}").render(x=base, n=n, e=ellipsis)
    if n >= len(base):
        expected = base
    else:
        keep = max(0, n - len(ellipsis))
        expected = base[:keep] + ellipsis
    assert out == expected
    if n < len(base):
        assert out.endswith(ellipsis)
        assert len(out) <= max(n, len(ellipsis))


@given(
    xs=st.lists(st.integers(-9, 9), max_size=6),
    idx=st.integers(-10, 10),
    keys=st.lists(
        st.text(alphabet="kab-_é", min_size=1, max_size=3),
        unique=True,
        min_size=1,
        max_size=3,
    ),
    missing=st.text(alphabet="xyz-_é", min_size=1, max_size=4),
    rows=st.lists(st.lists(st.integers(-3, 3), max_size=4), max_size=4),
    rowidx=st.integers(-8, 8),
    target=st.one_of(st.none(), st.integers(-3, 3)),
)
@SETTINGS
def test_get_prop_nil_propagation(
    xs, idx, keys, missing, rows, rowidx, target
):
    def at(seq, index):
        if -len(seq) <= index < len(seq):
            return seq[index]
        return None

    expected_attr = at(xs, idx)
    assert L("{{ xs | attr: i }}").render(xs=xs, i=idx) == (
        "None" if expected_attr is None else str(expected_attr)
    )
    expected_map = [at(row, rowidx) for row in rows]
    assert L("{{ rows | map: i }}").render(rows=rows, i=rowidx) == str(
        expected_map
    )

    # A definitely out-of-range index must resolve to nil, not raise.
    sample_row = rows[0] if rows else []
    missing_idx = len(sample_row) + 1
    assert L("{{ xs | attr: i }}").render(xs=sample_row, i=missing_idx) == (
        "None"
    )
    assert L("{{ rows | map: i }}").render(
        rows=[sample_row], i=missing_idx
    ) == "[None]"

    data = {f"k-{key}": value for value, key in enumerate(keys)}
    present_key = next(iter(data))
    assert L("{{ d | attr: key }}").render(d=data, key=present_key) == "0"
    absent_key = f"missing-{missing}"
    assert L("{{ d | attr: key }}").render(d=data, key=absent_key) == "None"

    obj = SimpleNamespace()
    setattr(obj, present_key, 7)
    assert L("{{ obj | attr: key }}").render(obj=obj, key=present_key) == "7"
    assert L("{{ obj | attr: key }}").render(obj=obj, key=absent_key) == (
        "None"
    )

    matches = [row for row in rows if at(row, rowidx) == target]
    expected_where = str(matches) if matches else ""
    assert L("{{ rows | where: i, t }}").render(
        rows=rows, i=rowidx, t=target
    ) == expected_where


@given(
    obj=st.one_of(
        SCALAR,
        st.lists(st.integers(-3, 3), max_size=2),
        st.dictionaries(
            st.text(alphabet="ab", min_size=1, max_size=2),
            st.integers(-3, 3),
            max_size=2,
        ),
    ),
    count=st.integers(1, 5),
)
@SETTINGS
def test_empty_drop_hash_contract(obj, count):
    drops = [EmptyDrop() for _ in range(count)]
    assert len(set(drops)) == 1
    assert all(hash(drop) == hash(drops[0]) for drop in drops)
    mapping = {drop: "value" for drop in drops}
    assert mapping[EmptyDrop()] == "value"
    assert bool(drops[0]) is False
    assert str(drops[0]) == ""
    assert (drops[0] == obj) is (not bool(obj))
    assert (drops[0] != obj) is bool(obj)


@given(
    names=st.lists(
        st.from_regex(r"[a-z][a-z0-9]{0,5}", fullmatch=True),
        unique=True,
        min_size=1,
        max_size=4,
    ),
    overwrite=st.booleans(),
)
@SETTINGS
def test_filter_manager_update_to_env_stability(names, overwrite):
    manager = FilterManager()
    funcs = {}
    for name in names:
        def filt(value, _name=name):
            return _name
        funcs[name] = filt
        manager.register(name)(filt)

    env = Environment()
    preexisting = {}
    for name in names:
        def env_filt(value, _name=name):
            return f"env:{_name}"
        preexisting[name] = env_filt
        env.filters[name] = env_filt

    ref = env.filters
    manager.update_to_env(env, overwrite=overwrite)
    assert env.filters is ref
    for name in names:
        if overwrite:
            assert env.filters[name] is funcs[name]
        else:
            assert env.filters[name] is preexisting[name]

    missing = "m"
    while missing in names:
        missing += "m"
    only_manager = lambda value: "only-manager"
    manager.register(missing)(only_manager)
    manager.update_to_env(env, overwrite=overwrite)
    assert env.filters is ref
    assert env.filters[missing] is only_manager


LATE_BOUND = ["strip_html", "url_encode", "where", "liquid_map", "map", "sort", "uniq"]


@given(
    body=st.text(alphabet="abc <>/é中", max_size=30),
    marker=st.text(alphabet=ALPHA, min_size=1, max_size=5),
)
@SETTINGS
def test_hot_filters_late_bind_swap_and_alias(body, marker):
    registered = standard.standard_filter_manager.filters
    for name in LATE_BOUND:
        assert getattr(registered[name], "__liquid_late_bind__", None), name
    assert registered["map"] is registered["liquid_map"]
    once = registered["strip_html"]
    standard.standard_filter_manager.late_bind(["strip_html"])
    assert registered["strip_html"] is once

    tpl = L("{{ body | strip_html }}")
    original = standard.strip_html
    expected_original = re.sub(r"<[^>]+>", "", body)
    try:
        assert tpl.render(body=body) == expected_original
        standard.strip_html = lambda text: marker
        assert tpl.render(body=body) == marker
    finally:
        standard.strip_html = original
    assert tpl.render(body=body) == expected_original


# --- 0.10.1 / 9df9403: Shopify Golden Liquid semantics ---
@given(
    a=NO_MAP_VALUE,
    b=NO_MAP_VALUE,
    container=st.one_of(SCALAR, st.lists(NO_MAP_VALUE, max_size=4)),
    value=NO_MAP_VALUE,
    ma=LIQUID_VALUE,
    mb=LIQUID_VALUE,
)
@settings(max_examples=25, deadline=None, database=None)
def test_shopify_value_equality_and_contains(a, b, container, value, ma, mb):
    from liquid.filters.shopify import liquid_equal as shopify_liquid_equal

    tpl = Liquid(
        "{% if a == b %}1{% else %}0{% endif %}"
        "{% if a != b %}1{% else %}0{% endif %}"
        "{% if container contains value %}1{% else %}0{% endif %}"
        "{% if true == 1 %}1{% else %}0{% endif %}"
        "{% if missing == nil %}1{% else %}0{% endif %}",
        from_file=False,
        mode="shopify",
    )
    out = tpl.render(a=a, b=b, container=container, value=value)
    expected = (
        f"{int(_liquid_equal(a, b))}"
        f"{int(not _liquid_equal(a, b))}"
        f"{int(_liquid_contains(container, value))}"
        "01"
    )
    assert out == expected
    assert shopify_liquid_equal(ma, mb) == _liquid_equal(ma, mb)


@given(
    rows=st.lists(
        st.dictionaries(st.sampled_from(["k", "k2", "a-b"]), SCALAR, max_size=3),
        max_size=5,
    ),
    prop=st.sampled_from(["k", "k2", "a-b", "missing"]),
    val=SCALAR,
    sep=st.text(alphabet=",|; ", max_size=2),
    nums=st.lists(st.integers(-9, 9), max_size=6),
)
@SETTINGS
def test_shopify_collection_filter_semantics(rows, prop, val, sep, nums):
    mapped = [row.get(prop) for row in rows]
    expected_join = sep.join("" if v is None else str(v) for v in mapped)
    if val is None:
        where_rows = [r for r in rows if _truthy(r.get(prop))]
        reject_rows = [r for r in rows if not _truthy(r.get(prop))]
    else:
        where_rows = [r for r in rows if _liquid_equal(r.get(prop), val)]
        reject_rows = [r for r in rows if not _liquid_equal(r.get(prop), val)]

    tpl = Liquid(
        "{{ rows | map: prop | join: sep }}|"
        "{{ rows | where: prop, val | join: sep }}|"
        "{{ rows | reject: prop, val | join: sep }}|"
        "{{ nums | sort | join: sep }}|"
        "{{ nums | sort | sort | join: sep }}",
        from_file=False,
        mode="shopify",
    )
    out = tpl.render(rows=rows, prop=prop, val=val, sep=sep, nums=nums)
    expected = "|".join(
        [
            expected_join,
            sep.join(str(r) for r in where_rows),
            sep.join(str(r) for r in reject_rows),
            sep.join(str(n) for n in sorted(nums)),
            sep.join(str(n) for n in sorted(nums)),
        ]
    )
    assert out == expected


@given(
    base=st.one_of(
        st.integers(-100, 100),
        st.floats(
            min_value=-1000,
            max_value=1000,
            width=32,
            allow_nan=False,
            allow_infinity=False,
        ),
    ),
    precision=st.integers(-2, 3),
    divisor=st.one_of(
        st.integers(-9, 9).filter(lambda x: x != 0),
        st.floats(
            min_value=-10,
            max_value=10,
            width=32,
            allow_nan=False,
            allow_infinity=False,
        ).filter(lambda x: abs(x) >= 0.5),
        st.just(True),
    ),
)
@settings(max_examples=40, deadline=None, database=None)
def test_shopify_numeric_filter_semantics(base, precision, divisor):
    places = int(precision)
    rounded = Decimal(str(base)).quantize(
        Decimal(1).scaleb(-places), rounding=ROUND_HALF_UP
    )
    expected_round = int(rounded) if places <= 0 else float(rounded)
    if isinstance(divisor, int) and not isinstance(divisor, bool):
        expected_div = (
            base / divisor if isinstance(base, float) else base // divisor
        )
    else:
        expected_div = base / divisor

    tpl = Liquid(
        "{{ x | round: p }}|{{ nosuchthing | round: p }}|"
        "{{ x | divided_by: d }}",
        from_file=False,
        mode="shopify",
    )
    out = tpl.render(x=base, p=precision, d=divisor)
    assert out == f"{expected_round}|0|{expected_div}"


@given(
    text=st.text(alphabet="ab-_é中 \t\r\n", max_size=12),
    n=st.integers(0, 6),
    ellipsis=st.text(alphabet=".-é", max_size=3),
)
@SETTINGS
def test_shopify_string_filter_semantics(text, n, ellipsis):
    words = text.split()
    length = max(1, n)
    if length >= len(words):
        expected_tw = text
    else:
        expected_tw = " ".join(words[:length]) + ellipsis
    expected_left = text.replace("", "\r").lstrip()
    expected_right = text.replace("", "\r").rstrip()
    tpl = Liquid(
        "{{ s | truncatewords: n, e }}|"
        "{{ s | lstrip }}|{{ s | rstrip }}|"
        "{{ nosuchthing | lstrip }}|{{ nosuchthing | rstrip }}",
        from_file=False,
        mode="shopify",
    )
    out = tpl.render(s=text, n=n, e=ellipsis)
    assert out == (
        f"{expected_tw}|{expected_left}|{expected_right}||"
    )


@given(
    d=st.dictionaries(
        st.text(alphabet="abcXYZ-_é中", min_size=1, max_size=4),
        SCALAR,
        min_size=1,
        max_size=5,
    )
)
@SETTINGS
def test_shopify_hash_iteration(d):
    tpl = Liquid(
        "{% for pair in d %}({{ pair[0] }},{{ pair[1] }});{% endfor %}",
        from_file=False,
        mode="shopify",
    )
    out = tpl.render(d=d)
    expected = "".join(
        f"({key},{'' if val is None else str(val)});"
        for key, val in d.items()
    )
    assert out == expected


# --- 0.8.1/0.8.6: indent modifier ---
@pytest.mark.parametrize("prefix", ["", "  ", "\t"])
@pytest.mark.parametrize("mode", ["standard", "wild", "jekyll", "shopify"])
@settings(max_examples=20, deadline=None, database=None)
@given(
    lines=st.lists(
        st.text(alphabet="ab-_é中", min_size=1, max_size=4),
        min_size=1,
        max_size=3,
    )
)
def test_indent_modifier_multiline(prefix, mode, lines):
    var = "\n".join(lines)
    tpl = f"top\n{prefix}{{{{* var }}}}"
    out = Liquid(tpl, from_file=False, mode=mode).render(var=var)
    expected = "top\n" + prefix + var.replace("\n", "\n" + prefix)
    assert out == expected


# --- 0.8.0 / eabc153: env passed to Liquid ---
@pytest.mark.parametrize(
    "start,end", [("{{", "}}"), ("{$", "$}"), ("<<", ">>"), ("[[", "]]")]
)
@settings(max_examples=25, deadline=None, database=None)
@given(value=st.text(alphabet=ALPHA, min_size=1, max_size=6))
def test_liquid_env_argument_overlay(start, end, value):
    env = Environment(variable_start_string=start, variable_end_string=end)
    env.globals["payload"] = value
    env.filters["envonly"] = lambda v: f"<{v}>"
    tpl = Liquid(
        f"{start} payload {end}|{start} payload | envonly {end}",
        from_file=False,
        env=env,
    )
    assert tpl.render() == f"{value}|<{value}>"
    assert type(env) is Environment
    assert env.from_string(f"{start} payload {end}").render() == value


# --- 0.7.6 / c0e398d: filter-colon parser state reset ---
@given(
    data=st.dictionaries(
        st.from_regex(r"[a-z][a-z0-9_-]{0,3}", fullmatch=True),
        st.one_of(st.integers(-5, 5), st.booleans(), st.text(alphabet="abc_-", max_size=3)),
        min_size=1,
        max_size=3,
    ),
    x=st.text(alphabet=ALPHA, max_size=4),
    fb=st.text(alphabet="abcABC", min_size=1, max_size=4),
)
@SETTINGS
def test_filter_colon_state_reset(data, x, fb):
    literal = repr(data)
    expr_filter = "{{ x | upcase }}"
    expr_literal = "{{ " + literal + " }}"
    expr_colon = "{{ x | default: fb }}"
    combined = f"{expr_filter}|{expr_literal}|{expr_colon}"
    out = L(combined).render(x=x, fb=fb)
    expected = "|".join(
        [
            L(expr_filter).render(x=x),
            L(expr_literal).render(),
            L(expr_colon).render(x=x, fb=fb),
        ]
    )
    assert out == expected


# --- 0.7.5 / 74ab6be: wild `call` filter ---
_CALL_FUNCS = [
    lambda a, b: a + b,
    lambda a, b: a * b,
    lambda a, b: f"{a}:{b}",
]


@given(
    a=st.integers(-20, 20),
    b=st.integers(-20, 20),
    fn_idx=st.integers(0, 2),
)
@SETTINGS
def test_wild_call_filter(a, b, fn_idx):
    fn = _CALL_FUNCS[fn_idx]
    tpl = Liquid(
        "{{ fn | call: a, b }}|{{ zero | call }}",
        from_file=False,
        mode="wild",
    )
    out = tpl.render(fn=fn, zero=lambda: 7, a=a, b=b)
    assert out == f"{fn(a, b)}|7"


# --- 0.7.3 / 9ac12aa: default with None, attr with dicts, wild liquid_map ---
@given(
    x=st.one_of(
        st.none(),
        st.text(alphabet=ALPHA, max_size=4),
        st.integers(-2, 2),
        st.booleans(),
        st.lists(st.integers(-2, 2), max_size=2),
    ),
    fb=st.text(alphabet="abcXYZ-_é", min_size=1, max_size=4),
)
@SETTINGS
def test_default_filter_none(x, fb):
    out = L("{{ x | default: fb }}").render(x=x, fb=fb)
    if x is None or (isinstance(x, str) and x == ""):
        expected = fb
    else:
        expected = str(x)
    assert out == expected
    assert L("{{ x | default: fb }}").render(x=None, fb=fb) == fb


@given(
    prop=st.text(alphabet="ab-_é", min_size=1, max_size=4),
    val=st.one_of(st.integers(-5, 5), st.text(alphabet=ALPHA, max_size=3)),
    present=st.booleans(),
    suffix=st.text(alphabet="xyz", min_size=1, max_size=3),
)
@SETTINGS
def test_attr_filter_dict_equivalence(prop, val, present, suffix):
    key = "a-" + prop
    missing = "z-" + suffix
    data = {key: val} if present else {}
    obj = SimpleNamespace()
    if present:
        setattr(obj, key, val)
    expected = str(val) if present else "None"
    assert L("{{ d | attr: key }}").render(d=data, key=key) == expected
    assert L("{{ obj | attr: key }}").render(obj=obj, key=key) == expected
    assert L("{{ d | attr: key }}").render(d=data, key=missing) == "None"
    assert L("{{ obj | attr: key }}").render(obj=obj, key=missing) == "None"


@given(
    rows=st.lists(
        st.dictionaries(st.sampled_from(["k", "k2", "a-b"]), SCALAR, max_size=3),
        max_size=5,
    ),
    prop=st.sampled_from(["k", "k2", "a-b", "missing"]),
    nums=st.lists(st.integers(-5, 5), max_size=4),
)
@SETTINGS
def test_wild_liquid_map_alias(rows, prop, nums):
    expected = str([row.get(prop) for row in rows])
    out_wild = Liquid("{{ rows | liquid_map: prop }}", from_file=False, mode="wild").render(
        rows=rows, prop=prop
    )
    out_standard = Liquid("{{ rows | map: prop }}", from_file=False, mode="standard").render(
        rows=rows, prop=prop
    )
    assert out_wild == out_standard == expected

    out_builtin = Liquid(
        "{{ floor | map: nums | list }}", from_file=False, mode="wild"
    ).render(nums=nums)
    assert out_builtin == str([math.floor(float(x)) for x in nums])


# --- 0.7.2 / 6c3705f: typecasting filters/globals, jekyll filters ---
@given(
    iv=st.one_of(st.integers(-99, 99), st.from_regex(r"-?\d{1,3}", fullmatch=True)),
    fv=st.one_of(
        st.integers(-50, 50),
        st.from_regex(r"-?\d{1,3}(\.\d{1,2})?", fullmatch=True),
        st.floats(
            min_value=-100,
            max_value=100,
            width=32,
            allow_nan=False,
            allow_infinity=False,
        ),
    ),
    sv=st.one_of(
        st.integers(-9, 9),
        st.text(alphabet=ALPHA, max_size=3),
        st.booleans(),
    ),
    bv=st.one_of(
        st.integers(-5, 5),
        st.text(alphabet=ALPHA, max_size=3),
        st.booleans(),
        st.none(),
    ),
)
@settings(max_examples=40, deadline=None, database=None)
def test_typecasting_filters_and_globals(iv, fv, sv, bv):
    tpl = Liquid(
        "{{ iv | int }}|{{ int(iv) }}|{{ fv | float }}|{{ float(fv) }}|"
        "{{ sv | str }}|{{ str(sv) }}|{{ bv | bool }}|{{ bool(bv) }}",
        from_file=False,
        mode="standard",
    )
    out = tpl.render(iv=iv, fv=fv, sv=sv, bv=bv)
    expected = "|".join(
        [
            str(int(iv)),
            str(int(iv)),
            str(float(fv)),
            str(float(fv)),
            str(str(sv)),
            str(str(sv)),
            str(bool(bv)),
            str(bool(bv)),
        ]
    )
    assert out == expected


@given(
    arr=st.lists(
        st.text(alphabet="ab-_é中", min_size=1, max_size=4), max_size=5
    ),
    connector=st.text(alphabet="abc", min_size=1, max_size=4),
    value=st.recursive(
        SCALAR,
        lambda children: st.one_of(
            st.lists(children, max_size=2),
            st.dictionaries(
                st.text(alphabet="abc-_é", min_size=1, max_size=3),
                children,
                max_size=2,
            ),
        ),
        max_leaves=5,
    ),
)
@settings(max_examples=40, deadline=None, database=None)
def test_jekyll_filter_invariants(arr, connector, value):
    out = Liquid(
        "{{ arr | array_to_sentence_string: conn }}",
        from_file=False,
        mode="jekyll",
    ).render(arr=arr, conn=connector)
    if len(arr) == 0:
        expected = ""
    elif len(arr) == 1:
        expected = arr[0]
    elif len(arr) == 2:
        expected = f"{arr[0]} {connector} {arr[1]}"
    else:
        expected = ", ".join(arr[:-1]) + f", {connector} {arr[-1]}"
    assert out == expected

    encoded = Liquid(
        "{{ value | jsonify }}", from_file=False, mode="jekyll"
    ).render(value=value)
    assert json.loads(encoded) == value


# --- 0.7.1 / 3917729: template paths, date arithmetic, wild globals ---
@settings(max_examples=25, deadline=None, database=None,
    suppress_health_check=[HealthCheck.function_scoped_fixture])
@given(value=st.text(alphabet="abcXYZ-_é中 \n", max_size=15))
def test_template_pathlib_and_absolute(tmp_path, value):
    path = tmp_path / "tpl.liq"
    path.write_text("{{ x }}", encoding="utf-8")
    search_paths = [str(tmp_path), "/"]
    out_path = Liquid(
        path, from_file=True, mode="standard", search_paths=search_paths
    ).render(x=value)
    out_abs = Liquid(
        str(path.resolve()),
        from_file=True,
        mode="standard",
        search_paths=search_paths,
    ).render(x=value)
    assert out_path == out_abs == value


@given(
    ts=st.integers(0, 2_000_000_000),
    k=st.integers(-5000, 5000),
    fmt=st.sampled_from(["%Y", "%Y%m%d"]),
)
@SETTINGS
def test_date_arithmetic(ts, k, fmt):
    base_value = int(datetime.fromtimestamp(ts).strftime(fmt))
    out = L(
        "{{ ts | date: fmt | plus: k }}-{{ ts | date: fmt | minus: k }}"
    ).render(ts=ts, fmt=fmt, k=k)
    assert out == f"{base_value + k}-{base_value - k}"


UNARY_FILTERS = {
    "upcase": str.upper,
    "downcase": str.lower,
    "strip": str.strip,
}


@given(
    s=st.text(alphabet="abcXYZ \t-é中", max_size=10),
    name=st.sampled_from(sorted(UNARY_FILTERS)),
)
@settings(max_examples=40, deadline=None, database=None)
def test_wild_filters_as_globals(s, name):
    expected = UNARY_FILTERS[name](s)
    tpl = Liquid(
        f"{{{{ {name}(s) }}}}|{{{{ s | {name} }}}}",
        from_file=False,
        mode="wild",
        filters_as_globals=True,
    )
    assert tpl.render(s=s) == f"{expected}|{expected}"
    tpl_no_globals = Liquid(
        f"{{{{ s | {name} }}}}",
        from_file=False,
        mode="wild",
        filters_as_globals=False,
    )
    assert tpl_no_globals.render(s=s) == expected


# --- 0.7.0 / 2a2ded5: standard liquid syntax compatibility ---
@given(
    xs=st.lists(st.integers(-5, 5), max_size=5),
    a=st.integers(0, 5),
    b=st.integers(0, 5),
    text=st.text(alphabet="abcXYZ", max_size=6),
    ch=st.text(alphabet="abcXYZ", min_size=1, max_size=1),
)
@SETTINGS
def test_standard_syntax_compatibility(xs, a, b, text, ch):
    tpl = Liquid(
        "{{ xs.size }}|{{ xs | length }}|"
        "{% if text contains ch %}Y{% else %}N{% endif %}|"
        "{% for x in xs %}{{ forloop.index }}{% endfor %}|"
        "{% for i in (a..b) %}{{ i }}{% endfor %}",
        from_file=False,
        mode="standard",
    )
    out = tpl.render(xs=xs, a=a, b=b, text=text, ch=ch)
    expected = "|".join(
        [
            str(len(xs)),
            str(len(xs)),
            "Y" if ch in text else "N",
            "".join(str(i) for i in range(1, len(xs) + 1)),
            "".join(str(i) for i in range(a, b + 1)),
        ]
    )
    assert out == expected


# --- 0.2.0 / 7087f2b: cycle tag ---
@given(
    values=st.lists(st.integers(0, 9), min_size=1, max_size=4),
    n=st.integers(0, 8),
)
@SETTINGS
def test_cycle_tag_sequence(values, n):
    args = ", ".join(str(v) for v in values)
    tpl = Liquid(
        f"{{% for i in (1..{n}) %}}{{% cycle {args} %}}{{% endfor %}}",
        from_file=False,
        mode="standard",
    )
    out = tpl.render()
    expected = "".join(str(values[i % len(values)]) for i in range(n))
    assert out == expected


# --- 0.2.1 / 100097a: nested forloop counters ---
@given(
    outer=st.lists(st.integers(-5, 5), max_size=3),
    inner=st.lists(st.integers(-5, 5), max_size=3),
)
@SETTINGS
def test_nested_forloop_counters(outer, inner):
    tpl = Liquid(
        "{% for a in outer %}{% for b in inner %}{{ forloop.index }}"
        "{% endfor %};{{ forloop.index }}|{% endfor %}",
        from_file=False,
        mode="standard",
    )
    out = tpl.render(outer=outer, inner=inner)
    parts = []
    for outer_idx in range(1, len(outer) + 1):
        parts.append("".join(str(i) for i in range(1, len(inner) + 1)))
        parts.append(f";{outer_idx}|")
    assert out == "".join(parts)


# --- 0.2.2/0.2.3 / a9c04f8, b75060f: unicode templates ---
@given(
    prefix=st.tuples(
        st.sampled_from(["é", "中", "🚀", "ß"]),
        st.text(alphabet=UNICODE_ALPHA, max_size=5),
    ).map("".join),
    suffix=st.text(alphabet=UNICODE_ALPHA, max_size=5),
    val=st.text(alphabet=UNICODE_ALPHA, max_size=5),
)
@SETTINGS
def test_unicode_template_roundtrip(prefix, suffix, val):
    tpl = Liquid(
        f"{prefix}{{{{ x }}}}{suffix}", from_file=False, mode="standard"
    )
    assert tpl.render(x=val) == f"{prefix}{val}{suffix}"


# --- 0.1.0 / fc99b2f: multi-line template syntax ---
@given(a=st.integers(-20, 20), b=st.integers(-20, 20))
@SETTINGS
def test_multiline_template_syntax(a, b):
    tpl = Liquid(
        "{{ a +\n b }}|{% if\n a == b\n%}eq{% else %}ne{% endif %}",
        from_file=False,
        mode="standard",
    )
    out = tpl.render(a=a, b=b)
    expected = f"{a + b}|{'eq' if a == b else 'ne'}"
    assert out == expected


# --- 0.2.0 / c9a5e6d: include and extends ---
@settings(max_examples=20, deadline=None, database=None,
    suppress_health_check=[HealthCheck.function_scoped_fixture])
@given(val=st.text(alphabet="abcXYZ-_é中", max_size=8))
def test_include_extends_render(tmp_path, val):
    (tmp_path / "child.liq").write_text("C:{{ x }}", encoding="utf-8")
    parent = tmp_path / "parent.liq"
    parent.write_text('P{% include "child.liq" %}E', encoding="utf-8")
    (tmp_path / "base.liq").write_text(
        "B{% block body %}base{% endblock %}Z", encoding="utf-8"
    )
    derived = tmp_path / "derived.liq"
    derived.write_text(
        '{% extends "base.liq" %}{% block body %}D:{{ x }}{% endblock %}',
        encoding="utf-8",
    )
    search_paths = [str(tmp_path)]
    inc = Liquid(
        "parent.liq", from_file=True, mode="standard", search_paths=search_paths
    ).render(x=val)
    ext = Liquid(
        "derived.liq", from_file=True, mode="standard", search_paths=search_paths
    ).render(x=val)
    assert inc == f"PC:{val}E"
    assert ext == f"BD:{val}Z"


# --- 0.6.1 / a9b3fc5: re-rendering (extends) idempotence ---
@settings(max_examples=20, deadline=None, database=None,
    suppress_health_check=[HealthCheck.function_scoped_fixture])
@given(
    val=st.text(alphabet="abcXYZ-_é中", max_size=8),
    repeats=st.integers(2, 4),
)
def test_extends_rerender_idempotent(tmp_path, val, repeats):
    (tmp_path / "base.liq").write_text(
        "B{% block body %}base{% endblock %}Z", encoding="utf-8"
    )
    derived = tmp_path / "derived.liq"
    derived.write_text(
        '{% extends "base.liq" %}{% block body %}D:{{ x }}{% endblock %}',
        encoding="utf-8",
    )
    tpl = Liquid(
        "derived.liq",
        from_file=True,
        mode="standard",
        search_paths=[str(tmp_path)],
    )
    outputs = [tpl.render(x=val) for _ in range(repeats)]
    assert len(set(outputs)) == 1
    assert outputs[0] == f"BD:{val}Z"
