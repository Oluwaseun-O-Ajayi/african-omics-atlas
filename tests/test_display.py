import sys
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parents[1] / "scripts"))
import atlas_lib as lib  # noqa: E402


def test_journal_names_read_as_published():
    assert lib.display_journal("Scientific reports") == "Scientific Reports"
    assert lib.display_journal("Molecules (Basel, Switzerland)") == "Molecules"
    assert lib.display_journal("Saudi pharmaceutical journal : SPJ : the official publication") == "Saudi Pharmaceutical Journal"
    assert lib.display_journal("PLoS ONE") == "PLoS ONE"
    assert lib.display_journal("PLoS neglected tropical diseases") == "PLoS Neglected Tropical Diseases"
    assert lib.display_journal("npj Science of Food") == "npj Science of Food"
    assert lib.display_journal("eLife") == "eLife"
    assert lib.display_journal("Journal of the American Chemical Society") == "Journal of the American Chemical Society"


def test_titles_lose_markup():
    assert lib.clean_title("<i>Washingtonia robusta</i> leaf metabolites") == "Washingtonia robusta leaf metabolites"
