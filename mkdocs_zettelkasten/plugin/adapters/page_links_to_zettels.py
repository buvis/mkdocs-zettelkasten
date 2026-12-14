from __future__ import annotations

from typing import TYPE_CHECKING

if TYPE_CHECKING:
    from collections.abc import Callable
    from re import Match

    from mkdocs.config.defaults import MkDocsConfig
    from mkdocs.structure.files import Files
    from mkdocs.structure.pages import Page

    from mkdocs_zettelkasten.plugin.entities.zettel import Zettel

import logging

from mkdocs.utils import get_relative_url

from mkdocs_zettelkasten.plugin.utils.patterns import (
    MD_LINK,
    WIKI_LINK,
    process_outside_code_blocks,
)

logger = logging.getLogger(
    __name__.replace("mkdocs_zettelkasten.plugin.", "mkdocs.plugins.zettelkasten.")
)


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
        url = m.groupdict().get("url", "")
        raw_title = m.groupdict().get("title")
        has_explicit_label = bool(raw_title)
        title = raw_title or url

        url_path, _, fragment = url.partition("#")
        if not url_path:
            # Pure same-page anchor ([Jump](#section)): no file to resolve, and MkDocs's
            # own treeprocessor already handles a same-page #fragment href untouched.
            return f"[{title}]({url})"

        for f in files:
            url_with_suffix = (
                url_path + file_suffix
                if not url_path.endswith(file_suffix)
                else url_path
            )

            if url_with_suffix in f.src_path:
                if f.page and not has_explicit_label:
                    target_zettel = zettel_lookup(url_with_suffix)
                    title = target_zettel.title if target_zettel else url
                site_url = config["site_url"]
                if site_url:
                    new_url = site_url.rstrip("/") + "/" + f.url
                else:
                    # Source-relative link: MkDocs's treeprocessor resolves it to
                    # the target's final File.url (strict-build safe).
                    new_url = get_relative_url(f.src_uri, page.file.src_uri)
                if fragment:
                    new_url = f"{new_url}#{fragment}"
                logger.debug(
                    "Transformed link %s to [%s](%s) in %s",
                    m.group(),
                    title,
                    new_url,
                    page.file.src_path,
                )

                return f"[{title}]({new_url})"

        return f"[{title}]({url})"

    def _process(text: str) -> str:
        text = WIKI_LINK.sub(process_match, text)
        return MD_LINK.sub(process_match, text)

    return process_outside_code_blocks(markdown, _process)
