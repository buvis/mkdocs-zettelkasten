from tests.plugin.conftest import _make_zettel_mock


def test_default_links_and_snippets_do_not_share_state_with_info() -> None:
    zettel = _make_zettel_mock(1)
    zettel.links.append("target")
    zettel.link_snippets["target"] = "snippet"

    assert zettel.info.links == []
    assert zettel.info.link_snippets == {}


def test_supplied_links_and_snippets_stay_shared_with_info() -> None:
    links: list[str] = []
    snippets: dict[str, str] = {}
    zettel = _make_zettel_mock(1, links=links, link_snippets=snippets)

    assert zettel.links is zettel.info.links is links
    assert zettel.link_snippets is zettel.info.link_snippets is snippets
