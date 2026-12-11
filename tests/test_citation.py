import sys
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parents[1] / "scripts"))
import pages  # noqa: E402


def test_citations_follow_datacite_form():
    pages.RELEASE.update(version="1.0.0", doi="10.5281/zenodo.1", year="2026")
    atlas = pages.atlas_citation("https://example.org", "African Omics Atlas")
    assert atlas == "Ajayi, O. O. (2026). African Omics Atlas (Version 1.0.0) [Data set]. https://doi.org/10.5281/zenodo.1"
    r = {"id": "AOA000009", "title": "T", "identifiers": {"doi": "10.1/x"}}
    rec = pages.citation_text(r, "https://example.org", "African Omics Atlas")
    assert rec == ("Ajayi, O. O. (2026). AOA000009: T. In African Omics Atlas (Version 1.0.0) [Data set]. "
                   "https://example.org/s/AOA000009.html. Original article: https://doi.org/10.1/x")
    pages.RELEASE.update(version="", doi="", year="")
    assert pages.atlas_citation("https://example.org", "African Omics Atlas") == "Ajayi, O. O. (n.d.). African Omics Atlas [Data set]. https://example.org"
