import json
from pathlib import Path
from types import SimpleNamespace
from typing import TYPE_CHECKING, cast

import pytest
from mkdocs.structure.files import File, Files

from mkdocs_zettelkasten.plugin.utils.build_output import (
    add_generated_file_to_build,
    export_json,
)

if TYPE_CHECKING:
    from mkdocs.config.defaults import MkDocsConfig

    from mkdocs_zettelkasten.plugin.pipeline_context import PipelineContext


def _existing_file(tmp_path: Path, name: str) -> File:
    return File(
        path=name,
        src_dir=str(tmp_path / "docs"),
        dest_dir=str(tmp_path / "existing-site"),
        use_directory_urls=True,
    )


class TestAddGeneratedFileToBuild:
    @pytest.mark.parametrize(
        ("filename", "expected_url"),
        [("tags.md", "tags.html"), ("graph.json", "graph.json")],
    )
    @pytest.mark.parametrize("as_str", [False, True])
    def test_generated_file_is_registered_from_build_folder(
        self, tmp_path, filename, expected_url, as_str
    ):
        build_dir = tmp_path / "build"
        site_dir = str(tmp_path / "site")
        files = Files([])

        src_dir = str(build_dir) if as_str else build_dir
        added = add_generated_file_to_build(files, filename, src_dir, site_dir)

        assert list(files) == [added]
        assert added.src_path == filename
        assert added.abs_src_path == str(build_dir / filename)
        assert added.abs_dest_path.startswith(site_dir)
        assert added.use_directory_urls is False
        assert added.url == expected_url
        assert not added.url.endswith("/")

    def test_site_dir_argument_decides_destination(self, tmp_path):
        files = Files([])
        site_a = str(tmp_path / "site-a")
        site_b = str(tmp_path / "site-b")

        first = add_generated_file_to_build(files, "tags.md", tmp_path, site_a)
        second = add_generated_file_to_build(files, "outline.md", tmp_path, site_b)

        assert first.abs_dest_path == str(Path(site_a) / "tags.html")
        assert second.abs_dest_path == str(Path(site_b) / "outline.html")

    def test_appends_after_existing_files_without_replacing_near_miss(self, tmp_path):
        near_miss = _existing_file(tmp_path, "tags-index.md")
        other = _existing_file(tmp_path, "notes/tags.md")
        files = Files([near_miss, other])

        added = add_generated_file_to_build(
            files, "tags.md", tmp_path / "build", str(tmp_path / "site")
        )

        assert list(files) == [near_miss, other, added]
        assert files.get_file_from_path("tags.md") is added
        assert files.get_file_from_path("tags-index.md") is near_miss
        assert files.get_file_from_path("notes/tags.md") is other
        assert near_miss.abs_src_path == str(tmp_path / "docs" / "tags-index.md")

    @pytest.mark.filterwarnings("ignore:To replace an existing file:DeprecationWarning")
    def test_replaces_existing_file_with_same_path(self, tmp_path):
        stale = _existing_file(tmp_path, "tags.md")
        other = _existing_file(tmp_path, "index.md")
        files = Files([stale, other])
        build_dir = tmp_path / "build"

        added = add_generated_file_to_build(
            files, "tags.md", build_dir, str(tmp_path / "site")
        )

        assert added is not stale
        assert files.get_file_from_path("tags.md") is added
        assert list(files)[-1] is added
        assert list(files) == [other, added]
        assert added.abs_src_path == str(build_dir / "tags.md")

    def test_surfaces_error_when_files_collection_is_missing(self, tmp_path):
        with pytest.raises(AttributeError):
            add_generated_file_to_build(
                cast("Files", None), "tags.md", tmp_path, str(tmp_path)
            )


class TestExportJson:
    @pytest.mark.parametrize(
        ("filename", "data"),
        [
            ("graph.json", {"nodes": [{"id": 1, "title": "Čeština"}], "links": []}),
            ("tags.json", {"alpha": ["a.md", "b.md"], "beta": ["c.md"]}),
            ("empty.json", {}),
        ],
    )
    def test_export_json_writes_utf8_json_and_registers_it(
        self, tmp_path, filename, data
    ):
        tags_folder = tmp_path / "build"
        tags_folder.mkdir()
        site_dir = str(tmp_path / "site")
        ctx = SimpleNamespace(tags_folder=tags_folder)
        existing = _existing_file(tmp_path, "index.md")
        files = Files([existing])

        result = export_json(
            cast("PipelineContext", ctx),
            filename,
            data,
            files,
            cast("MkDocsConfig", {"site_dir": site_dir}),
        )

        assert result is None
        written = tags_folder / filename
        assert written.read_bytes() == json.dumps(data).encode("utf-8")
        added = files.get_file_from_path(filename)
        assert added is not None
        assert list(files) == [existing, added]
        assert added.abs_src_path == str(written)
        assert added.abs_dest_path == str(Path(site_dir) / filename)
        assert added.use_directory_urls is False
        assert added.url == filename

    def test_writes_only_into_ctx_tags_folder(self, tmp_path):
        folder_a = tmp_path / "a"
        folder_b = tmp_path / "b"
        folder_a.mkdir()
        folder_b.mkdir()
        files = Files([])
        config = {"site_dir": str(tmp_path / "site")}

        export_json(
            cast("PipelineContext", SimpleNamespace(tags_folder=folder_b)),
            "g.json",
            [1],
            files,
            cast("MkDocsConfig", config),
        )

        assert (folder_b / "g.json").read_bytes() == b"[1]"
        assert not (folder_a / "g.json").exists()
        added = files.get_file_from_path("g.json")
        assert added is not None
        assert added.abs_src_path == str(folder_b / "g.json")

    def test_overwrites_stale_longer_file_completely(self, tmp_path):
        target = tmp_path / "graph.json"
        stale = b'{"nodes": [' + b'{"id": 999, "title": "stale"}, ' * 20 + b"]}"
        target.write_bytes(stale)
        data = {"nodes": []}
        expected = json.dumps(data).encode("utf-8")
        assert len(stale) > len(expected)
        files = Files([])

        export_json(
            cast("PipelineContext", SimpleNamespace(tags_folder=tmp_path)),
            "graph.json",
            data,
            files,
            cast("MkDocsConfig", {"site_dir": str(tmp_path / "site")}),
        )

        assert target.read_bytes() == expected
        added = files.get_file_from_path("graph.json")
        assert added is not None
        assert added.abs_src_path == str(target)

    def test_unserializable_data_raises_and_registers_nothing(self, tmp_path):
        files = Files([])
        ctx = SimpleNamespace(tags_folder=tmp_path)

        with pytest.raises(TypeError):
            export_json(
                cast("PipelineContext", ctx),
                "bad.json",
                {"x": object()},
                files,
                cast("MkDocsConfig", {"site_dir": str(tmp_path)}),
            )

        assert list(files) == []
        assert not (tmp_path / "bad.json").exists()

    def test_missing_tags_folder_raises_and_registers_nothing(self, tmp_path):
        files = Files([])
        ctx = SimpleNamespace(tags_folder=tmp_path / "does-not-exist")

        with pytest.raises(FileNotFoundError):
            export_json(
                cast("PipelineContext", ctx),
                "graph.json",
                {},
                files,
                cast("MkDocsConfig", {"site_dir": str(tmp_path)}),
            )

        assert list(files) == []
