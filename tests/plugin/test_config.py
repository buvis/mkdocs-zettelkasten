from typing import TYPE_CHECKING, cast

import pytest
from mkdocs.config import config_options
from mkdocs.config.base import ValidationError

from mkdocs_zettelkasten.plugin.config import ZettelkastenConfig
from mkdocs_zettelkasten.plugin.plugin import ZettelkastenPlugin

if TYPE_CHECKING:
    from mkdocs.config.base import Config


def test_config_scheme_names_match_dataclass_fields() -> None:
    scheme_names = {name for name, _ in ZettelkastenPlugin.config_scheme}
    dataclass_names = set(ZettelkastenConfig.__dataclass_fields__)
    assert scheme_names == dataclass_names


def test_config_scheme_defaults_match_dataclass() -> None:
    exceptions = {
        "timezone"
    }  # dataclass default is ZoneInfo("UTC"); scheme default is ""
    for name, option in ZettelkastenPlugin.config_scheme:
        if name in exceptions:
            continue
        dataclass_default = ZettelkastenConfig.__dataclass_fields__[name].default
        assert option.default == dataclass_default, name


def test_env_timezone_wins_over_configured_value(monkeypatch) -> None:
    monkeypatch.setenv("ZETTELKASTEN_TZ", "America/New_York")
    plugin = ZettelkastenPlugin()
    plugin.config = {"timezone": "Europe/Prague"}

    assert plugin._resolve_timezone().key == "America/New_York"


def test_each_scheme_validator_accepts_its_dataclass_default() -> None:
    for name, option in ZettelkastenPlugin.config_scheme:
        default = option.default
        option.pre_validation(cast("Config", {name: default}), name)
        assert option.run_validation(default) == default, name
        if name == "log_level":
            assert isinstance(option, config_options.Choice)
        else:
            assert isinstance(option, config_options.Type)


def test_log_level_choice_rejects_invalid_value() -> None:
    _, option = next(
        (n, o) for n, o in ZettelkastenPlugin.config_scheme if n == "log_level"
    )
    with pytest.raises(ValidationError):
        option.run_validation("TRACE")
    assert option.run_validation("DEBUG") == "DEBUG"
