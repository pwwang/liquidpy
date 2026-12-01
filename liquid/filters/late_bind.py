"""Late-binding wrappers for hot filters.

A registered filter is stored as a function object, so replacing the module
attribute never reaches the reference Jinja calls. A late-binding wrapper
resolves the implementation in its module at call time instead, which lets a
native (Rust) port be dropped in by replacing `<module>.<name>`.

Only filters the library defines itself can be late-bound; builtins and C
methods (`len`, `str.lower`, `list.__add__`) stay registered by reference.
"""
import sys


def late_bind(fn):
    """Wrap `fn` so its module attribute is resolved on every call."""
    modname = getattr(fn, "__module__", None)
    if not modname or not modname.startswith("liquid."):
        raise ValueError(
            f"cannot late-bind {getattr(fn, '__qualname__', fn)!s}: "
            "only functions defined in a liquid module can be late-bound"
        )
    module = sys.modules.get(modname)
    if module is None:
        raise ValueError(
            f"cannot late-bind {fn.__qualname__}: module {modname} is not loaded"
        )
    if getattr(module, fn.__name__, None) is not fn:
        raise ValueError(
            f"cannot late-bind {fn.__qualname__}: "
            f"{fn.__module__}.{fn.__name__} does not hold this function"
        )

    name = fn.__name__

    def wrapper(*args, **kwargs):
        # sys.modules lookup on each call: replacing <module>.<name> (which is
        # what a native port does) is then visible to every template.
        return getattr(sys.modules[modname], name)(*args, **kwargs)

    wrapper.__name__ = name
    wrapper.__qualname__ = fn.__qualname__
    wrapper.__doc__ = fn.__doc__
    wrapper.__liquid_late_bind__ = modname
    return wrapper
