"""Work out which words in the notices are brand names.

There is no brand field. But notices write ordinary words in lowercase ("the
crib") and names with a capital ("Graco"), so counting both tells them apart.
"""

import re
from collections import Counter
from collections.abc import Iterable

import psycopg

_HAZARD = r" Due to | Because | (?:That|Which) May | Produced Without | Imported |;|\("
_WORD = re.compile(r"[A-Za-z][A-Za-z'’]*[A-Za-z]")

# Capitalized in notices, but they don't identify a maker.
_NOT_BRANDS = set(
    """cpsc fsis usda announce announces recall recalls recalled inc llc ltd co corp corporation
    company companies group international industries enterprises usa us america american
    north china elite pro plus series amazon trading imports technologies technology
    design designs brands store stores products world super ii iii john
    led atv atvs utv utvs rov rovs tv dvd cd usb ac dc lp
    christmas halloween easter""".split()
)

# USDA notices copy labels in capitals, so ordinary food words look like names.
# Only used for USDA, since some of them are brands of other goods.
_FOOD_WORDS = set(
    """african aguja ahumada ahumado almonds americano andouille angosto angus antipasto applewood
    argentina argentino artisan arugula asada asado asian authentic bakery balsamic banquet bao
    basmati bbq beaters bianco bife biryani biscuit biscuits bitterballen blackened blanca blt
    bnls bolognese bolognia boudain bovino braised brats bratwurst brazil brazilian breadcrumbs
    breasts brisket broth bulgogi burgers burrata butcher cabbage caesar cajun calabresa
    calabrese caldo california calories canada canadian capocollo carcasses carnaza carne
    cauliflower cerdo cervelat cheeseburger cheesesteak cheesy chef chefs chicharron chien
    chipotle chives chop chops chowder chuleta clarias classica clod coarse coast colombia
    comestible condensed coney congelado coppa corned corte costilla costillas coxinha coxinhas
    crabmeat crackers cranberries creamy creole criollo crisp crisps crispy croquetas croquettes
    crouton crumbles crunchy cuba cuban cubana cubano cutlet cutlets december delicatessen
    dextrose diced dijon dill dinner dipped dipping dough dumpling eastern ecuador empanadas
    european express farmed farms farmstead fats flavorful flavour foods freshly fried fritter
    fritters georgia germany ginseng gouda gravy grillers guanciale guatemala gumbo gyoza halal
    hawaiian headcheese hock hog homemade hominy honduras hotdogs hueso huevo husks india
    imported italian italy jalapeno jalapenos jalepeno jamaica jamaican jambalaya jamon jams
    january japanese jerk jowl juices kebab kofta korea korean korma kroketten landjaeger lard
    lentil linguica linguine listeria loin loins lomo manteca margarita marinara marmalade mashed
    maws menudo mesquite mexico minced minis miscut mohinga monosaturated mortadela mozzarella
    myanmar nacho noodle noodles november nuggets october olives onions oranges organics oxtail
    oyster pangasius parma pasteurized pasties pastrami pasty pecans peeler penne peppered
    peppers pescado pesto philippines philly picada pickled pike pilaf pizzeria platanos pollo
    polska polysaturated porcini potatoes prem premium pride prime primo quiche raisins ranch
    rangoon refried ribeye riced rico rinds risotto romaine russian saffron salame salmonella
    salsa salted sambusa samosas saturated savory seared seasoned siluriformes silurifomes
    simmered sirloin skinless skins slaw smokehouse smothered sopressata soup soupe soupy south
    southwest spanish specialties spices spicey spicy starch steakhouse steaks steamed stewed
    stockyards streak streets striploin swiss taco taquito taquitos tenderized tenderloin tendons
    tennessee texas thai thar thighs tortellini tortilla tortillas traditionally tripe turmeric
    unstuffed valley veal veggie venison verde vermont vienna vietnam virginia wafers wagyu
    walnuts wasabi west whites wings wontons yakitori zuppa don san las los del con para""".split()
)

