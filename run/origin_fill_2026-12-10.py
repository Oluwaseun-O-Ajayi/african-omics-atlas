"""Fill sample origin for records whose article names where the samples came from
(review of candidates/sheets/origin_details.csv, 10 December 2026).

Rule (curation guide, Sample origin): record where the organism or material was sampled,
not where it was bought. Each value below was read from the article's Methods.
Records whose sentences named only a shop, an imported product or a reagent supplier are
listed as HOLD and left unchanged. Laboratory strains and cell cultures are set to
"not stated" with a note, as the guide does for commercial cell lines.

Dry run:  python run/origin_fill_2026-12-10.py
Apply:    python run/origin_fill_2026-12-10.py --apply
"""
import datetime as dt
import sys
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(ROOT / "scripts"))
import atlas_lib as lib  # noqa: E402

TODAY = dt.date.today().isoformat()

# record -> (countries, place as the article gives it)
SET = {
    "AOA000223": (["EGY"], "Erythrina lysistemon trees authenticated at Cairo University"),
    "AOA000225": (["ZAF"], "Arabidopsis grown and sampled in South Africa"),
    "AOA000230": (["ZAF"], "Urine collected in South Africa"),
    "AOA000232": (["ZAF"], "Venda region, Limpopo"),
    "AOA000239": (["EGY"], "Orman Botanic Garden, Giza"),
    "AOA000242": (["ZAF"], "Tomato plants grown in South Africa"),
    "AOA000244": (["ZAF"], "Sorghum and pathogen from ARC, Pretoria"),
    "AOA000246": (["MWI", "NAM", "ZAF"], "Eight populations from Malawi, Namibia and South Africa"),
    "AOA000248": (["ZAF"], "Tomato plants grown in South Africa"),
    "AOA000250": (["ZAF"], "Sorghum grown in South Africa"),
    "AOA000251": (["ZAF"], "Potato cultivars grown in South Africa"),
    "AOA000253": (["EGY"], "Near Gamasa, north Nile Delta"),
    "AOA000254": (["GHA"], "Upper West region, Ghana"),
    "AOA000257": (["ZAF"], "Sorghum cell cultures from seed sourced in Pretoria"),
    "AOA000259": (["ZAF"], "Clearwater Florida region, South Africa"),
    "AOA000267": (["EGY"], "Mersa Matruh"),
    "AOA000269": (["EGY"], "Egyptian market (Artemisia judaica); mice from Cairo"),
    "AOA000275": (["ZAF"], "Oat cultivars grown in South Africa"),
    "AOA000278": (["MAR"], "Tomato seed from Syngenta Morocco, grown in Morocco"),
    "AOA000279": (["ZAF"], "Pretoria National Botanical Garden"),
    "AOA000280": (["GBR"], "Druridge Bay Marathon, Northumberland, UK"),
    "AOA000284": (["ZAF"], "KwaZulu-Natal"),
    "AOA000285": (["ZAF"], "Tomato plants grown in South Africa"),
    "AOA000288": (["TUN"], "Institute Salah-Azaiz, Tunis"),
    "AOA000289": (["CRI"], "Upala, Costa Rica"),
    "AOA000290": (["EGY"], "Anshase, Sharqia"),
    "AOA000291": (["EGY", "KEN", "LBN", "MAR", "USA", "ZAF"], "Avocado from Egypt, Kenya, Lebanon, Morocco, South Africa and the USA"),
    "AOA000294": (["EGY"], "Zoological garden, Giza"),
    "AOA000295": (["EGY"], "Faculty of Pharmacy station, Cairo University"),
    "AOA000298": (["ZAF"], "University of South Africa, Florida campus"),
    "AOA000299": (["EGY"], "Helwan, Cairo"),
    "AOA000300": (["EGY"], "Borg El Arab, Alexandria"),
    "AOA000302": (["EGY"], "Giza"),
    "AOA000303": (["EGY"], "Mice from VACSERA, Giza"),
    "AOA000305": (["EGY"], "Dekernis, Dakahlia"),
    "AOA000314": (["ZAF"], "Sasolburg, Free State"),
    "AOA000315": (["ZAF"], "Roodeplaat, ARC, Pretoria"),
    "AOA000318": (["EGY"], "Wadi El Gemal National Park, Red Sea"),
    "AOA000320": (["EGY"], "Wadi Degla Protectorate, Cairo"),
    "AOA000324": (["MYS"], "Retail products, Kuala Lumpur"),
    "AOA000326": (["EGY"], "Cultivated in Egypt"),
    "AOA000329": (["EGY"], "Hurghada, Red Sea"),
    "AOA000333": (["ZAF"], "Bean genotypes from ARC Grain Crops, South Africa"),
    "AOA000335": (["ZAF"], "Wheat from ARC Small Grain, South Africa"),
    "AOA000341": (["LSO"], "Mohale's Hoek District, Lesotho"),
    "AOA000343": (["ZAF"], "SATVI and Desmond Tutu HIV Centre, Cape Town"),
    "AOA000344": (["TUN"], "Sfax"),
    "AOA000348": (["EGY"], "Agricultural Research Center, Giza"),
    "AOA000350": (["EGY"], "Sharqia (insects and host plant)"),
    "AOA000351": (["EGY"], "Cultivated in Egypt"),
    "AOA000352": (["YEM"], "Taiz, Yemen"),
    "AOA000353": (["EGY"], "National Center of Vegetable Research, Dokki, Giza"),
    "AOA000354": (["EGY"], "Rats from National Research Centre, Egypt"),
    "AOA000356": (["EGY"], "Mazhar Botanic Garden"),
    "AOA000358": (["EGY"], "Hurghada, Red Sea"),
    "AOA000366": (["TGO"], "CERSA poultry unit, University of Lome"),
    "AOA000367": (["NGA"], "Redeemer's University, Ede, Osun State"),
    "AOA000368": (["ZAF"], "SATVI and Desmond Tutu HIV Foundation, Cape Town"),
    "AOA000369": (["ZAF"], "Haenersburg and Makapanstad, Limpopo"),
    "AOA000374": (["TUN"], "Gut isolate from Tunisian wild medflies"),
    "AOA000376": (["EGY"], "Kobri Elkoba Hospital, Cairo"),
    "AOA000377": (["EGY"], "Menoufia"),
    "AOA000378": (["EGY"], "Orman Botanical Garden, Giza"),
    "AOA000380": (["EGY"], "Wholesale market, Shibin El-Kom, Menoufia"),
    "AOA000381": (["EGY"], "Children's Cancer Hospital 57357, Cairo"),
    "AOA000383": (["EGY"], "Agricultural Research Center, Giza"),
    "AOA000386": (["EGY"], "Mazhar Botanical Garden, Giza"),
    "AOA000393": (["EGY"], "Faculty of Pharmacy station, Cairo University"),
    "AOA000396": (["EGY"], "Agriculture Research Centre, Cairo"),
    "AOA000397": (["EGY"], "Assiut University farm"),
    "AOA000398": (["EGY"], "Alexandria"),
    "AOA000404": (["ZAF"], "Wheat from ARC Small Grain, South Africa"),
    "AOA000406": (["ZAF"], "Walter Sisulu National Botanical Garden, Gauteng"),
    "AOA000411": (["ZAF"], "Aggeneys, Northern Cape"),
    "AOA000412": (["ZAF"], "Tomato grown in South Africa"),
    "AOA000421": (["ZAF"], "Masiphumelele and Ocean View, Cape Town"),
    "AOA000423": (["TUN"], "La Rabta Hospital, Tunis"),
    "AOA000424": (["EGY"], "Lentils from Agricultural Research Centre, Cairo University"),
    "AOA000425": (["EGY"], "Egyptian barley cultivar Giza 132"),
    "AOA000426": (["EGY"], "Local market, Giza"),
    "AOA000427": (["EGY"], "British University in Egypt gardens"),
    "AOA000428": (["EGY"], "Alexandria and Hurghada landing sites"),
    "AOA000434": (["EGY"], "Agricultural Research Centre, Giza"),
    "AOA000435": (["EGY"], "Sakha Agricultural Research Station, Kafr El-Sheikh"),
    "AOA000436": (["EGY"], "Oils from National Research Centre, Cairo"),
    "AOA000441": (["EGY"], "National Liver Institute and Menoufia University"),
    "AOA000444": (["ETH"], "Moyale, Somali Region"),
    "AOA000445": (["AGO"], "Condo Benza, Uige Province"),
    "AOA000447": (["EGY"], "Red Sea coast, Upper Egypt"),
    "AOA000448": (["EGY"], "Al-Qanatir Al-Khayriyyah, Qalyubia"),
    "AOA000449": (["EGY"], "El Orman Garden, Giza"),
    "AOA000453": (["ZAF"], "Durban, Pretoria and Tembisa, Gauteng"),
    "AOA000454": (["ZAF"], "Mpumalanga"),
    "AOA000457": (["NGA"], "Ofatedo Village, Ibadan"),
    "AOA000460": (["ZAF"], "Amanzi Game Reserve, Free State"),
    "AOA000463": (["MAR"], "Guenfouda, Jerada Province"),
    "AOA000470": (["ZAF"], "Tygerberg Hospital archive"),
    "AOA000472": (["ZAF"], "University of Venda germplasm"),
    "AOA000473": (["ZAF"], "Two Oceans Aquarium, Cape Town"),
    "AOA000474": (["ZAF"], "UKZN Botanical Garden, Pietermaritzburg"),
    "AOA000476": (["GHA"], "Sunyani Regional Hospital"),
    "AOA000478": (["ZAF"], "Springs, Johannesburg"),
    "AOA000553": (["EGY"], "Agricultural Research Center garden, Giza"),
    "AOA000598": (["ZAF"], "Buffelskloof Private Nature Reserve, Mpumalanga"),
    "AOA000602": (["EGY"], "Minia University campus"),
    "AOA000607": (["EGY"], "Giza Governorate soils"),
    "AOA000608": (["EGY"], "Antoniades Garden, Alexandria"),
}
# laboratory strains or cell cultures: no sampling country applies
LAB = {
    "AOA000218": "Tobacco cell suspension culture.",
    "AOA000277": "Laboratory strain M. tuberculosis H37Rv.",
    "AOA000281": "Laboratory strain M. tuberculosis H37Rv.",
    "AOA000413": "Laboratory bacterial cultures.",
    "AOA000416": "Cell line and laboratory mycobacterial strains.",
    "AOA000420": "Laboratory strain from a university collection.",
}
# sentences name only a shop, an imported product or a supplier: decide from the article
HOLD = {
    "AOA000226": "only a drug supplier in Akure is named; quail egg source not given",
    "AOA000297": "anise and star anise bought at a Cairo herbal store (likely imported)",
    "AOA000330": "licorice bought at a market in Alexandria",
    "AOA000336": "cohort location not named in the sentences found",
    "AOA000385": "plants bought at Haraz market (likely imported)",
    "AOA000405": "mopane worms bought in Johannesburg",
    "AOA000432": "basil product from a US company",
    "AOA000464": "corn bought at a Durban market",
    "AOA000469": "soursop bought in Johannesburg; rats from UKZN",
    "AOA000582": "chia seed bought at a Cairo herbal store",
}

