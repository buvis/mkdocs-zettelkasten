import datetime as dt
import html
import logging
import re
from pathlib import Path
from zoneinfo import ZoneInfo

import yaml

# module-level: used in function signatures
from mkdocs.structure.files import File, Files

from mkdocs_zettelkasten.plugin.config import ZettelkastenConfig
from mkdocs_zettelkasten.plugin.entities.zettel import (
    Zettel,
    ZettelFormatError,
    ZettelMeta,
)
from mkdocs_zettelkasten.plugin.utils.date_utils import convert_string_to_date
from mkdocs_zettelkasten.plugin.utils.frontmatter import parse_frontmatter
from mkdocs_zettelkasten.plugin.utils.git_utils import GitUtil
from mkdocs_zettelkasten.plugin.utils.patterns import MD_LINK, WIKI_LINK
from mkdocs_zettelkasten.plugin.utils.snippet_utils import truncate_around

logger = logging.getLogger(
    __name__.replace("mkdocs_zettelkasten.plugin.", "mkdocs.plugins.zettelkasten.")
)


class ZettelParser:
    """Converts Markdown files into validated Zettel instances."""

    @staticmethod
    def parse_files(
        files: Files,
        zettel_config: ZettelkastenConfig | None = None,
    ) -> tuple[list[Zettel], list[File]]:
        """
        Returns:
            Tuple of (valid_zettels, invalid_files)
        """
        valid_zettels = []
        invalid_files = []

        for file in files:
            if not file.is_documentation_page():
                continue
            if not file.abs_src_path:
                continue
            try:
                zettel = Zettel(
                    Path(file.abs_src_path),
                    file.src_path,
                    zettel_config=zettel_config,
                )
            except ZettelFormatError:
                invalid_files.append(file)
                logger.debug("Ignoring invalid zettel: %s", file.src_path)
            else:
                valid_zettels.append(zettel)
                logger.debug("Added zettel from %s", file.src_path)

        return valid_zettels, invalid_files

    @staticmethod
    def build_meta(
        abs_src_path: Path,
        src_path: str,
        cfg: ZettelkastenConfig,
    ) -> ZettelMeta:
        header_text, body_text = ZettelParser._read_frontmatter(abs_src_path)

        meta = ZettelParser.parse_yaml(header_text, abs_src_path)
        body_lines = body_text.splitlines()
        links, link_snippets = ZettelParser.extract_links(body_lines)
        alt_title = ZettelParser.find_alt_title(body_lines)

        zettel_id, title = ZettelParser.parse_core_metadata(
            meta, alt_title, abs_src_path, cfg
        )
        last_update_date = ZettelParser.determine_last_update_date(
            meta, zettel_id, abs_src_path, src_path, cfg
        )
        note_type, maturity, source, role, seq_parent = (
            ZettelParser.parse_optional_metadata(meta, cfg, abs_src_path)
        )

        logger.debug(
            "Initialized zettel %s (ID: %s, Title: %s)",
            src_path,
            zettel_id,
            title,
        )

        return ZettelMeta(
            id=zettel_id,
            title=title,
            path=abs_src_path,
            rel_path=src_path,
            body=body_text,
            last_update_date=last_update_date,
            meta=meta,
            links=links,
            link_snippets=link_snippets,
            note_type=note_type,
            maturity=maturity,
            source=source,
            role=role,
            sequence_parent_id=seq_parent,
            **ZettelParser._config_fields(cfg),
        )

    @staticmethod
    def _read_frontmatter(abs_src_path: Path) -> tuple[str, str]:
        try:
            content = abs_src_path.read_text(encoding="utf-8-sig", errors="strict")
        except OSError as err:
            logger.exception("Failed to read file %s", abs_src_path)
            msg = f"File {abs_src_path} read error"
            raise ZettelFormatError(msg) from err

        header_text, body_text, has_opening = parse_frontmatter(content)
        if not header_text:
            if has_opening:
                logger.error("Unclosed YAML header in file: %s", abs_src_path)
                msg = "Unclosed YAML header in file"
            else:
                logger.debug("Skipping non-zettel file: %s", abs_src_path)
                msg = "No frontmatter found"
            raise ZettelFormatError(msg)
        return header_text, body_text

    @staticmethod
    def _config_fields(cfg: ZettelkastenConfig) -> dict:
        return {
            "_id_key": cfg.id_key,
            "_date_key": cfg.date_key,
            "_last_update_key": cfg.last_update_key,
            "_type_key": cfg.type_key,
            "_maturity_key": cfg.maturity_key,
            "_role_key": cfg.role_key,
            "_sequence_key": cfg.sequence_key,
            "_id_format": cfg.id_format,
            "_tz": cfg.timezone,
            "_date_format": cfg.date_format,
        }

    @staticmethod
    def parse_yaml(header: str, path: Path) -> dict:
        try:
            meta = yaml.safe_load(header) or {}
        except (yaml.YAMLError, AttributeError, ValueError) as err:
            # ValueError: PyYAML raises it when constructing an invalid
            # timestamp (e.g. an impossible calendar date) from a scalar.
            logger.exception("Failed to parse YAML in %s", path)
            msg = f"Invalid YAML in {path}"
            raise ZettelFormatError(msg) from err

        if not isinstance(meta, dict):
            logger.error("Invalid YAML structure in %s: not a dictionary", path)
            msg = "Invalid YAML structure"
            raise ZettelFormatError(msg)

        logger.debug("Found metadata keys: %s", list(meta.keys()))
        return meta

    @staticmethod
    def find_alt_title(body: list[str]) -> str:
        for line in body:
            if line.lstrip().startswith("# "):
                return line.strip()[2:]
        return ""

    @staticmethod
    def extract_links(body: list[str]) -> tuple[list[str], dict[str, str]]:
        links: list[str] = []
        link_snippets: dict[str, str] = {}
        wiki_count = 0
        md_count = 0

        for paragraph in ZettelParser.split_paragraphs(body):
            for m in WIKI_LINK.finditer(paragraph):
                url = m.group("url")
                links.append(url)
                wiki_count += 1
                if url not in link_snippets:
                    link_snippets[url] = ZettelParser.make_snippet(paragraph, m)

            for m in MD_LINK.finditer(paragraph):
                url = m.group("url")
                links.append(url)
                md_count += 1
                if url not in link_snippets:
                    link_snippets[url] = ZettelParser.make_snippet(paragraph, m)

        logger.debug(
            "Extracted %d wiki links and %d markdown links",
            wiki_count,
            md_count,
        )
        return links, link_snippets

    @staticmethod
    def split_paragraphs(body: list[str]) -> list[str]:
        """Split body lines into paragraph strings, joined by spaces.

        Space-joining collapses lines for snippet/link-context matching.
        See also: UnlinkedMentionService._split_paragraphs (newline-joined,
        preserves structure for regex search).
        """
        paragraphs: list[str] = []
        current: list[str] = []
        for line in body:
            if line.strip() == "":
                if current:
                    paragraphs.append(" ".join(current))
                    current = []
            else:
                current.append(line.strip())
        if current:
            paragraphs.append(" ".join(current))
        return paragraphs

    @staticmethod
    def make_snippet(paragraph: str, match: re.Match) -> str:
        link_text = match.group("title") or match.group("url")

        def _strip_links(text: str) -> str:
            text = WIKI_LINK.sub(lambda m: m.group("title") or m.group("url"), text)
            return MD_LINK.sub(lambda m: m.group("title"), text)

        prefix = html.escape(_strip_links(paragraph[: match.start()]))
        escaped_link = html.escape(link_text)
        suffix = html.escape(_strip_links(paragraph[match.end() :]))
        marked = f"<mark>{escaped_link}</mark>"
        clean = prefix + marked + suffix
        return truncate_around(clean, len(prefix), len(marked))

    @staticmethod
    def parse_core_metadata(
        meta: dict,
        alt_title: str,
        path: Path,
        cfg: ZettelkastenConfig,
    ) -> tuple[int, str]:
        raw_id = meta.get(cfg.id_key)
        if not raw_id:
            logger.error("Missing required ID in zettel: %s", path)
            msg = "Missing zettel ID"
            raise ZettelFormatError(msg)

        try:
            zettel_id = int(raw_id)
        except (ValueError, TypeError) as err:
            logger.error("ID %r is not a valid integer in %s", raw_id, path)
            msg = f"ID {raw_id!r} is not a valid integer"
            raise ZettelFormatError(msg) from err

        if not re.fullmatch(cfg.id_format, str(raw_id)):
            logger.error(
                "ID %r does not match format %s in %s",
                raw_id,
                cfg.id_format,
                path,
            )
            msg = f"ID {raw_id!r} does not match format {cfg.id_format}"
            raise ZettelFormatError(msg)

        raw_title = meta.get("title")
        if raw_title is not None and not isinstance(raw_title, str):
            logger.error("Title %r is not a string in %s", raw_title, path)
            msg = f"Title {raw_title!r} is not a string"
            raise ZettelFormatError(msg)

        if raw_title:
            title = raw_title
        elif alt_title:
            title = alt_title
        else:
            title = ZettelParser.generate_filename_title(path, cfg.id_format)

        return zettel_id, title

    @staticmethod
    def parse_optional_metadata(
        meta: dict,
        cfg: ZettelkastenConfig,
        path: Path,
    ) -> tuple[str | None, str | None, str | None, str | None, int | None]:
        raw_type = meta.get(cfg.type_key)
        note_type = str(raw_type) if raw_type is not None else None
        raw_maturity = meta.get(cfg.maturity_key)
        maturity = str(raw_maturity) if raw_maturity is not None else None
        raw_source = meta.get("source")
        source = str(raw_source) if raw_source is not None else None
        raw_role = meta.get(cfg.role_key)
        role = str(raw_role) if raw_role is not None else None
        raw_seq = meta.get(cfg.sequence_key)
        if raw_seq is None:
            seq_parent = None
        else:
            try:
                seq_parent = int(raw_seq)
            except (ValueError, TypeError, OverflowError) as err:
                logger.error("Sequence %r is not a valid integer in %s", raw_seq, path)
                msg = f"Sequence {raw_seq!r} is not a valid integer"
                raise ZettelFormatError(msg) from err
        return note_type, maturity, source, role, seq_parent

    @staticmethod
    def generate_filename_title(path: Path, id_format: str) -> str:
        stem = path.stem
        id_prefix = id_format.lstrip("^").rstrip("$")
        clean_stem = re.sub(id_prefix, "", stem)
        return clean_stem.replace("_", " ").replace("-", " ").strip().capitalize()

    @staticmethod
    def determine_last_update_date(
        meta: dict,
        zettel_id: int,
        path: Path,
        rel_path: str,
        cfg: ZettelkastenConfig,
    ) -> str:
        candidate_date = ZettelParser.get_initial_candidate_date(meta, zettel_id, cfg)
        revision_date = ZettelParser.get_revision_date(path, cfg.timezone)

        if cfg.last_update_key in meta:
            final_date = candidate_date
        else:
            final_date = max(candidate_date, revision_date, key=lambda d: d.timestamp())
            logger.debug(
                "Using later date between metadata (%s) and modification (%s) for %s",
                candidate_date.strftime("%Y-%m-%d"),
                revision_date.strftime("%Y-%m-%d"),
                rel_path,
            )

        return final_date.strftime(cfg.date_format)

    @staticmethod
    def get_initial_candidate_date(
        meta: dict,
        zettel_id: int,
        cfg: ZettelkastenConfig,
    ) -> dt.datetime:
        for key in [cfg.last_update_key, cfg.date_key]:
            if date := convert_string_to_date(meta.get(key, ""), tz=cfg.timezone):
                return date

        id_date = convert_string_to_date(str(zettel_id), tz=cfg.timezone)
        if id_date:
            return id_date

        return dt.datetime.now(tz=cfg.timezone)

    @staticmethod
    def get_revision_date(path: Path, tz: ZoneInfo) -> dt.datetime:
        if GitUtil.is_tracked(str(path)):
            git_date = GitUtil.get_revision_date_for_file(str(path))
            if git_date is not None:
                return git_date

        return ZettelParser.get_mtime(path, tz)

    @staticmethod
    def get_mtime(path: Path, tz: ZoneInfo) -> dt.datetime:
        st_mtime = path.stat().st_mtime
        return dt.datetime.fromtimestamp(st_mtime, tz=tz)
