import logging
import os
from typing import TYPE_CHECKING, cast
from unittest.mock import MagicMock, patch
from zoneinfo import ZoneInfo

import pytest
from mkdocs.exceptions import PluginError
from mkdocs.structure.files import File, Files, InclusionLevel

from mkdocs_zettelkasten.plugin.plugin import ZettelkastenPlugin
from mkdocs_zettelkasten.plugin.services.link_resolver import LinkMap

if TYPE_CHECKING:
    from mkdocs.config.defaults import MkDocsConfig

_EMPTY_LINK_MAP = LinkMap(resolved={}, broken=[])


class TestZettelkastenPlugin:
    def _make_plugin(self) -> ZettelkastenPlugin:
        plugin = ZettelkastenPlugin()
        plugin.config = {
            "log_level": "WARNING",
            "log_format": "%(message)s",
            "id_key": "id",
            "date_key": "date",
            "last_update_key": "last_update",
            "tags_key": "tags",
            "type_key": "type",
            "maturity_key": "maturity",
            "role_key": "role",
            "sequence_key": "sequence",
            "id_format": r"^\d{14}$",
            "timezone": "",
            "validation_enabled": True,
            "editor_enabled": False,
            "editor_repo": "",
            "editor_branch": "main",
            "editor_docs_prefix": "docs",
            "date_format": "%Y-%m-%d",
            "icon_references": "fa fa-book",
            "icon_backlinks": "fa fa-link",
            "file_suffix": ".md",
            "graph_enabled": False,
            "preview_enabled": False,
            "suggestions_enabled": False,
            "workflow_enabled": False,
            "transclusion_strip_heading": True,
            "minify_js": True,
            "fleeting_stale_days": 7,
            "review_stale_days": 30,
            "max_suggestions": 5,
            "suggestion_confidence_threshold": 0.3,
            "max_excerpt_length": 200,
            "max_embed_depth": 5,
            "min_mention_title_length": 3,
        }
        return plugin

    def test_init_creates_services(self) -> None:
        plugin = ZettelkastenPlugin()
        assert plugin.tags_service is not None
        assert plugin.zettel_service is not None
        assert plugin.page_transformer is not None
        assert len(plugin._features) == 9

    def test_init_creates_logger(self) -> None:
        plugin = ZettelkastenPlugin()
        assert plugin.logger is not None
        assert plugin.logger.name == "mkdocs.plugins.zettelkasten"

    def test_init_has_null_handler(self) -> None:
        plugin = ZettelkastenPlugin()
        has_null = any(
            isinstance(h, logging.NullHandler) for h in plugin.logger.handlers
        )
        assert has_null

    def test_on_config_sets_log_level(self) -> None:
        plugin = self._make_plugin()
        config = MagicMock()

        with (
            patch.object(plugin.tags_service, "configure"),
        ):
            plugin.on_config(config)

        assert plugin.logger.level == logging.WARNING

    def test_resolve_timezone_error_still_logs_through_reordered_on_config(
        self,
    ) -> None:
        plugin = self._make_plugin()
        plugin.config["timezone"] = "Not/A_Real_Zone"
        config = MagicMock()

        # Strip every non-Null handler so the only StreamHandler the test can
        # see is the one on_config attaches itself. If `_resolve_timezone()`
        # ran before that attachment (the pre-fix order), the handler
        # snapshot taken from inside `_resolve_timezone()` would show no
        # non-Null handler, since on_config would not have attached one yet.
        for h in list(plugin.logger.handlers):
            if not isinstance(h, logging.NullHandler):
                plugin.logger.removeHandler(h)

        handlers_at_resolve: list[logging.Handler] = []
        original_resolve = plugin._resolve_timezone

        def recording_resolve() -> ZoneInfo:
            handlers_at_resolve.extend(plugin.logger.handlers)
            return original_resolve()

        with (
            patch.object(plugin.tags_service, "configure"),
            patch.object(plugin, "_resolve_timezone", side_effect=recording_resolve),
        ):
            plugin.on_config(config)

        assert any(
            isinstance(h, logging.StreamHandler)
            and not isinstance(h, logging.NullHandler)
            for h in handlers_at_resolve
        )

    def test_on_config_raises_plugin_error_for_missing_dependency(self) -> None:
        def feature(name: str, depends_on: tuple[str, ...], enabled: bool) -> MagicMock:
            f = MagicMock()
            f.name = name
            f.depends_on = depends_on
            f.is_enabled.return_value = enabled
            return f

        plugin = self._make_plugin()
        plugin._features = [
            feature("alpha", ("gamma",), True),
            feature("gamma", (), False),
        ]

        with pytest.raises(PluginError) as exc_info:
            plugin.on_config(MagicMock())

        assert "alpha" in str(exc_info.value)
        assert "gamma" in str(exc_info.value)

    def test_on_config_passes_zettel_config(self) -> None:
        plugin = self._make_plugin()
        config = MagicMock()

        with (
            patch.object(plugin.zettel_service, "configure") as mock_cfg,
            patch.object(plugin.tags_service, "configure"),
        ):
            plugin.on_config(config)

        mock_cfg.assert_called_once()
        call_args = mock_cfg.call_args[0][0]
        assert call_args.id_key == "id"
        assert call_args.tags_key == "tags"
        assert call_args.type_key == "type"
        assert call_args.maturity_key == "maturity"
        assert call_args.date_format == "%Y-%m-%d"
        assert call_args.file_suffix == ".md"

    def test_on_config_passes_tags_key(self) -> None:
        plugin = self._make_plugin()
        config = MagicMock()

        with (
            patch.object(plugin.zettel_service, "configure"),
            patch.object(plugin.tags_service, "configure") as mock_tags,
        ):
            plugin.on_config(config)

        mock_tags.assert_called_once_with(
            config, tags_key="tags", file_suffix=".md", role_key="role"
        )

    def test_on_config_with_non_default_settings_enables_features_and_logs(
        self, caplog
    ) -> None:
        plugin = self._make_plugin()
        plugin.config["log_level"] = "DEBUG"
        plugin.config["graph_enabled"] = True
        plugin.config["editor_enabled"] = True
        plugin.config["editor_repo"] = "https://example.invalid/repo.git"
        plugin.config["timezone"] = "UTC"
        config = {"extra": {}}

        plugin.logger.addHandler(caplog.handler)
        try:
            with (
                patch.object(plugin.tags_service, "configure"),
                caplog.at_level(logging.INFO, logger="mkdocs.plugins.zettelkasten"),
            ):
                plugin.on_config(cast("MkDocsConfig", config))
        finally:
            plugin.logger.removeHandler(caplog.handler)

        assert plugin.zk_config.log_level == "DEBUG"
        assert plugin.zk_config.graph_enabled is True
        assert any(f.extra_key == "graph_enabled" for f in plugin._active_features)
        assert config["extra"]["graph_enabled"] is True
        assert config["extra"]["editor_enabled"] is True
        assert any(
            "Configured ZettelkastenPlugin with MkDocs config." in r.message
            for r in caplog.records
        )

    def test_on_files_delegates(self) -> None:
        plugin = self._make_plugin()
        plugin.zk_config = MagicMock()
        plugin._active_features = []
        plugin.zettel_service.link_map = _EMPTY_LINK_MAP
        files = MagicMock()
        files.__len__ = lambda self: 5
        config = {"extra": {}, "site_dir": "/tmp", "use_directory_urls": False}

        with (
            patch.object(plugin.zettel_service, "process_files") as mock_zs,
            patch.object(plugin.tags_service, "process_files") as mock_ts,
        ):
            plugin.on_files(files, config=cast("MkDocsConfig", config))

        mock_zs.assert_called_once_with(files, config)
        mock_ts.assert_called_once_with(files, store=plugin.zettel_service.store)

    @staticmethod
    def _make_files(tmp_path, levels: dict[str, InclusionLevel]) -> Files:
        files = []
        for name, level in levels.items():
            f = File(name, str(tmp_path / "src"), str(tmp_path / "dest"), True)
            f.inclusion = level
            files.append(f)
        return Files(files)

    def _run_on_files(self, tmp_path, levels, *, is_serve: bool = False):
        plugin = self._make_plugin()
        plugin._is_serve = is_serve
        plugin.zk_config = MagicMock()
        plugin._active_features = []
        plugin.zettel_service.link_map = _EMPTY_LINK_MAP
        files = self._make_files(tmp_path, levels)
        config = {"extra": {}, "site_dir": "/tmp", "use_directory_urls": False}
        seen: dict[str, list[str]] = {}

        def _capture(key):
            def _inner(passed, *_a, **_k):
                assert passed is files
                seen[key] = list(passed.src_uris)

            return _inner

        with (
            patch.object(
                plugin.zettel_service, "process_files", side_effect=_capture("zs")
            ),
            patch.object(
                plugin.tags_service, "process_files", side_effect=_capture("ts")
            ),
        ):
            plugin.on_files(files, config=cast("MkDocsConfig", config))
        return files, seen

    def test_on_files_hides_excluded_files_from_services_only(self, tmp_path) -> None:
        files, seen = self._run_on_files(
            tmp_path,
            {
                "a.md": InclusionLevel.INCLUDED,
                "secret.md": InclusionLevel.EXCLUDED,
                "secret-notes.md": InclusionLevel.INCLUDED,
                "private/b.md": InclusionLevel.EXCLUDED,
            },
        )

        # MkDocs link validation still finds excluded files in the shared collection.
        assert sorted(files.src_uris) == [
            "a.md",
            "private/b.md",
            "secret-notes.md",
            "secret.md",
        ]
        for key in ("zs", "ts"):
            assert sorted(seen[key]) == ["a.md", "secret-notes.md"]

    @pytest.mark.parametrize(
        ("is_serve", "expected"),
        [(False, ["a.md", "orphan.md"]), (True, ["a.md", "orphan.md", "wip.md"])],
    )
    def test_on_files_shows_drafts_to_services_only_in_serve(
        self, tmp_path, *, is_serve: bool, expected: list[str]
    ) -> None:
        files, seen = self._run_on_files(
            tmp_path,
            {
                "a.md": InclusionLevel.INCLUDED,
                "orphan.md": InclusionLevel.NOT_IN_NAV,
                "wip.md": InclusionLevel.DRAFT,
                "x.md": InclusionLevel.EXCLUDED,
            },
            is_serve=is_serve,
        )

        assert sorted(files.src_uris) == ["a.md", "orphan.md", "wip.md", "x.md"]
        assert sorted(seen["zs"]) == expected

    def test_on_files_generated_page_wins_over_excluded_source(self, tmp_path) -> None:
        plugin = self._make_plugin()
        plugin.zk_config = MagicMock()
        plugin._active_features = []
        plugin.zettel_service.link_map = _EMPTY_LINK_MAP
        files = self._make_files(tmp_path, {"tags.md": InclusionLevel.EXCLUDED})
        generated = File("tags.md", str(tmp_path / "build"), str(tmp_path), True)
        config = {"extra": {}, "site_dir": "/tmp", "use_directory_urls": False}

        with (
            patch.object(plugin.zettel_service, "process_files"),
            patch.object(
                plugin.tags_service,
                "process_files",
                side_effect=lambda passed, **_k: passed.append(generated),
            ),
        ):
            plugin.on_files(files, config=cast("MkDocsConfig", config))

        assert files.src_uris["tags.md"] is generated

    def test_on_files_sets_validation_count(self) -> None:
        plugin = self._make_plugin()
        plugin.zk_config = MagicMock()
        plugin.zettel_service.link_map = _EMPTY_LINK_MAP
        files = MagicMock()
        files.__len__ = lambda self: 5
        config = {"extra": {}, "site_dir": "/tmp", "use_directory_urls": False}

        # Create a mock validation feature that sets the count
        mock_feature = MagicMock()
        mock_feature.name = "validation"

        def _set_count(_ctx, _f, c):
            c["extra"]["validation_issues_count"] = 7

        mock_feature.export.side_effect = _set_count
        plugin._active_features = [mock_feature]

        with (
            patch.object(plugin.zettel_service, "process_files"),
            patch.object(plugin.tags_service, "process_files"),
        ):
            plugin.on_files(files, config=cast("MkDocsConfig", config))

        assert config["extra"]["validation_issues_count"] == 7

    def test_on_files_skips_validation_count_when_disabled(self) -> None:
        plugin = self._make_plugin()
        plugin.config["validation_enabled"] = False
        plugin.zk_config = MagicMock()
        plugin._active_features = []
        plugin.zettel_service.link_map = _EMPTY_LINK_MAP
        files = MagicMock()
        files.__len__ = lambda self: 5
        config = {"extra": {}, "site_dir": "/tmp", "use_directory_urls": False}

        with (
            patch.object(plugin.zettel_service, "process_files"),
            patch.object(plugin.tags_service, "process_files"),
        ):
            plugin.on_files(files, config=cast("MkDocsConfig", config))

        assert "validation_issues_count" not in config["extra"]

    def test_on_page_markdown_returns_transformed(self) -> None:
        plugin = self._make_plugin()
        plugin.zk_config = MagicMock(
            editor_enabled=False,
            icon_references="fa fa-book",
            icon_backlinks="fa fa-link",
        )
        plugin._ctx = MagicMock()
        plugin._active_features = []
        page = MagicMock()
        page.url = "/test/"
        config = MagicMock()
        files = MagicMock()

        with patch.object(
            plugin.page_transformer, "transform", return_value="transformed"
        ):
            result = plugin.on_page_markdown(
                "original", page=page, config=config, files=files
            )

        assert result == "transformed"

    def test_on_page_markdown_sets_icons_meta(self) -> None:
        plugin = self._make_plugin()
        plugin.zk_config = MagicMock(
            editor_enabled=False,
            icon_references="fa fa-book",
            icon_backlinks="fa fa-link",
        )
        plugin._ctx = MagicMock()
        plugin._active_features = []
        page = MagicMock()
        page.url = "/test/"
        page.meta = {}
        config = MagicMock()
        files = MagicMock()

        with patch.object(
            plugin.page_transformer, "transform", return_value="transformed"
        ):
            plugin.on_page_markdown("original", page=page, config=config, files=files)

        assert page.meta["icons"] == {
            "references": "fa fa-book",
            "backlinks": "fa fa-link",
        }

    def test_on_config_sets_graph_enabled_extra(self) -> None:
        plugin = self._make_plugin()
        plugin.config["graph_enabled"] = True
        config = MagicMock()
        extra = {}
        config.__getitem__ = lambda self_mock, key: (
            extra if key == "extra" else MagicMock()
        )

        with (
            patch.object(plugin.zettel_service, "configure"),
            patch.object(plugin.tags_service, "configure"),
        ):
            plugin.on_config(config)

        assert extra["graph_enabled"] is True

    def test_on_config_skips_graph_extra_when_disabled(self) -> None:
        plugin = self._make_plugin()
        extra = {}
        config = MagicMock()
        config.__getitem__ = lambda self_mock, key: (
            extra if key == "extra" else MagicMock()
        )

        with (
            patch.object(plugin.zettel_service, "configure"),
            patch.object(plugin.tags_service, "configure"),
        ):
            plugin.on_config(config)

        assert "graph_enabled" not in extra

    def test_resolve_timezone_from_env(self) -> None:
        plugin = self._make_plugin()
        with patch.dict(os.environ, {"ZETTELKASTEN_TZ": "America/New_York"}):
            tz = plugin._resolve_timezone()
        assert tz == ZoneInfo("America/New_York")

    def test_resolve_timezone_from_config(self) -> None:
        plugin = self._make_plugin()
        plugin.config["timezone"] = "Europe/Berlin"
        with patch.dict(os.environ, {}, clear=True):
            tz = plugin._resolve_timezone()
        assert tz == ZoneInfo("Europe/Berlin")

    def test_resolve_timezone_invalid_falls_back_to_utc(self) -> None:
        plugin = self._make_plugin()
        plugin.config["timezone"] = "Invalid/Zone"
        with patch.dict(os.environ, {}, clear=True):
            tz = plugin._resolve_timezone()
        assert tz == ZoneInfo("UTC")

    def test_on_files_exports_graph_json(self, tmp_path) -> None:
        plugin = self._make_plugin()
        plugin.config["graph_enabled"] = True
        plugin.zk_config = MagicMock()
        plugin.zettel_service.link_map = _EMPTY_LINK_MAP
        files = MagicMock()
        files.__len__ = lambda self: 1
        config = {
            "extra": {},
            "site_dir": str(tmp_path / "site"),
            "use_directory_urls": False,
        }

        # Create a mock graph feature that writes graph.json
        mock_feature = MagicMock()
        mock_feature.name = "graph"

        def _export_graph(ctx, _f, _c):
            import json

            path = ctx.tags_folder / "graph.json"
            path.write_text(json.dumps({}))

        mock_feature.export.side_effect = _export_graph
        plugin._active_features = [mock_feature]

        with (
            patch.object(plugin.zettel_service, "process_files"),
            patch.object(plugin.tags_service, "process_files"),
            patch.object(plugin.tags_service, "tags_folder", tmp_path),
        ):
            plugin.on_files(files, config=cast("MkDocsConfig", config))

        assert (tmp_path / "graph.json").exists()

    def test_on_files_exports_previews_json(self, tmp_path) -> None:
        plugin = self._make_plugin()
        plugin.config["preview_enabled"] = True
        plugin.zk_config = MagicMock()
        plugin.zettel_service.link_map = _EMPTY_LINK_MAP
        files = MagicMock()
        files.__len__ = lambda self: 1
        config = {
            "extra": {},
            "site_dir": str(tmp_path / "site"),
            "use_directory_urls": False,
        }

        mock_feature = MagicMock()
        mock_feature.name = "preview"

        def _export_preview(ctx, _f, _c):
            import json

            path = ctx.tags_folder / "previews.json"
            path.write_text(json.dumps({}))

        mock_feature.export.side_effect = _export_preview
        plugin._active_features = [mock_feature]

        with (
            patch.object(plugin.zettel_service, "process_files"),
            patch.object(plugin.tags_service, "process_files"),
            patch.object(plugin.tags_service, "tags_folder", tmp_path),
        ):
            plugin.on_files(files, config=cast("MkDocsConfig", config))

        assert (tmp_path / "previews.json").exists()

    def test_on_page_markdown_sets_validation_issues(self) -> None:
        plugin = self._make_plugin()
        plugin.zk_config = MagicMock(
            editor_enabled=False,
            icon_references="fa fa-book",
            icon_backlinks="fa fa-link",
        )
        plugin._ctx = MagicMock()

        # Create a mock validation feature that sets issues on adapt_page
        issues = [{"msg": "test issue"}]
        mock_feature = MagicMock()
        mock_feature.name = "validation"
        mock_feature.adapt_page.side_effect = lambda page, ctx: page.meta.update(
            {"validation_issues": issues}
        )
        plugin._active_features = [mock_feature]

        page = MagicMock()
        page.url = "/test/"
        page.meta = {}
        config = MagicMock()
        files = MagicMock()

        # Mock transform to call features like the real implementation does
        def _mock_transform(_md, pg, _cfg, _f, _svc, features, ctx):
            for feat in features:
                feat.adapt_page(pg, ctx)
            return "md"

        with patch.object(
            plugin.page_transformer, "transform", side_effect=_mock_transform
        ):
            plugin.on_page_markdown("original", page=page, config=config, files=files)

        assert page.meta["validation_issues"] == issues

    def test_on_page_markdown_sets_editor_meta(self) -> None:
        plugin = self._make_plugin()
        plugin.zk_config = MagicMock(
            editor_enabled=True,
            editor_repo="https://github.com/test/repo",
            editor_branch="main",
            editor_docs_prefix="docs",
            icon_references="fa fa-book",
            icon_backlinks="fa fa-link",
        )
        plugin._ctx = MagicMock()
        plugin._active_features = []
        page = MagicMock()
        page.url = "/test/"
        page.meta = {}
        config = MagicMock()
        files = MagicMock()

        with patch.object(plugin.page_transformer, "transform", return_value="md"):
            plugin.on_page_markdown("original", page=page, config=config, files=files)

        assert page.meta["editor"]["repo"] == "https://github.com/test/repo"
        assert page.meta["editor"]["branch"] == "main"

    def test_config_scheme_has_sequence_key(self) -> None:
        keys = [name for name, _ in ZettelkastenPlugin.config_scheme]
        assert "sequence_key" in keys

    def test_on_startup_sets_serve_flag(self) -> None:
        plugin = self._make_plugin()
        plugin.on_startup(command="serve", dirty=False)
        assert plugin._is_serve is True

    def test_on_startup_clears_serve_flag_for_build(self) -> None:
        plugin = self._make_plugin()
        plugin._is_serve = True
        plugin.on_startup(command="build", dirty=False)
        assert plugin._is_serve is False

    def test_on_post_build_minifies_js(self, tmp_path) -> None:
        plugin = self._make_plugin()
        plugin.zk_config = MagicMock(minify_js=True)
        js_dir = tmp_path / "js"
        js_dir.mkdir()
        (js_dir / "app.js").write_text("var x  =  1 ;  /* comment */")
        config = {"site_dir": str(tmp_path)}
        plugin.on_post_build(config=cast("MkDocsConfig", config))
        result = (js_dir / "app.js").read_text()
        assert "/* comment */" not in result
        assert len(result) < len("var x  =  1 ;  /* comment */")

    def test_on_post_build_skips_during_serve(self, tmp_path) -> None:
        plugin = self._make_plugin()
        plugin.zk_config = MagicMock(minify_js=True)
        plugin._is_serve = True
        js_dir = tmp_path / "js"
        js_dir.mkdir()
        original = "var x  =  1 ;  /* comment */"
        (js_dir / "app.js").write_text(original)
        config = {"site_dir": str(tmp_path)}
        plugin.on_post_build(config=cast("MkDocsConfig", config))
        assert (js_dir / "app.js").read_text() == original

    def test_on_post_build_skips_when_disabled(self, tmp_path) -> None:
        plugin = self._make_plugin()
        plugin.zk_config = MagicMock(minify_js=False)
        js_dir = tmp_path / "js"
        js_dir.mkdir()
        original = "var x  =  1 ;  /* comment */"
        (js_dir / "app.js").write_text(original)
        config = {"site_dir": str(tmp_path)}
        plugin.on_post_build(config=cast("MkDocsConfig", config))
        assert (js_dir / "app.js").read_text() == original

    def test_on_config_sets_both_graph_and_workflow_extra(self) -> None:
        plugin = self._make_plugin()
        plugin.config["graph_enabled"] = True
        plugin.config["workflow_enabled"] = True
        extra = {}
        config = MagicMock()
        config.__getitem__ = lambda self_mock, key: (
            extra if key == "extra" else MagicMock()
        )

        with (
            patch.object(plugin.zettel_service, "configure"),
            patch.object(plugin.tags_service, "configure"),
        ):
            plugin.on_config(config)

        assert extra["graph_enabled"] is True
        assert extra["workflow_enabled"] is True

    def test_on_config_propagates_custom_file_suffix(self) -> None:
        plugin = self._make_plugin()
        plugin.config["file_suffix"] = ".txt"
        config = MagicMock()

        with (
            patch.object(plugin.zettel_service, "configure") as mock_zcfg,
            patch.object(plugin.tags_service, "configure") as mock_tcfg,
        ):
            plugin.on_config(config)

        assert mock_zcfg.call_args[0][0].file_suffix == ".txt"
        mock_tcfg.assert_called_once_with(
            config, tags_key="tags", file_suffix=".txt", role_key="role"
        )

    def test_on_post_build_skips_vendor_subdir(self, tmp_path) -> None:
        plugin = self._make_plugin()
        plugin.zk_config = MagicMock(minify_js=True)
        js_dir = tmp_path / "js"
        vendor_dir = js_dir / "vendor"
        vendor_dir.mkdir(parents=True)
        original = "var x  =  1 ;  /* comment */"
        (vendor_dir / "lib.js").write_text(original)
        config = {"site_dir": str(tmp_path)}
        plugin.on_post_build(config=cast("MkDocsConfig", config))
        assert (vendor_dir / "lib.js").read_text() == original

    def test_on_files_runs_feature_compute_and_export(self) -> None:
        plugin = self._make_plugin()
        plugin.zk_config = MagicMock()
        plugin.zettel_service.link_map = _EMPTY_LINK_MAP
        files = MagicMock()
        files.__len__ = lambda self: 1
        config = {"extra": {}, "site_dir": "/tmp", "use_directory_urls": False}

        mock_feature = MagicMock()
        mock_feature.name = "test"
        mock_feature.compute.return_value = {"data": 1}
        plugin._active_features = [mock_feature]

        with (
            patch.object(plugin.zettel_service, "process_files"),
            patch.object(plugin.tags_service, "process_files"),
        ):
            plugin.on_files(files, config=cast("MkDocsConfig", config))

        mock_feature.compute.assert_called_once()
        mock_feature.export.assert_called_once()
