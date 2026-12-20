"""Author corrections used by run/apply_all.py.

NAME_FIXES: first or last author names in the record that differ from the article. The article
is the source; each correction was read from the article's own author list.

BY_HAND: full author lists read from the article PDFs, for records where Europe PMC returns no
author list with affiliation countries. Each entry: (given names, surname, affiliation countries).
"""

NAME_FIXES = {
    "AOA000138": {"first_author": "Gehad H. El Sayed"},
    "AOA000343": {"first_author": "Chandré Herbert"},
    "AOA000346": {"senior_author": "Gurja Belay Woldemichael"},
    "AOA000369": {"first_author": "Cynthia Marokane-Radebe"},
    "AOA000388": {"first_author": "Gamal E.A."},
    "AOA000512": {"senior_author": "Claire Kamaliddin"},
    "AOA000220": {"first_author": "Mohammad R. Nezami Ranjbar"},
}

_T, _F, _Z, _U, _G, _Ug = ["TUN"], ["FRA"], ["ZAF"], ["USA"], ["GBR"], ["UGA"]
BY_HAND = {k: [{"surname": s, "given": g, "countries": c} for g, s, c in v] for k, v in {
    "AOA000359": [("Mhlonipheni Nhlakanipho", "Msomi", _Z), ("Gerhard", "Prinsloo", _Z), ("Noluyolo", "Nogemane", _Z)],
    "AOA000007": [("Mpumelelo M", "Nkomo", _Z), ("David DR", "Katerere", _Z), ("Hester HF", "Vismer", _Z),
                  ("Thomas T", "Cruz", _F), ("Stephane S", "Balayssac", _F), ("Myriam M", "Malet-Martino", _F),
                  ("Nokwanda NP", "Makunga", _Z)],
    "AOA000365": [("Ayo P.", "Doumatey", _U), ("Daniel", "Shriner", _U), ("Jie", "Zhou", _U), ("Lin", "Lei", _U),
                  ("Guanjie", "Chen", _U), ("Omolara", "Oluwasola-Taiwo", ["NGA"]), ("Susan", "Nkem", ["NGA"]),
                  ("Adela", "Ogundeji", ["NGA"]), ("Sally N.", "Adebamowo", _U), ("Amy R.", "Bentley", _U),
                  ("Mateus H.", "Gouveia", _U), ("Karlijn A. C.", "Meeks", _U), ("Clement A.", "Adebamowo", _U),
                  ("Adebowale A.", "Adeyemo", _U), ("Charles N.", "Rotimi", _U)],
    "AOA000375": [("Jiaqi", "Huang", ["CHN"]), ("Hadijah", "Nabalende", _Ug), ("M. Constanza", "Camargo", _U),
                  ("Jacqueline", "Lovett", _U), ("Isaac", "Otim", _Ug), ("Ismail D.", "Legason", _Ug),
                  ("Martin D.", "Ogwang", _Ug), ("Patrick", "Kerchan", _Ug), ("Tobias", "Kinyera", _Ug),
                  ("Leona W.", "Ayers", _U), ("Kishor", "Bhatia", _U), ("James J.", "Goedert", _U),
                  ("Steven J.", "Reynolds", _U), ("Peter D.", "Crompton", _U), ("Steven C.", "Moore", _U),
                  ("Ruin", "Moaddel", _U), ("Demetrius", "Albanes", _U), ("Sam M.", "Mbulaiteye", _U)],
    "AOA000214": [("Sayda", "Kamoun-Essghaier", _T), ("Ikram", "Guizani", _T), ("Jean Marc", "Strub", _F),
                  ("Alain", "Van Dorsselaer", _F), ("Kamel", "Mabrouk", _F), ("Lazhar", "Ouelhazi", _T),
                  ("Koussay", "Dellagi", _T)],
    "AOA000215": [("Jacinda T.", "James", _Z), ("Fidele", "Tugizimana", _Z), ("Paul A.", "Steenkamp", _Z),
                  ("Ian A.", "Dubery", _Z)],
    "AOA000219": [("Sebabrata", "Mahapatra", _U), ("Ann M", "Hess", _U), ("John L", "Johnson", ["USA", "UGA"]),
                  ("Kathleen D", "Eisenach", _U), ("Mary A", "DeGroote", _U), ("Phineas", "Gitta", _Ug),
                  ("Moses L", "Joloba", _Ug), ("Gilla", "Kaplan", _U), ("Gerhard", "Walzl", _Z),
                  ("W Henry", "Boom", ["USA", "UGA"]), ("John T", "Belisle", _U)],
    "AOA000475": [("Oliver", "Robinson", ["GBR", "ESP"]), ("Mireille B.", "Toledano", _G), ("Caroline", "Sands", _G),
                  ("Olaf", "Beckonert", _G), ("Elizabeth J.", "Want", _G), ("Rob", "Goldin", _G),
                  ("Michael L.", "Hauser", ["CHE", "GBR"]), ("Alan", "Fenwick", _G), ("Mark R.", "Thursz", _G),
                  ("Muireann", "Coen", _G)],
    "AOA000570": [("Haddy K. S.", "Fye", ["GBR", "GMB"]), ("Cynthia", "Wright-Drakesmith", _G), ("Holger B.", "Kramer", _G),
                  ("Suzi", "Camey", ["FRA", "BRA"]), ("Andre", "Nogueira da Costa", _F), ("Adam", "Jeng", ["GMB"]),
                  ("Alasana", "Bah", ["GMB"]), ("Gregory D.", "Kirk", _U), ("Mohamed I. F.", "Sharif", _G),
                  ("Nimzing G.", "Ladep", _G), ("Edith", "Okeke", ["NGA"]), ("Pierre", "Hainaut", _F),
                  ("Simon D.", "Taylor-Robinson", _G), ("Benedikt M.", "Kessler", _G), ("Maimuna E.", "Mendy", ["FRA", "GMB"])],
}.items()}