apply = "--apply" in sys.argv
africa = lib.african_iso3()
n = 0
for rid, (countries, place) in {**SET, **{k: ([], v) for k, v in LAB.items()}}.items():
    path = lib.STUDIES_DIR / f"{rid}.yaml"
    if not path.exists():
        print(f"{rid}: file not found, skipped")
        continue
    rec = lib.load_record(path)
    if rec.get("status") not in ("indexed",):
        print(f"{rid}: status {rec.get('status')}, skipped")
        continue
    so = rec.setdefault("sample_origin", {"countries": [], "evidence": "not_reviewed"})
    before = so.get("countries") or []
    if before:
        print(f"{rid}: already has {before}, left as is")
        continue
    if rid in LAB:
        so["countries"], so["evidence"] = [], "not_stated"
        so["note"] = (place + " No sampling country applies.")[:600]
        print(f"{rid}: not stated ({place})")
    else:
        so["countries"], so["evidence"] = countries, "stated"
        so["sites"] = [place]
        flag = "" if any(c in africa for c in countries) else "  [non-African origin: kept in scope by authorship]"
        print(f"{rid}: {countries}  {place}{flag}")
    prov = rec.setdefault("provenance", {})
    add = f" Sample origin read from the article's Methods by the curator ({TODAY})."
    if len((prov.get("note") or "") + add) <= 600:
        prov["note"] = ((prov.get("note") or "") + add).strip()
    n += 1
    if apply:
        lib.dump_record(rec, path)
print("\nHOLD (left unchanged; open the article if you want to decide):")
for rid, why in HOLD.items():
    print(f"  {rid}: {why}")
print(f"\n{n} records {'changed' if apply else 'would change'}." + ("" if apply else " Add --apply to make the changes."))
