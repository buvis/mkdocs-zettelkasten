from __future__ import annotations

from typing import TYPE_CHECKING

if TYPE_CHECKING:
    from collections.abc import Callable
    from re import Match

    from mkdocs.config.defaults import MkDocsConfig
    from mkdocs.structure.files import File, Files
    from mkdocs.structure.pages import Page

    from mkdocs_zettelkasten.plugin.entities.zettel import Zettel

import logging
from urllib.parse import quote

from mkdocs.utils import get_relative_url

from mkdocs_zettelkasten.plugin.utils.patterns import (
    MD_LINK,
    WIKI_LINK,
    escape_html_in_title,
    process_outside_code_blocks,
)

logger = logging.getLogger(
    __name__.replace("mkdocs_zettelkasten.plugin.", "mkdocs.plugins.zettelkasten.")
)


def _title_for_match(
    f: File,
    *,
    has_explicit_label: bool,
    title: str,
    url: str,
    zettel_lookup: Callable[[str], Zettel | None],
    url_with_suffix: str,
) -> str:
    if f.page and not has_explicit_label:
        target_zettel = zettel_lookup(url_with_suffix)
        return escape_html_in_title(target_zettel.info.title) if target_zettel else url
    return title


def _target_url(f: File, page: Page, config: MkDocsConfig, fragment: str) -> str:
    site_url = config["site_url"]
    if site_url:
        new_url = site_url.rstrip("/") + "/" + f.url
    else:
        # Source-relative link: MkDocs's treeprocessor resolves it to
        # the target's final File.url (strict-build safe). Percent-encode
        # so a literal "?" in the source path isn't read as a query string.
        new_url = quote(get_relative_url(f.src_uri, page.file.src_uri), safe="/")
    if fragment:
        new_url = f"{new_url}#{fragment}"
    return new_url


def _resolve_match(
    m: Match,
    page: Page,
    config: MkDocsConfig,
    files: Files,
    zettel_lookup: Callable[[str], Zettel | None],
    file_suffix: str,
) -> str:
    url = m.groupdict().get("url", "")
    raw_title = m.groupdict().get("title")
    title = raw_title or url

    url_path, _, fragment = url.partition("#")
    if not url_path:
        # Pure same-page anchor ([Jump](#section)): no file to resolve, and MkDocs's
        # own treeprocessor already handles a same-page #fragment href untouched.
        return f"[{title}]({url})"

    url_with_suffix = (
        url_path + file_suffix if not url_path.endswith(file_suffix) else url_path
    )
    # A wiki alias is always the author's choice. A Markdown link must have a label, so
    # one that only repeats the target ([note](note.md)) stands for the zettel title.
    has_explicit_label = bool(raw_title) and (
        m.re is WIKI_LINK
        or url_with_suffix not in (raw_title, f"{raw_title}{file_suffix}")
    )

    for f in files:
        if url_with_suffix in f.src_path:
            title = _title_for_match(
                f,
                has_explicit_label=has_explicit_label,
                title=title,
                url=url,
                zettel_lookup=zettel_lookup,
                url_with_suffix=url_with_suffix,
            )
            new_url = _target_url(f, page, config, fragment)
            logger.debug(
                "Transformed link %s to [%s](%s) in %s",
                m.group(),
                title,
                new_url,
                page.file.src_path,
            )

            return f"[{title}]({new_url})"

    return f"[{title}]({url})"


def adapt_page_links_to_zettels(
    markdown: str,
    page: Page,
    config: MkDocsConfig,
    files: Files,
    zettel_lookup: Callable[[str], Zettel | None],
    file_suffix: str = ".md",
) -> str:
    """Adapt links in the markdown to point to zettels."""

    def process_match(m: Match) -> str:
        return _resolve_match(m, page, config, files, zettel_lookup, file_suffix)

    def _process(text: str) -> str:
        # Resolve each link once. A resolved wiki link is itself a Markdown link, and a
        # second pass could replace its alias with the zettel title.
        parts: list[str] = []
        pos = 0
        for m in WIKI_LINK.finditer(text):
            parts.append(MD_LINK.sub(process_match, text[pos : m.start()]))
            parts.append(process_match(m))
            pos = m.end()
        parts.append(MD_LINK.sub(process_match, text[pos:]))
        return "".join(parts)

    return process_outside_code_blocks(markdown, _process)
