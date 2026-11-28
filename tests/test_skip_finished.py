"""A resumed harvest must skip finished searches before fetching anything."""
import sys
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parents[1] / "scripts"))

from pipeline import sources as S  # noqa: E402
from pipeline import terms as T  # noqa: E402
from pipeline import link_datasets as L  # noqa: E402
from pipeline.http import HttpError  # noqa: E402


class CountingClient:
    def __init__(self):
        self.calls = 0

    def get(self, url, params=None, **kw):
        self.calls += 1
        return {"results": [], "meta": {"next_cursor": None}}


COUNTRIES = [{"iso3": "NGA", "name": "Nigeria"}, {"iso3": "GHA", "name": "Ghana"}]


def test_finished_queries_are_not_fetched():
    client = CountingClient()
    S.skip_finished(lambda q, sl: True)
    try:
        assert list(S.datacite(client, {}, COUNTRIES)) == []
        assert list(S.metabolomics_workbench(client, {}, COUNTRIES)) == []
        assert list(S.proteomexchange(client, {}, COUNTRIES)) == []
        assert list(S.ena(client, {}, [(2020, 2021)], COUNTRIES)) == []
        assert list(S.repositories(client, {}, COUNTRIES)) == []
    finally:
        S.skip_finished(None)
    assert client.calls == 0


def test_skip_hook_resets():
    S.skip_finished(lambda q, sl: True)
    S.skip_finished(None)
    assert S._done("x", "y") is False


def test_country_patterns_cached():
    a = T.country_regex("NGA", T.country_names("NGA", "Nigeria"))
    b = T.country_regex("NGA", T.country_names("NGA", "Nigeria"))
    assert a is b
    assert a.search("samples from Nigeria")


class FailingClient:
    def __init__(self):
        self.calls = 0

    def get(self, *a, **k):
        self.calls += 1
        raise HttpError("503 Service Unavailable")


class FakeStore:
    def __init__(self, n):
        self._rows = [{"key": f"k{i}", "accession": f"PRJEB{i}", "guesses": {}, "source": "ena"} for i in range(n)]

    def rows(self, where):
        return self._rows

    def set(self, *a, **k):
        pass

    def upsert(self, *a, **k):
        return "x", True

    def commit(self):
        pass


def test_link_stops_after_repeated_failures():
    client = FailingClient()
    counts = L.link(FakeStore(50), client, {}, max_fails=5)
    assert counts["stopped"] is True
    assert client.calls == 5
