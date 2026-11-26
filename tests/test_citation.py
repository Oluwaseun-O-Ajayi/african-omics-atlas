import sys
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parents[1] / "scripts"))
import pages  # noqa: E402


def test_citations_name_founder_release_and_article():
    pages.RELEASE.update(version="1.0.0", doi="10.5281/zenodo.1")
    atlas = pages.atlas_citation("https://example.org", "African Omics Atlas")
    assert atlas == "African Omics Atlas (founded by Oluwaseun O. Ajayi), release 1.0.0, doi:10.5281/zenodo.1. https://example.org"
    r = {"id": "AOA000009", "title": "T", "identifiers": {"doi": "10.1/x"}}
    rec = pages.citation_text(r, "https://example.org", "African Omics Atlas")
    assert "founded by Oluwaseun O. Ajayi" in rec and "AOA000009" in rec
    assert "Release 1.0.0, doi:10.5281/zenodo.1." in rec and "https://doi.org/10.1/x" in rec
    pages.RELEASE.update(version="", doi="")
