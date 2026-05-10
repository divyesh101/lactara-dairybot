"""Labeled test data for all three evaluations.

Run from the DairyBot-main directory:
    python eval/eval_router.py
    python eval/eval_retrieval.py
    python eval/eval_ragas.py
    python eval/run_all.py
"""

# -----------------------------------------------------------------------
# 63 queries for router accuracy (7 per module, A–I)
# -----------------------------------------------------------------------
ROUTER_QUERIES = [
    # A — Farm & Animal Management
    ("What are the signs of milk fever in dairy cows?",                          "A"),
    ("How should a newborn calf be fed colostrum after birth?",                  "A"),
    ("What is the recommended stall space per cow in a free-stall barn?",        "A"),
    ("What are the symptoms of foot-and-mouth disease in cattle?",               "A"),
    ("How often should dairy cows be vaccinated against common diseases?",       "A"),
    ("What is the gestation period of a Holstein Friesian cow?",                 "A"),
    ("How do I identify that a dairy cow is in heat?",                           "A"),

    # B — Feed, Nutrition & Fodder
    ("How much dry matter should a 500 kg lactating cow consume per day?",       "B"),
    ("What is the crude protein requirement for a high-yielding dairy cow?",     "B"),
    ("How do I prepare good quality silage from maize?",                         "B"),
    ("What minerals are essential in a dairy cow diet?",                         "B"),
    ("What is the role of bypass protein in dairy cow nutrition?",               "B"),
    ("How do I balance a ration for a cow producing 25 litres per day?",         "B"),
    ("What fodder crops give the best milk yield in Indian dairy farms?",        "B"),

    # C — Milk Production & Hygiene
    ("What is the normal somatic cell count in healthy cow milk?",               "C"),
    ("How do I perform the California Mastitis Test on the farm?",               "C"),
    ("What is the correct teat dipping procedure before milking?",               "C"),
    ("How should milking equipment be sanitised between milking sessions?",      "C"),
    ("What causes a high somatic cell count in milk?",                           "C"),
    ("How can mastitis be prevented in a dairy herd?",                           "C"),
    ("What is the recommended milking frequency for high-yielding cows?",        "C"),

    # D — Milk Collection, Cold Chain & Logistics
    ("At what temperature should raw milk be stored after collection?",          "D"),
    ("What is a bulk milk cooler and how does it work?",                         "D"),
    ("How long can raw milk be stored safely before processing?",                "D"),
    ("What are the common causes of milk contamination during road transport?",  "D"),
    ("What temperature must pasteurised milk be kept at during distribution?",   "D"),
    ("How does a plate cooler work in a milk chilling system?",                  "D"),
    ("What is the maximum time raw milk should spend in transit?",               "D"),

    # E — Dairy Processing & Engineering
    ("What temperature and holding time are used in HTST pasteurisation?",       "E"),
    ("What is the difference between HTST and UHT milk treatment?",             "E"),
    ("How does homogenisation prevent cream separation in milk?",                "E"),
    ("What is the D-value in thermal processing of dairy products?",             "E"),
    ("How is skimmed milk powder manufactured in a dairy plant?",                "E"),
    ("What is a clean-in-place system in dairy processing?",                     "E"),
    ("How does a plate heat exchanger pasteurise milk?",                         "E"),

    # F — Quality Testing & Food Safety
    ("How do I test milk for adulteration with water?",                          "F"),
    ("What is the MBRT test and what does it measure?",                          "F"),
    ("What are the FSSAI fat content standards for full cream milk?",            "F"),
    ("How can urea adulteration in milk be detected?",                           "F"),
    ("What is the alkaline phosphatase test used for in dairy quality?",         "F"),
    ("What does HACCP mean and why is it important in dairy processing?",        "F"),
    ("How do I detect neutralizers like sodium bicarbonate added to milk?",      "F"),

    # G — Packaging, Distribution & Retail
    ("What is the shelf life of UHT milk stored at room temperature?",          "G"),
    ("How does aseptic packaging work for milk products?",                       "G"),
    ("What labelling information is required on milk packets under FSSAI?",      "G"),
    ("What is the difference between Tetra Pak and conventional milk pouches?",  "G"),
    ("How should packaged pasteurised milk be stored in retail shops?",          "G"),
    ("What is modified atmosphere packaging for cheese?",                        "G"),
    ("How does packaging protect milk from contamination during distribution?",  "G"),

    # H — Sustainability, Waste & By-products
    ("How can biogas be produced from dairy farm manure?",                       "H"),
    ("What are the uses of whey produced during paneer making?",                 "H"),
    ("How should effluent from a dairy plant be treated before discharge?",      "H"),
    ("What is the carbon footprint of producing one litre of milk?",             "H"),
    ("How can dairy farm manure be used as organic fertiliser?",                 "H"),
    ("What is the water footprint of milk production?",                          "H"),
    ("How can a dairy processing plant reduce its energy consumption?",          "H"),

    # I — Research & General Dairy Science
    ("What is the difference between A1 and A2 beta-casein milk?",              "I"),
    ("How is artificial intelligence used in modern dairy herd management?",     "I"),
    ("What are the latest trends in precision dairy farming?",                   "I"),
    ("How does climate change affect dairy production in tropical regions?",     "I"),
    ("What is the role of probiotics in dairy product development?",             "I"),
    ("What is precision fermentation and its application in dairy?",             "I"),
    ("What are the global trends in per capita milk consumption?",               "I"),
]


