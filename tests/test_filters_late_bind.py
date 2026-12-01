"""Tests for late-binding hot filters."""
import pytest

from liquid import Liquid
import liquid.filters.standard as standard
from liquid.filters.late_bind import late_bind


@pytest.fixture
def standard_mode(set_default_standard):
    return set_default_standard


LATE_BOUND = ["strip_html", "url_encode", "where", "liquid_map", "sort", "uniq"]


def test_hot_filters_are_late_bound():
    registered = standard.standard_filter_manager.filters
    for name in LATE_BOUND:
        assert getattr(registered[name], "__liquid_late_bind__", None), name


def test_builtin_filters_stay_by_reference():
    registered = standard.standard_filter_manager.filters
    # These have no module attribute pointing back at them, so they must not
    # be wrapped.
    assert registered["size"] is len
    assert registered["int"] is int
    assert not getattr(registered["size"], "__liquid_late_bind__", None)


def test_module_swap_reaches_the_template(standard_mode):
    """Replacing the module attribute is what a native port does."""
    liq = Liquid("{{ body | strip_html }}", from_file=False, mode="standard")
    body = "<b>hello</b> world"
    assert liq.render(body=body) == "hello world"

    original = standard.strip_html
    standard.strip_html = lambda text: "SWAPPED"
    try:
        assert liq.render(body=body) == "SWAPPED"
    finally:
        standard.strip_html = original
    assert liq.render(body=body) == "hello world"


def test_map_alias_is_late_bound_too(standard_mode):
    """`map` and `liquid_map` are aliases of one function."""
    registered = standard.standard_filter_manager.filters
    assert registered["liquid_map"] is registered["map"]
    assert getattr(registered["map"], "__liquid_late_bind__", None)


def test_late_bind_rejects_non_module_function():
    with pytest.raises(ValueError):
        late_bind(len)


def test_late_bind_is_idempotent():
    registered = standard.standard_filter_manager.filters
    once = registered["strip_html"]
    standard.standard_filter_manager.late_bind(["strip_html"])
    assert registered["strip_html"] is once


def test_late_bind_preserves_metadata():
    """The wrapper carries the name and doc of the function it wrapped.

    Asserted on a purpose-built function rather than the registered one: a
    native port legitimately replaces the module attribute and has no
    docstring of its own.
    """
    def sample(base):
        """Sample filter."""
        return base

    sample.__module__ = standard.__name__
    sample.__qualname__ = "sample"
    setattr(standard, "sample", sample)
    try:
        wrapped = late_bind(sample)
        assert wrapped.__name__ == "sample"
        assert wrapped.__doc__ == "Sample filter."
        assert wrapped.__liquid_late_bind__ == standard.__name__
    finally:
        delattr(standard, "sample")


def test_late_bind_rejects_unloaded_module():
    """A liquid.* module that is not in sys.modules cannot be resolved."""
    import sys as _sys

    def ghost(base):
        return base

    ghost.__module__ = "liquid.filters.not_imported_yet"
    ghost.__qualname__ = "ghost"
    _sys.modules.pop("liquid.filters.not_imported_yet", None)
    with pytest.raises(ValueError, match="is not loaded"):
        late_bind(ghost)


def test_late_bind_rejects_name_not_holding_the_function():
    """The module must hold this exact object under its __name__."""
    def impostor(base):
        return base

    impostor.__module__ = standard.__name__
    impostor.__qualname__ = "impostor"
    # standard.strip_html exists but is a different object.
    impostor.__name__ = "strip_html"
    with pytest.raises(ValueError, match="does not hold this function"):
        late_bind(impostor)