_COMPANY_ENDINGS = re.compile(
    r"(?:\s+(?:inc|llc|ltd|co|corp|corporation|company|group|international|industries|products|usa))+$"
)
_MAKER = (
    re.compile(r"\bRecalled by (.+)", re.IGNORECASE),
    re.compile(r"\bPrompts? (.+?) to Recall\b", re.IGNORECASE),
    re.compile(r"^(?:CPSC(?:,| and) )?(.+?)(?: Voluntarily| Expands?)? Recalls\b"),
    re.compile(r"^CPSC(?:,| and) (.+?) Announce"),
)


def normalize(text: str) -> str:
    """Lowercase, without punctuation. The matcher treats typed text the same way."""
    text = re.sub(r"['’®™]", "", text.lower())
    return " ".join(re.findall(r"[^\W_]+", text))


def find_common_words(texts: Iterable[str]) -> set[str]:
    lower: Counter[str] = Counter()
    capital: Counter[str] = Counter()
    for text in texts:
        for word in set(_WORD.findall(text)):
            (lower if word.islower() else capital)[normalize(word)] += 1
    return {
        word
        for word, count in lower.items()
        if count >= 2 and count >= 0.1 * capital[word]
    }


def _add_maker(brands: set[str], maker: str) -> None:
    name = _COMPANY_ENDINGS.sub("", normalize(maker))
    if name and len(name.split()) <= 4 and name not in _NOT_BRANDS:
        brands.add(name)


def find_brands(
    title: str, names: list[str], common: set[str], makers: Iterable[str] = (), food: bool = False
) -> set[str]:
    # What follows is the hazard or the shop, not the maker.
    title = re.split(rf"{_HAZARD}| Sold ", title, flags=re.IGNORECASE)[0]

    brands = {
        word
        for word in map(normalize, _WORD.findall(" ".join([title, *names])))
        if len(word) > (2 if food else 1)
        and word not in common
        and word not in _NOT_BRANDS
        and not (food and word in _FOOD_WORDS)
    }
    # Full company names catch brands made of ordinary words, like "Old Navy".
    for pattern in _MAKER:
        if match := pattern.search(title):
            # "Ohio Firm Recalls" names no one.
            if not re.search(r"\b(?:Firm|Establishment)$", match.group(1)):
                _add_maker(brands, match.group(1))
            break
    for maker in makers:
        _add_maker(brands, maker)
    return brands


def rebuild_words(connection: psycopg.Connection) -> None:
    """Index the words of every stored notice. The caller commits."""
    connection.execute("DELETE FROM recall_words")
    connection.execute("DELETE FROM word_counts")
    connection.execute(
        """
        INSERT INTO recall_words (recall_id, words)
        SELECT r.id,
               setweight(to_tsvector('english',
                   regexp_replace(r.title, %s, '', 'i') || ' ' ||
                   string_agg(p.name || ' ' || p.product_type, ' ')), 'A') ||
               setweight(to_tsvector('english', left(r.description, 600)), 'D')
        FROM recalls r JOIN recalled_products p ON p.recall_id = r.id
        GROUP BY r.id
        """,
        (f"({_HAZARD}).*",),
    )
    connection.execute(
        """
        INSERT INTO word_counts (word, notices)
        SELECT word, ndoc FROM ts_stat('SELECT words FROM recall_words')
        """
    )


def rebuild_brands(connection: psycopg.Connection) -> int:
    """Recalculate brands for every stored recall. The caller commits."""
    rows = connection.execute(
        """
        SELECT r.id, r.title, concat_ws(' ', r.description, r.hazard, r.remedy),
               array_agg(p.name), r.makers, r.source = 'fsis'
        FROM recalls r JOIN recalled_products p ON p.recall_id = r.id
        GROUP BY r.id
        """
    ).fetchall()
    common = find_common_words(text for _, _, text, *_ in rows)
    count = 0
    with connection.cursor() as cursor:
        cursor.execute("DELETE FROM common_words")
        cursor.execute("DELETE FROM recall_brands")
        with cursor.copy("COPY common_words (word) FROM STDIN") as copy:
            for word in common:
                copy.write_row((word,))
        with cursor.copy("COPY recall_brands (recall_id, brand) FROM STDIN") as copy:
            for recall_id, title, _, names, makers, food in rows:
                for brand in find_brands(title, names, common, makers, food):
                    copy.write_row((recall_id, brand))
                    count += 1
    return count
