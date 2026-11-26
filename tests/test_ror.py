import datetime as dt
import sys
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parents[1] / "scripts"))
from pipeline import ror  # noqa: E402

UI = {"id": "https://ror.org/0test0012", "names": [{"value": "University of Ibadan", "types": ["ror_display", "label"]}],
      "locations": [{"geonames_details": {"country_code": "NG", "name": "Ibadan"}}]}


def payload(chosen=True, org=UI):
    return {"number_of_results": 1, "items": [{"chosen": chosen, "score": 0.95, "matching_type": "PHRASE", "organization": org}]}


class FakeClient:
    def __init__(self, answers):
        self.answers, self.calls = answers, []

    def get(self, url, params=None, kind="json"):
        self.calls.append(params["affiliation"])
        return self.answers.get(params["affiliation"], {"items": []})


def rec(inst="University of Ibadan", funders=("TETFund (grant TETF/2021/123)",)):
    return {"authorship": {"first_author": {"name": "A", "institution": inst, "countries": ["NGA"]},
                           "senior_author": {"name": "B", "institution": "Univ. of Ibadan", "countries": ["NGA"]}},
            "measurement": {"facilities": ["Central Laboratory, University of Ibadan"]},
            "funding": {"funders": list(funders)}}


def test_only_rors_chosen_match_is_accepted():
    assert ror.best_match(payload()) == {"ror": "https://ror.org/0test0012", "name": "University of Ibadan", "country": "NG"}
    assert ror.best_match(payload(chosen=False)) is None
    assert ror.best_match(payload(org={**UI, "id": "not-a-ror"})) is None
    assert ror.best_match(None) is None


def test_resolve_caches_matches_and_misses(tmp_path):
    cache = tmp_path / "ror.json"
    fc = FakeClient({"University of Ibadan": payload()})
    res = ror.resolve([rec()], client=fc, cache_path=cache, today=dt.date(2026, 12, 1))
    assert res["looked_up"] == 4 and res["matched"] == 1
    assert "TETFund" in fc.calls  # grant text removed before the lookup
    again = FakeClient({})
    assert ror.resolve([rec()], client=again, cache_path=cache, today=dt.date(2026, 12, 2))["looked_up"] == 0
    later = FakeClient({})
    ror.resolve([rec()], client=later, cache_path=cache, today=dt.date(2028, 1, 1))
    assert "University of Ibadan" not in later.calls and len(later.calls) == 3  # misses are retried after a year


def test_lookup_limit_and_overrides(tmp_path):
    cache = tmp_path / "ror.json"
    res = ror.resolve([rec()], client=FakeClient({}), cache_path=cache, max_lookups=2, today=dt.date(2026, 12, 1))
    assert res == {"looked_up": 2, "matched": 0, "pending": 2}
    c = ror.load_cache(cache)
    c[ror.normalise("University of Ibadan")] = {"ror": UI["id"], "name": "University of Ibadan", "country": "NG", "checked": "2026-12-01"}
    over = {ror.normalise("Univ. of Ibadan"): UI["id"], ror.normalise("Central Laboratory, University of Ibadan"): "none"}
    orgs = {(o["role"], o["name"]): o for o in ror.organisations(rec(), c, over)}
    assert orgs[("first_author", "University of Ibadan")]["ror_source"] == "ror_affiliation"
    assert orgs[("senior_author", "Univ. of Ibadan")]["ror"] == UI["id"]
    assert orgs[("senior_author", "Univ. of Ibadan")]["ror_source"] == "curator"
    assert "ror" not in orgs[("facility", "Central Laboratory, University of Ibadan")]


def test_funder_text_cleaning():
    assert ror.query_text("Wellcome Trust grant 203077/Z/16/Z", "funder") == "Wellcome Trust"
    assert ror.query_text("H3Africa U54HG006938", "funder") == "H3Africa"
    assert ror.query_text("University of Nigeria, Nsukka", "first_author") == "University of Nigeria, Nsukka"
    assert ror.normalise("Université Cheikh Anta Diop, Dakar") == "universite cheikh anta diop dakar"
