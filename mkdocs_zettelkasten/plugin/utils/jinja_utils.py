from __future__ import annotations

import logging
from pathlib import Path

import jinja2
from markupsafe import Markup

from mkdocs_zettelkasten.plugin.utils.patterns import escape_title

logger = logging.getLogger(
    __name__.replace("mkdocs_zettelkasten.plugin.", "mkdocs.plugins.zettelkasten.")
)


def create_jinja_environment(template_path: Path | None = None) -> jinja2.Environment:
    """
    Create a Jinja2 environment for template rendering.

    The templates write Markdown, so autoescape alone does not stop text from becoming a
    link. Use |md_text for text from a note and |urlencode for the path in a link.
    """
    if template_path:
        folder = template_path.parent
    else:
        folder = Path(__file__).parent.parent / "templates"
        logger.debug("Falling back to default templates directory: %s", folder)

    env = jinja2.Environment(
        loader=jinja2.FileSystemLoader(str(folder)),
        autoescape=True,
    )
    # escape_title replaces every "<", so its result is safe to mark.
    env.filters["md_text"] = lambda text: Markup(escape_title(str(text)))  # noqa: S704
    return env
