"""Provides a base extension class"""
import re
from base64 import b64encode
from functools import lru_cache
from typing import TYPE_CHECKING, Tuple

from jinja2 import nodes
from jinja2.ext import Extension

if TYPE_CHECKING:
    from jinja2.parser import Parser


re_e = re.escape
re_c = lambda rex: re.compile(rex, re.DOTALL | re.MULTILINE)

# A unique id to encode the start strings
ENCODING_ID = id(Extension)


@lru_cache(maxsize=64)
def _preprocess_regexes(
    variable_start: str,
    variable_end: str,
    block_start: str,
    block_end: str,
    comment_start: str,
    raw_tags: Tuple[str, ...],
) -> tuple:
    """Compile the regexes used by preprocess(), cached per environment setup.

    They only depend on the (customizable) delimiters and the raw tags, so
    compiling them on every template compilation is repeated pure work.
    """
    variable_start_re = re_e(variable_start)
    variable_end_re = re_e(variable_end)
    indent_re = re_c(
        fr"^([ \t]*){variable_start_re}\*"
        "(.*?)"
        fr"(\-{variable_end_re}|\+{variable_end_re}|{variable_end_re})"
    )
    block_start_re = re_e(block_start)
    block_end_re = re_e(block_end)
    comment_start_re = re_e(comment_start)
    to_encode = re_c(
        f"({block_start_re}|{variable_start_re}|{comment_start_re})"
    )
    tag_res = tuple(
        (
            raw_tag,
            re_c(
                # {% comment "//"
                fr"({block_start_re}(?:\-|\+|)\s*{raw_tag}\s*.*?"
                # %}
                fr"(?:\-{block_end_re}|\+{block_end_re}|{block_end_re}))"
                # ...
                fr"(.*?)"
                # {% endcomment
                fr"({block_start_re}(?:\-|\+|)\s*end{raw_tag}\s*"
                fr"(?:\-{block_end_re}|\+{block_end_re}|{block_end_re}))"
            ),
        )
        for raw_tag in raw_tags
    )
    return indent_re, to_encode, tag_res


class LiquidExtension(Extension):
    """A base extension class for extensions in this package to extend"""

    def __init_subclass__(cls) -> None:
        """Initalize the tags and raw_tags using tag manager"""
        cls.tags = cls.tag_manager.names  # type: ignore
        cls.raw_tags = cls.tag_manager.names_raw  # type: ignore

    def preprocess(  # type: ignore
        self,
        source: str,
        name: str,
        filename: str,
    ) -> str:
        """Try to keep the tag body raw by encode the variable/comment/block
        start strings ('{{', '{#', '{%') so that the body won't be tokenized
        by jinjia.
        """
        env = self.environment
        raw_tags = tuple(self.__class__.raw_tags)
        indent_re, to_encode, tag_res = _preprocess_regexes(
            env.variable_start_string,
            env.variable_end_string,
            env.block_start_string,
            env.block_end_string,
            env.comment_start_string,
            raw_tags,
        )
        # Turn
        # "  {{* ... }}" to
        # "  {{* ... | indent(2) }}"
        # to keep the indent for multiline variables
        source = indent_re.sub(
            lambda m: (
                f"{m.group(1)}{env.variable_start_string}"
                f"{m.group(2)} | indent({m.group(1)!r}){m.group(3)}"
            ),
            source,
        )

        if not raw_tags:  # pragma: no cover
            return super().preprocess(source, name, filename=filename)

        def encode_raw(matched):
            content = to_encode.sub(
                lambda m: (
                    f"$${ENCODING_ID}$"
                    f"{b64encode(m.group(1).encode()).decode()}$$"
                ),
                matched.group(2),
            )
            return f"{matched.group(1)}{content}{matched.group(3)}"

        for _raw_tag, tag_re in tag_res:
            source = tag_re.sub(encode_raw, source)
        return source

    def parse(self, parser: "Parser") -> nodes.Node:
        """Let tag manager to parse the tags that are being listened to"""
        token = next(parser.stream)
        return self.__class__.tag_manager.parse(  # type: ignore
            self.environment, token, parser
        )
