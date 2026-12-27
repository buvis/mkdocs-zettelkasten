import html
import re
from collections.abc import Callable

WIKI_LINK = re.compile(
    r"\[\[(?P<url>[^\]|]+)(?:\|(?P<title>[^\]]+))?\]\]", re.MULTILINE
)
MD_LINK = re.compile(r"(?<!!)\[(?P<title>.*?)\]\((?P<url>.*?)\)", re.MULTILINE)
EMBED_LINK = re.compile(
    r"!\[\[(?P<url>[^\]#|]+)(?:#(?P<section>[^\]|]+))?(?:\|(?P<title>[^\]]+))?\]\]",
    re.MULTILINE,
)

_CODE_FENCE = re.compile(r"```", re.DOTALL)
_CODE_SPAN = re.compile(r"`([^`]+)`")


def process_outside_code_blocks(markdown: str, processor: Callable[[str], str]) -> str:
    """Apply *processor* only to text outside fenced code blocks."""
    parts = _CODE_FENCE.split(markdown)
    for i in range(0, len(parts), 2):
        parts[i] = processor(parts[i])
    return "```".join(parts)


def escape_html_in_title(title: str) -> str:
    """Return *title* as Markdown that shows HTML in it as text.

    Code spans become <code> elements. Backticks cannot protect a "<" here: a stray one
    in the text around the title can pair with them and end the code span early.
    """
    if "<" not in title:
        return title
    parts = _CODE_SPAN.split(title)
    parts[::2] = [p.replace("<", "&lt;").replace("`", "&#96;") for p in parts[::2]]
    parts[1::2] = [f"<code>{html.escape(p, quote=False)}</code>" for p in parts[1::2]]
    return "".join(parts)
