"""Provides filter manager"""
from typing import TYPE_CHECKING, Callable, Dict, Sequence, Union, Optional

if TYPE_CHECKING:
    from jinja2 import Environment


class FilterManager:
    """A manager for filters

    Attributes:
        filters: a mapping of filter names to filters
    """

    __slots__ = ("filters",)

    def __init__(self) -> None:
        """Constructor"""
        self.filters: Dict[str, Callable] = {}

    def register(
        self, name_or_filter: Optional[Union[str, Sequence[str], Callable]] = None
    ) -> Callable:
        """Register a filter

        This can be used as a decorator

        Examples:
            >>> @filter_manager.register
            >>> def add(a, b):
            >>>   return a+b
            >>> # register it with an alias:
            >>> @filter_manager.register('addfunc')
            >>> def add(a, b):
            >>>   return a+b

        Args:
            name_or_filter: The filter to register
                if name is given, will be treated as alias

        Returns:
            The registered function or the decorator
        """

        def decorator(filterfunc: Callable) -> Callable:
            name = filterfunc.__name__
            name = [name]  # type: ignore

            if name_or_filter and name_or_filter is not filterfunc:
                names = name_or_filter
                if isinstance(names, str):
                    names = (
                        nam.strip() for nam in names.split(",")
                    )  # type: ignore
                name = names  # type: ignore
            for nam in name:  # type: ignore
                self.filters[nam] = filterfunc

            return filterfunc

        if callable(name_or_filter):
            return decorator(name_or_filter)

        return decorator

    def late_bind(self, names: Sequence[str]) -> None:
        """Replace the named filters with late-binding wrappers.

        Use this for filters that are hot enough to be worth a native port:
        the wrapper resolves the module attribute on every call, so replacing
        `<module>.<name>` with a native implementation takes effect without
        re-registering anything.

        Args:
            names: The registered filter names to late-bind.
        """
        from .late_bind import late_bind

        # Aliases ("map" and "liquid_map") point at one function. Wrap once per
        # underlying function so the aliases keep sharing a single wrapper.
        wrapped = {}
        for name in names:
            filt = self.filters.get(name)
            if filt is None or getattr(filt, "__liquid_late_bind__", None):
                continue
            if id(filt) not in wrapped:
                wrapped[id(filt)] = late_bind(filt)
            self.filters[name] = wrapped[id(filt)]

    def update_to_env(
        self, env: "Environment", overwrite: bool = True
    ) -> None:
        """Update the filters to environment

        Args:
            env: The environment to update these filters to
            overwrite: Whether overwrite existing filters in the env?
        """
        if overwrite:
            env.filters.update(self.filters)
            return

        # Only the filters this manager defines and the environment lacks are
        # added; nothing is copied, so a repeated call is a no-op.
        for name, filt in self.filters.items():
            env.filters.setdefault(name, filt)
