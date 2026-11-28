"""
FoodGuard Punjab Agricultural & Commodity Taxonomy Matrices.
Provides:
1. PUNJAB_GEOGRAPHIC_MATRIX: Canonical 36 Punjab Districts & Sub-Cities/Tehsils.
2. COMMODITY_KEYWORDS: Comprehensive semantic dictionary mapping culinary, regional,
   and multilingual food terms to official Punjab agricultural commodity titles
   (AMIS 136 items & PSBA Sahulat items).
"""

from typing import Dict, List


# ==============================================================================
# 1. Canonical 36 Punjab Districts & Sub-Cities Matrix
# ==============================================================================
PUNJAB_GEOGRAPHIC_MATRIX: Dict[str, List[str]] = {
    "Attock": ["Hasanabdal", "Hazro"],
    "Bahawalnagar": ["BahawalNagar", "Chistian", "Fortabas", "HaroonAbad", "Minchanabad"],
    "Bahawalpur": ["AhmadPurEast", "BahawalPur", "HasalPur", "Yazman", "Khairpurtamewali"],
    "Bhakkar": ["Bhakhar", "Kalurkot"],
    "Chakwal": ["Chakwal", "ChuaSaidanShah", "TalaGang"],
    "Chiniot": ["Chiniot", "Lalian"],
    "DGKhan": ["DGKhan", "KotChutta", "Taunsasharif"],
    "Faisalabad": ["ChackJhumra", "Faisalabad", "Jaranwala", "Summandri", "Mamunkanjan", "Tandlianwala"],
    "Gujranwala": ["AliPurChatta", "Eminabad", "Ghakhar", "Gujranwala", "Noshehrawirkan", "Qiladedarsingh", "Kamoke", "Wazirabad"],
    "Gujrat": ["Dinga", "Gujrat", "JalalPurJattan", "LalaMusa", "Sraialamgir"],
    "Hafizabad": ["Sukheke", "Hafizabad", "Pindibhattian"],
    "Jhang": ["Jhang", "Shahjewana", "Shorkot"],
    "Jhelum": ["Jhelum", "Pinanwal"],
    "Kasur": ["Chunian", "Kanganpur", "Kasur", "Khudian", "Kotradhakishan", "Patoki", "PhoolNagar"],
    "Khanewal": ["Abdulhakim", "Jahanian", "KabirWala", "KachaKhu", "Khanewal", "MianChannu"],
    "Khushab": ["Jauharabad", "Mithatiwana", "Quaidabad"],
    "Lahore": ["Kotlakhpat", "Lahore", "Lahore(Singhpura)", "MultanRoadLahore", "Raiwind"],
    "Layyah": ["Fatehpur", "Layyah"],
    "Lodhran": ["DunyaPur", "Kahrorpacca", "Lodhran"],
    "MandiBahaudin": ["MandiBahaudin", "Malakwal"],
    "Mianwali": ["Mianwali", "Piplan"],
    "Multan": ["Multan", "Jalalpurpirwala", "ShujaAbad", "Qadirpurrawan"],
    "Muzaffargarh": ["Alipur", "KotAdu", "MuzafarGhar", "ShahrSultan"],
    "Nankana Sb.": ["Nankana", "Warberten", "Sanglahill"],
    "Narowal": ["Badomalhi", "Narowal", "Shakargarh"],
    "Okara": ["Basirpur", "Depalpur", "Havelilakha", "HujraShahmuqeem", "Okara", "RenalaKhurd"],
    "Pakpattan": ["ArifWala", "PakPattan"],
    "RahimYarKhan": ["Khanpur", "LiaqatPur", "RahimYarKhan", "SadiqAbad"],
    "Rajanpur": ["JamPur", "RajanPur"],
    "Rawalpindi": ["GujarKhan", "Rawalpindi"],
    "Sahiwal": ["Chichawatni", "Kassowal", "Sahiwal"],
    "Sargodha": ["Bhalwal", "Kotmoman", "Phularwan", "Sargodha", "Sillanwali"],
    "Sheikhupura": ["Farooqabad", "Mananwala", "Muridke", "Narangmandi", "Safdarabad", "Sheikhupura"],
    "Sialkot": ["Daska", "Pasroor", "Sambrial", "Sialkot"],
    "TTSing": ["Gojra", "Kamalia", "PirMahal", "TTSingh"],
    "Vehari": ["Burewala", "Mailsi", "Vehari"],
}


