import sys
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parents[1] / "scripts"))
import report  # noqa: E402


def rec(i, year, lead):
    return {"id": f"X{i}", "year": year, "status": "indexed", "omics_types": ["metabolomics"], "atlas_countries": ["NGA"],
            "sample_origin": {"countries": ["NGA"]}, "measurement": {"countries": ["GBR"]},
            "indicators": {"leadership": lead, "measurement": "abroad", "data_custody": "not_reviewed", "funding": "unknown",
                           "ethics": "not_reviewed", "benefit_sharing": "not_reviewed"}}


def test_report_states_denominators_and_compares_only_large_periods():
    recs = [rec(i, 2005, "external") for i in range(25)] + [rec(100 + i, 2025, "african_led") for i in range(25)]
    html = report.build_report(recs, {"generated": "2026-12-01"}, {"name": "African Omics Atlas"}, {"NGA": "Nigeria", "GBR": "United Kingdom"})
    assert "50% of studies were led by African institutions (first and last authors) (25 of 50 assessed)" in html
    assert "The share of African-led studies was 0% in" in html and "was 0% in 2005 (n = 25) and 100% in 2021&ndash;2025 (n = 25)" in html
    assert "(most often: United Kingdom (50))" in html
    assert "Data custody." not in html  # nothing assessed, so no claim is made
    small = report.build_report(recs[:5] + recs[-5:], {"generated": "2026-12-01"}, {"name": "A"}, {})
    assert "Change over time" not in small


def test_empty_atlas():
    assert "appears once the Atlas holds studies" in report.build_report([], {"generated": "2026-12-01"}, {}, {})
