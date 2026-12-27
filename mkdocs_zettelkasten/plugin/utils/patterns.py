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
# Math, a pair of backslashes, a character that starts or ends a link, an attribute list
# or a code span (after the backslash that escapes it), or a backslash at the end.
_MARKUP = re.compile(r"\\\(.+?\\\)|\$[^$]+\$|\\\\|\\?([\[\]{`])|\\\Z")
_ENTITIES = str.maketrans({char: f"&#{ord(char)};" for char in "[]{`"})


def process_outside_code_blocks(markdown: str, processor: Callable[[str], str]) -> str:
    """Apply *processor* only to text outside fenced code blocks."""
    parts = _CODE_FENCE.split(markdown)
    for i in range(0, len(parts), 2):
        parts[i] = processor(parts[i])
    return "```".join(parts)


def escape_title(title: str) -> str:
    """Return *title* as Markdown that shows its HTML, links and attributes as text.

    Emphasis, math and escaped characters keep their meaning. Code spans become <code>
    elements. Backticks cannot protect a "<" here: a stray one in the text around the
    title can pair with them and end the code span early.
    """
    if not re.search(r"[<\[\]{\\]", title):
        return title
    parts = _CODE_SPAN.split(title)
    parts[::2] = [_escape_text(part) for part in parts[::2]]
    parts[1::2] = [f"<code>{_escape_code(part)}</code>" for part in parts[1::2]]
    return "".join(parts)


def _escape_text(text: str) -> str:
    def replace(m: re.Match[str]) -> str:
        found = m[1] or m[0]
        return "&#92;" if found == "\\" else found.translate(_ENTITIES)

    return _MARKUP.sub(replace, text.replace("<", "&lt;"))


def _escape_code(code: str) -> str:
    # Markdown reads the text of a <code> element, so no punctuation can stay.
    return re.sub(
        r"[^\w\s&;]|_", lambda m: f"&#{ord(m[0])};", html.escape(code, quote=False)
    )