# ==============================================================================
# 2. Comprehensive Semantic Dictionary Mapping (AMIS & PSBA Taxonomy)
# ==============================================================================
COMMODITY_KEYWORDS: Dict[str, List[str]] = {
    # --------------------------------------------------------------------------
    # Vegetables with Multiple English / Regional / Urdu Names
    # --------------------------------------------------------------------------
    # Eggplant / Brinjal / Aubergine / Baingan
    "eggplant": ["Brinjal", "Eggplant", "Aubergine", "Baingan"],
    "eggplants": ["Brinjal", "Eggplant", "Aubergine"],
    "brinjal": ["Brinjal", "Eggplant", "Aubergine", "Baingan"],
    "brinjals": ["Brinjal", "Eggplant", "Aubergine"],
    "aubergine": ["Brinjal", "Eggplant", "Aubergine", "Baingan"],
    "aubergines": ["Brinjal", "Eggplant", "Aubergine"],
    "baingan": ["Brinjal", "Eggplant", "Aubergine"],
    "melongene": ["Brinjal", "Eggplant", "Aubergine"],

    # Okra / Lady's Finger / Bhindi / Gumbo
    "okra": ["Lady Finger", "Lady Finger/Okra (بھنڈی توری)", "Bhindi", "Okra"],
    "lady finger": ["Lady Finger", "Lady Finger/Okra (بھنڈی توری)", "Bhindi", "Okra"],
    "lady's finger": ["Lady Finger", "Lady Finger/Okra (بھنڈی توری)", "Bhindi", "Okra"],
    "ladies finger": ["Lady Finger", "Lady Finger/Okra (بھنڈی توری)", "Bhindi", "Okra"],
    "bhindi": ["Lady Finger", "Lady Finger/Okra (بھنڈی توری)", "Bhindi", "Okra"],
    "bhendi": ["Lady Finger", "Lady Finger/Okra (بھنڈی توری)", "Bhindi", "Okra"],
    "gumbo": ["Lady Finger", "Lady Finger/Okra (بھنڈی توری)", "Bhindi", "Okra"],

    # Zucchini / Courgette / Ghia Tori / Turai
    "zucchini": ["Zucchini", "Zucchini (گھیا توری)", "Courgette", "Ghia Tori"],
    "zucchinis": ["Zucchini", "Zucchini (گھیا توری)", "Courgette"],
    "courgette": ["Zucchini", "Zucchini (گھیا توری)", "Courgette", "Ghia Tori"],
    "courgettes": ["Zucchini", "Zucchini (گھیا توری)", "Courgette"],
    "summer squash": ["Zucchini", "Zucchini (گھیا توری)", "Courgette", "Pumpkin"],
    "ghia tori": ["Zucchini (گھیا توری)", "Zucchini", "Courgette"],
    "tori": ["Zucchini (گھیا توری)", "Zucchini", "Courgette"],
    "turai": ["Zucchini (گھیا توری)", "Zucchini", "Courgette"],
    "ridge gourd": ["Zucchini (گھیا توری)", "Zucchini"],
    "sponge gourd": ["Zucchini (گھیا توری)", "Zucchini"],

    # Swede / Rutabaga / Turnip / Shalgam
    "swede": ["Turnip", "Swede", "Rutabaga", "Shalgam"],
    "swedes": ["Turnip", "Swede", "Rutabaga"],
    "rutabaga": ["Turnip", "Swede", "Rutabaga", "Shalgam"],
    "rutabagas": ["Turnip", "Swede", "Rutabaga"],
    "swedish turnip": ["Turnip", "Swede", "Rutabaga"],
    "yellow turnip": ["Turnip", "Swede", "Rutabaga"],
    "turnip": ["Turnip", "Shalgam", "Swede", "Rutabaga"],
    "turnips": ["Turnip", "Shalgam", "Swede"],
    "shalgam": ["Turnip", "Swede", "Rutabaga"],

    # Coriander Leaves / Cilantro / Dhania
    "coriander": ["Coriander", "Coriander (دھنیا)", "Cilantro", "Dhania"],
    "coriander leaves": ["Coriander", "Coriander (دھنیا)", "Cilantro", "Dhania"],
    "cilantro": ["Coriander", "Coriander (دھنیا)", "Cilantro", "Dhania"],
    "chinese parsley": ["Coriander", "Coriander (دھنیا)", "Cilantro"],
    "dhania": ["Coriander", "Coriander (دھنیا)", "Cilantro"],
    "dhaniya": ["Coriander", "Coriander (دھنیا)", "Cilantro"],
    "kothmir": ["Coriander", "Coriander (دھنیا)", "Cilantro"],

    # Spring Onion / Scallion / Green Onion / Hara Pyaz
    "spring onion": ["Green Onion", "Spring Onion", "Scallion", "Hara Pyaz"],
    "spring onions": ["Green Onion", "Spring Onion", "Scallion"],
    "scallion": ["Green Onion", "Spring Onion", "Scallion", "Hara Pyaz"],
    "scallions": ["Green Onion", "Spring Onion", "Scallion"],
    "green onion": ["Green Onion", "Spring Onion", "Scallion", "Hara Pyaz"],
    "green onions": ["Green Onion", "Spring Onion", "Scallion"],
    "salad onion": ["Green Onion", "Spring Onion", "Scallion"],
    "leek": ["Green Onion", "Leek", "Onion"],
    "leeks": ["Green Onion", "Leek", "Onion"],
    "hara pyaz": ["Green Onion", "Spring Onion", "Scallion"],

    # Bell Pepper / Capsicum / Sweet Pepper / Shimla Mirch
    "bell pepper": ["Capsicum", "Capsicum (شملہ مرچ)", "Bell Pepper", "Sweet Pepper", "Shimla Mirch"],
    "bell peppers": ["Capsicum", "Capsicum (شملہ مرچ)", "Bell Pepper", "Sweet Pepper"],
    "capsicum": ["Capsicum", "Capsicum (شملہ مرچ)", "Bell Pepper", "Sweet Pepper", "Shimla Mirch"],
    "capsicums": ["Capsicum", "Capsicum (شملہ مرچ)", "Bell Pepper"],
    "sweet pepper": ["Capsicum", "Capsicum (شملہ مرچ)", "Bell Pepper", "Sweet Pepper", "Shimla Mirch"],
    "sweet peppers": ["Capsicum", "Capsicum (شملہ مرچ)", "Bell Pepper", "Sweet Pepper"],
    "green bell pepper": ["Capsicum", "Capsicum (شملہ مرچ)", "Bell Pepper"],
    "red bell pepper": ["Capsicum", "Capsicum (شملہ مرچ)", "Bell Pepper"],
    "yellow bell pepper": ["Capsicum", "Capsicum (شملہ مرچ)", "Bell Pepper"],
    "shimla mirch": ["Capsicum", "Capsicum (شملہ مرچ)", "Bell Pepper"],

    # Bitter Gourd / Bitter Melon / Karela
    "bitter gourd": ["Bitter Gourd", "Bitter Gourd (کریلا)", "Bitter Melon", "Karela"],
    "bitter gourds": ["Bitter Gourd", "Bitter Gourd (کریلا)", "Bitter Melon"],
    "bitter melon": ["Bitter Gourd", "Bitter Gourd (کریلا)", "Bitter Melon", "Karela"],
    "bitter melons": ["Bitter Gourd", "Bitter Gourd (کریلا)", "Bitter Melon"],
    "bitter squash": ["Bitter Gourd", "Bitter Gourd (کریلا)", "Bitter Melon"],
    "balsam pear": ["Bitter Gourd", "Bitter Gourd (کریلا)", "Bitter Melon"],
    "karela": ["Bitter Gourd", "Bitter Gourd (کریلا)", "Bitter Melon"],

    # Bottle Gourd / Calabash / Lauki / Kaddu
    "bottle gourd": ["Bottle Gourd", "Bottle Gourd (کدو)", "Kaddu", "Calabash", "Lauki", "Ghia"],
    "bottle gourds": ["Bottle Gourd", "Bottle Gourd (کدو)", "Kaddu", "Calabash", "Lauki"],
    "calabash": ["Bottle Gourd", "Bottle Gourd (کدو)", "Kaddu", "Calabash", "Lauki", "Ghia"],
    "calabashes": ["Bottle Gourd", "Bottle Gourd (کدو)", "Kaddu", "Calabash"],
    "lauki": ["Bottle Gourd", "Bottle Gourd (کدو)", "Kaddu", "Calabash", "Ghia"],
    "kaddu": ["Bottle Gourd (کدو)", "Kaddu", "Bottle Gourd", "Pumpkin"],
    "ghia": ["Bottle Gourd (کدو)", "Bottle Gourd", "Kaddu", "Lauki"],
    "dudhi": ["Bottle Gourd (کدو)", "Bottle Gourd", "Kaddu", "Lauki"],

    # Pumpkin / Squash / Halwa Kaddu
    "pumpkin": ["Pumpkin", "Squash", "Halwa Kaddu", "Kaddu"],
    "pumpkins": ["Pumpkin", "Squash", "Halwa Kaddu"],
    "squash": ["Pumpkin", "Squash", "Halwa Kaddu", "Zucchini (گھیا توری)", "Tinda Desi"],
    "winter squash": ["Pumpkin", "Squash", "Halwa Kaddu"],
    "butternut squash": ["Pumpkin", "Squash", "Halwa Kaddu"],
    "acorn squash": ["Pumpkin", "Squash", "Halwa Kaddu"],
    "halwa kaddu": ["Pumpkin", "Squash", "Kaddu"],

    # Plantain / Banana / Kela
    "plantain": ["Banana(DOZEN)", "Banana", "Plantain", "Kela"],
    "plantains": ["Banana(DOZEN)", "Banana", "Plantain"],
    "green banana": ["Banana(DOZEN)", "Banana", "Plantain"],
    "cooking banana": ["Banana(DOZEN)", "Banana", "Plantain"],
    "raw banana": ["Banana(DOZEN)", "Banana", "Plantain"],
    "banana": ["Banana(DOZEN)", "Banana", "Kela"],
    "bananas": ["Banana(DOZEN)", "Banana"],
    "kela": ["Banana(DOZEN)", "Banana"],

    # --------------------------------------------------------------------------
    # Other Essential Vegetables & Roots
    # --------------------------------------------------------------------------
    "potato": ["Potato Fresh", "Potato Store", "Potato", "Potato Sugar free"],
    "potatoes": ["Potato Fresh", "Potato Store", "Potato"],
    "aloo": ["Potato Fresh", "Potato Store", "Potato"],
    "alu": ["Potato Fresh", "Potato Store", "Potato"],
    "sweet potato": ["Sweet Potato(شکر قندی)", "Sweet Potato", "Yam"],
    "sweet potatoes": ["Sweet Potato(شکر قندی)", "Sweet Potato"],
    "yam": ["Sweet Potato(شکر قندی)", "Sweet Potato", "Yam"],
    "shakarkandi": ["Sweet Potato(شکر قندی)", "Sweet Potato"],

    "tomato": ["Tomato", "Tomato Fresh"],
    "tomatoes": ["Tomato", "Tomato Fresh"],
    "tamatar": ["Tomato", "Tomato Fresh"],

    "onion": ["Onion", "Onion Dry", "Onion Fresh"],
    "onions": ["Onion", "Onion Dry", "Onion Fresh"],
    "pyaz": ["Onion", "Onion Dry", "Onion Fresh"],

    "garlic": ["Garlic (China)", "Garlic (Local)", "Garlic"],
    "lehsan": ["Garlic (Local)", "Garlic (China)", "Garlic"],

    "ginger": ["Ginger(China)", "Ginger (Thai)", "Ginger"],
    "adrak": ["Ginger(China)", "Ginger (Thai)", "Ginger"],

    "spinach": ["Spinach", "Palak"],
    "palak": ["Spinach", "Palak"],

    "cauliflower": ["Cauliflower", "Phool Gobhi"],
    "phool gobhi": ["Cauliflower", "Phool Gobhi"],

    "cabbage": ["Cabbage", "Band Gobhi"],
    "band gobhi": ["Cabbage", "Band Gobhi"],
    "patta gobhi": ["Cabbage", "Band Gobhi"],

    "peas": ["Peas", "Green Peas", "Matar"],
    "matar": ["Peas", "Matar"],

    "radish": ["Radish", "Mooli"],
    "mooli": ["Radish", "Mooli"],
    "daikon": ["Radish", "Mooli"],

    "mongray": ["Mongray", "Moongre"],
    "moongre": ["Mongray", "Moongre"],
    "radish pods": ["Mongray", "Moongre"],

    "carrot": ["Carrot", "Carrot China", "Gajar"],
    "carrots": ["Carrot", "Carrot China"],
    "gajar": ["Carrot", "Carrot China"],

    "cucumber": ["Cucumber (Kheera)", "Cucumber", "Kheera"],
    "cucumbers": ["Cucumber (Kheera)", "Cucumber"],
    "kheera": ["Cucumber (Kheera)", "Cucumber"],

    "chili": ["Green Chilli", "Chilli", "Chilli Green", "Red Chilli Whole (Dry)"],
    "chilli": ["Green Chilli", "Chilli", "Chilli Green", "Red Chilli Whole (Dry)"],
    "green chilli": ["Green Chilli", "Chilli", "Chilli Green"],
    "green chili": ["Green Chilli", "Chilli", "Chilli Green"],
    "hari mirch": ["Green Chilli", "Chilli", "Chilli Green"],
    "red chilli": ["Red Chilli Whole (Dry)", "Chilli"],

    "tinda": ["Tinda Desi", "Tindian", "Tinda"],
    "tinda desi": ["Tinda Desi", "Tindian"],
    "apple gourd": ["Tinda Desi", "Tindian"],
    "indian squash": ["Tinda Desi", "Tindian"],

    "beetroot": ["Suger Beet(چقندر)", "Suger Beet", "Beetroot", "Chukandar"],
    "beet": ["Suger Beet(چقندر)", "Suger Beet", "Beetroot"],
    "sugar beet": ["Suger Beet(چقندر)", "Suger Beet", "Beetroot"],
    "chukandar": ["Suger Beet(چقندر)", "Suger Beet"],

    "cocoyam": ["Cocoyam(اروی)", "Cocoyam", "Arvi"],
    "taro": ["Cocoyam(اروی)", "Cocoyam", "Arvi"],
    "taro root": ["Cocoyam(اروی)", "Cocoyam", "Arvi"],
    "arvi": ["Cocoyam(اروی)", "Cocoyam", "Arvi"],
    "colocasia": ["Cocoyam(اروی)", "Cocoyam", "Arvi"],

    "fenugreek": ["Fenugreek(میتھی)", "Fenugreek", "Methi"],
    "methi": ["Fenugreek(میتھی)", "Fenugreek"],

    "mint": ["Mint(پودینہ)", "Mint", "Pudina"],
    "pudina": ["Mint(پودینہ)", "Mint"],

    "mustard greens": ["Mustard Greens(ساگ سرسوں)", "Mustard Greens", "Sarson"],
    "saag": ["Mustard Greens(ساگ سرسوں)", "Mustard Greens", "Sarson"],
    "sarson": ["Mustard Greens(ساگ سرسوں)", "Mustard seed"],

    "turmeric": ["Turmeric Whole(ثابت ہلدی)", "Turmeric", "Haldi"],
    "haldi": ["Turmeric Whole(ثابت ہلدی)", "Turmeric"],

    "water chestnut": ["Water chestnut(سنگھاڑا)", "Water chestnut", "Singhara"],
    "singhara": ["Water chestnut(سنگھاڑا)", "Water chestnut"],

    "green chickpeas": ["green chickpeas(چھولیا)", "green chickpeas", "Chholia"],
    "chholia": ["green chickpeas(چھولیا)", "green chickpeas", "Chholia"],
    "batho": ["Batho", "Bathua"],
    "bathua": ["Batho", "Bathua"],

    # --------------------------------------------------------------------------
    # Fruits
    # --------------------------------------------------------------------------
    "apple": ["Apple (Golden)", "Apple Kala Kullu (Pahari)", "Apple Kala Kullu (Madani)", "Apple (Ammre)", "Apple (Gatcha)", "Apple"],
    "apples": ["Apple (Golden)", "Apple Kala Kullu (Pahari)", "Apple"],
    "saib": ["Apple (Golden)", "Apple"],

    "guava": ["Guava", "Amrood"],
    "amrood": ["Guava", "Amrood"],

    "orange": ["Kinnow (100Pcs)", "Orange(100Pcs)", "Musambi(100Pcs)", "feutral early(100 Pcs)فروٹر", "Kinnow", "Orange"],
    "oranges": ["Orange(100Pcs)", "Kinnow (100Pcs)", "Orange"],
    "kinnow": ["Kinnow (100Pcs)", "Orange(100Pcs)", "Kinnow"],
    "mandarin": ["Kinnow (100Pcs)", "feutral early(100 Pcs)فروٹر", "Kinnow"],
    "tangerine": ["Kinnow (100Pcs)", "feutral early(100 Pcs)فروٹر", "Kinnow"],
    "malta": ["Orange(100Pcs)", "Kinnow (100Pcs)", "Musambi(100Pcs)"],
    "mosambi": ["Musambi(100Pcs)", "Orange(100Pcs)"],
    "musambi": ["Musambi(100Pcs)", "Orange(100Pcs)"],

    "grapefruit": ["Grapefruit(100Pcs)", "Grapefruit"],
    "pomegranate": ["Pomegranate(Kandhari)", "Pomegranate(Badana)", "Pomegranate Desi", "Pomegranate"],
    "anar": ["Pomegranate(Kandhari)", "Pomegranate(Badana)", "Pomegranate Desi"],

    "grape": ["Grapes (Other)", "Grapes Gola", "Grapes Sundekhani", "Grapes"],
    "grapes": ["Grapes (Other)", "Grapes Gola", "Grapes Sundekhani", "Grapes"],
    "angoor": ["Grapes (Other)", "Grapes Gola", "Grapes Sundekhani"],

    "mango": ["Mango(Chounsa)", "Mango(Sindhri)", "Mango(Desahri)", "Mango(Anwer Ratol)", "Mango (Malda)", "Mango Saharni", "Mango Desi", "Mango"],
    "mangoes": ["Mango(Chounsa)", "Mango(Sindhri)", "Mango(Desahri)", "Mango"],
    "aam": ["Mango(Chounsa)", "Mango(Sindhri)", "Mango"],

    "melon": ["Melon", "Sweet Musk Melon", "Sweet Musk Melon (Shireen)", "Kharbooza"],
    "melons": ["Melon", "Sweet Musk Melon"],
    "cantaloupe": ["Melon", "Sweet Musk Melon"],
    "honeydew": ["Sweet Musk Melon (Shireen)", "Melon"],
    "muskmelon": ["Sweet Musk Melon", "Melon"],
    "musk melon": ["Sweet Musk Melon", "Melon"],
    "kharbooza": ["Melon", "Sweet Musk Melon"],
    "garma": ["Sweet Musk Melon", "Melon"],

    "watermelon": ["Watermelon", "Tarbooz"],
    "tarbooz": ["Watermelon", "Tarbooz"],

    "dates": ["Dates (Aseel)", "Dates(Irani)", "Dates"],
    "date": ["Dates (Aseel)", "Dates(Irani)", "Dates"],
    "khajoor": ["Dates (Aseel)", "Dates(Irani)", "Dates"],

    "lemon": ["Lemon (Other)", "Lemon (Desi)", "Lemon (China)", "Lemon"],
    "lemons": ["Lemon (Other)", "Lemon (Desi)", "Lemon (China)", "Lemon"],
    "lime": ["Lemon (Desi)", "Lemon (Other)", "Lemon"],
    "limes": ["Lemon (Desi)", "Lemon (Other)", "Lemon"],
    "nimbu": ["Lemon (Desi)", "Lemon (Other)", "Lemon"],

    "peach": ["Peach", "Peach Special"],
    "peaches": ["Peach", "Peach Special"],
    "plum": ["Plum", "Aloo Bukhara"],
    "plums": ["Plum"],
    "apricot": ["Apricot Yellow", "Apricot White", "Apricot"],
    "apricots": ["Apricot Yellow", "Apricot White"],
    "pear": ["Pear", "Nashpati"],
    "pears": ["Pear", "Nashpati"],
    "jaman": ["Jaman", "Jamun"],
    "jamun": ["Jaman", "Jamun"],
    "persimmon": ["Persimmon(جاپانی پھل)", "Persimmon"],
    "japani phal": ["Persimmon(جاپانی پھل)", "Persimmon"],
    "jujube": ["jujube(بیر)", "jujube", "Ber"],
    "ber": ["jujube(بیر)", "jujube"],
    "coconut": ["Cocunut", "Coconut"],
    "papaya": ["Papaya(پپیتا)", "Papaya"],
    "sugarcane": ["sugarcane(گنڈیری)", "sugarcane"],
    "loquat": ["Loquat"],
    "strawberry": ["Strawberry"],
    "strawberries": ["Strawberry"],
    "lychee": ["Lychee"],

    # --------------------------------------------------------------------------
    # Grains, Pulses, Dairy & Meats
    # --------------------------------------------------------------------------
    "wheat": ["Wheat", "Atta", "Atta 10 kg"],
    "atta": ["Atta", "Wheat", "Atta 10 kg"],
    "flour": ["Atta", "Wheat", "Gram Flour (بیسن)"],
    "rice": ["Rice Basmati Super (New)", "Rice Basmati Super (Old)", "Rice Kainat (New)", "Rice Kainat Old", "Rice (IRRI)", "Paddy Basmati", "Rice"],
    "basmati": ["Rice Basmati Super (New)", "Rice Basmati Super (Old)", "Rice Basmati (385)", "Paddy Basmati"],
    "sugar": ["Sugar", "Jaggery (گڑ)", "Brown Sugar(شکر)"],
    "jaggery": ["Jaggery (گڑ)", "Sugar", "Brown Sugar(شکر)"],
    "gur": ["Jaggery (گڑ)", "Sugar"],
    "gram": ["Gram White Bareek", "Gram Black Bareek", "Gram Pulse(Bareek)", "Gram Flour (بیسن)", "Daal Chana"],
    "chana": ["Gram White Bareek", "Gram Black Bareek", "Gram Pulse(Bareek)", "Daal Chana", "Gram Flour (بیسن)"],
    "besan": ["Gram Flour (بیسن)", "Garam Flour (Basin)", "Gram Pulse(Bareek)"],
    "moong": ["Moong", "Moong Pulse Kori", "Daal Moong"],
    "mash": ["Mash", "Mash Pulse(local)", "Mash Pulse(Imported) washed", "Daal Mash"],
    "masoor": ["Masoor Whole(local)", "Masoor Pulse(local) Bareek", "Masoor Whole (Imported)", "Daal Masoor"],
    "dal": ["Daal Chana", "Daal Moong", "Daal Mash", "Daal Masoor", "Gram Pulse(Bareek)"],
    "daal": ["Daal Chana", "Daal Moong", "Daal Mash", "Daal Masoor", "Gram Pulse(Bareek)"],
    "lentil": ["Daal Chana", "Daal Moong", "Daal Mash", "Daal Masoor", "Gram Pulse(Bareek)"],
    "corn": ["Maize"],
    "maize": ["Maize"],
    "millet": ["Millet"],
    "barley": ["Barley(جو)", "Barley"],
    "mustard seed": ["Mustard seed", "Canola", "RapeSeed (Torya)"],
    "canola": ["Canola", "Mustard seed"],
    "sesame": ["Sesame(تل)", "Sesame"],
    "peanut": ["Groundnut"],
    "chicken": ["Chicken", "Broiler", "Chicken (Broiler)", "Poultry", "Chicken Meat"],
    "broiler": ["Chicken", "Broiler", "Chicken (Broiler)"],
    "beef": ["Beef", "Cow Meat", "Veal"],
    "mutton": ["Mutton", "Goat", "Lamb"],
    "fish": ["Fish", "Fish (Rahu)", "Fish Fresh"],
    "egg": ["Eggs", "Eggs (Farm)", "Egg"],
    "eggs": ["Eggs", "Eggs (Farm)", "Egg"],
    "oil": ["Cooking Oil", "Ghee"],
    "ghee": ["Ghee", "Cooking Oil"],
    "milk": ["Milk"],
}