# -----------------------------------------------------------------------
# 27 queries for retrieval hit rate (3 per module)
# terms = key phrases that MUST appear together in at least one retrieved chunk
# -----------------------------------------------------------------------
RETRIEVAL_QUERIES = [
    # A
    {"query": "What are the signs and treatment of milk fever in dairy cows?",
     "module": "A", "terms": ["milk fever", "calcium"]},
    {"query": "How should a newborn calf be fed colostrum after birth?",
     "module": "A", "terms": ["colostrum", "calf"]},
    {"query": "What housing space does each dairy cow need in a free-stall barn?",
     "module": "A", "terms": ["stall", "cow"]},

    # B
    {"query": "What is the dry matter intake requirement for a lactating dairy cow?",
     "module": "B", "terms": ["dry matter", "intake"]},
    {"query": "How do I make good quality silage from green fodder?",
     "module": "B", "terms": ["silage", "fermentation"]},
    {"query": "What is rumen bypass protein and why is it important?",
     "module": "B", "terms": ["bypass", "protein"]},

    # C
    {"query": "What is the acceptable somatic cell count level in cow milk?",
     "module": "C", "terms": ["somatic cell", "count"]},
    {"query": "How is the California Mastitis Test performed on the farm?",
     "module": "C", "terms": ["mastitis", "test"]},
    {"query": "What is the correct pre-milking teat dipping procedure?",
     "module": "C", "terms": ["teat", "milking"]},

    # D
    {"query": "What is the correct storage temperature for raw milk after collection?",
     "module": "D", "terms": ["temperature", "milk"]},
    {"query": "How does a bulk milk cooler work to chill collected milk?",
     "module": "D", "terms": ["bulk milk", "cool"]},
    {"query": "How long can raw milk be stored safely before it spoils?",
     "module": "D", "terms": ["raw milk", "storage"]},

    # E
    {"query": "What temperature and time are used in HTST pasteurisation of milk?",
     "module": "E", "terms": ["HTST", "pasteurisation"]},
    {"query": "What is a clean-in-place system and how does it clean dairy equipment?",
     "module": "E", "terms": ["clean", "CIP"]},
    {"query": "How is UHT milk processed to achieve long shelf life?",
     "module": "E", "terms": ["UHT", "temperature"]},

    # F
    {"query": "How can water adulteration in milk be detected using a lactometer?",
     "module": "F", "terms": ["lactometer", "adulteration"]},
    {"query": "What are the FSSAI fat content standards for toned and full cream milk?",
     "module": "F", "terms": ["FSSAI", "fat"]},
    {"query": "What is the methylene blue reduction test for milk quality?",
     "module": "F", "terms": ["methylene blue", "MBRT"]},

    # G
    {"query": "How long does UHT milk last without refrigeration?",
     "module": "G", "terms": ["UHT", "shelf life"]},
    {"query": "How does aseptic packaging preserve milk products?",
     "module": "G", "terms": ["aseptic", "packaging"]},
    {"query": "What mandatory labelling is required on milk packets sold in India?",
     "module": "G", "terms": ["label", "FSSAI"]},

    # H
    {"query": "How can biogas be generated from cow dung on a dairy farm?",
     "module": "H", "terms": ["biogas", "manure"]},
    {"query": "What are the options for treating dairy plant effluent?",
     "module": "H", "terms": ["effluent", "treatment"]},
    {"query": "How can whey from paneer and cheese production be utilised?",
     "module": "H", "terms": ["whey", "utilisation"]},

    # I
    {"query": "What is the difference between A1 and A2 milk protein?",
     "module": "I", "terms": ["A2", "casein"]},
    {"query": "How is artificial intelligence applied in dairy herd management?",
     "module": "I", "terms": ["artificial intelligence", "dairy"]},
    {"query": "What is precision fermentation and how does it relate to dairy?",
     "module": "I", "terms": ["fermentation", "protein"]},
]


# -----------------------------------------------------------------------
# 18 queries for RAGAS evaluation (2 per module)
# -----------------------------------------------------------------------
RAGAS_QUERIES = [
    {"query": "What are the signs of milk fever in dairy cows and how is it treated?",     "module": "A"},
    {"query": "What are the causes of difficult calving and how can it be prevented?",      "module": "A"},
    {"query": "How much dry matter should a 500 kg lactating dairy cow consume daily?",    "module": "B"},
    {"query": "What fodder crops are best for increasing milk production in dairy cows?",   "module": "B"},
    {"query": "What is the normal somatic cell count and what does a high count indicate?", "module": "C"},
    {"query": "How should milking equipment be cleaned to prevent milk contamination?",     "module": "C"},
    {"query": "At what temperature must raw milk be stored after collection from cows?",   "module": "D"},
    {"query": "What are the main causes of milk spoilage during farm-to-plant transport?", "module": "D"},
    {"query": "What temperature and holding time is used in HTST pasteurisation?",         "module": "E"},
    {"query": "How does homogenisation improve the quality of processed milk?",             "module": "E"},
    {"query": "How can water adulteration in milk be detected and quantified?",             "module": "F"},
    {"query": "What are the FSSAI standards for fat and SNF in full cream milk?",          "module": "F"},
    {"query": "What is the shelf life of UHT milk and what conditions affect it?",         "module": "G"},
    {"query": "What labelling requirements apply to packaged milk sold in India?",         "module": "G"},
    {"query": "How can biogas be produced from dairy farm manure?",                         "module": "H"},
    {"query": "What are the sustainable uses of whey from dairy processing?",              "module": "H"},
    {"query": "What is the difference between A1 and A2 milk?",                            "module": "I"},
    {"query": "How is artificial intelligence used to improve dairy herd management?",     "module": "I"},
]
