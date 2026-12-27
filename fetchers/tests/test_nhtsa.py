import io
import zipfile
from datetime import date

from shelfrecall_fetchers.nhtsa import parse_recalls, read_seats


def row(model, kind="C", campaign="26C001000", make="ZORBEX BABY"):
    cells = [""] * 29
    cells[1:4] = campaign, make, model
    cells[7], cells[10], cells[15] = "Kwopel Juvenile Inc.", kind, "20260820"
    cells[19] = "Certain seats, model numbers ZX-100 and ZX-200, may come loose."
    cells[20], cells[21] = "A child may fall.", "Zorbex will send a free clip."
    return cells


def zipped(*rows):
    buffer = io.BytesIO()
    with zipfile.ZipFile(buffer, "w") as archive:
        archive.writestr("FLAT.txt", "\r\n".join("\t".join(cells) for cells in rows) + "\r\nbad\r\n")
    return buffer.getvalue()


def test_only_child_seats_are_read():
    rows = list(read_seats(zipped(row("RIDER"), row("TRUCK", kind="V"), row("WHEEL", kind="T"))))
    assert [cells[3] for cells in rows] == ["RIDER"]


def test_rows_of_one_campaign_become_one_recall():
    [recall] = parse_recalls([row("RIDER 35 LX"), row("RIDER 35 LX"), row("NEST")])
    assert recall.title == "Zorbex Baby car seats: Rider 35 LX, Nest"
    assert recall.recall_date == date(2026, 8, 20)
    assert recall.url == "https://www.nhtsa.gov/?nhtsaId=26C001000"
    assert recall.models == ["ZX-100", "ZX-200"]
    assert [product.name for product in recall.products] == ["Rider 35 LX", "Nest"]
    assert recall.makers == ["Zorbex Baby", "Kwopel Juvenile Inc."]
    assert recall.remedy == "Zorbex will send a free clip."


def test_codes_in_model_names_are_model_numbers():
    [recall] = parse_recalls([row("CHAPERONE E9L692L COWMOOF"), row("22-325 DTA"), row("MY RIDE 3-IN-1")])
    assert recall.models == ["ZX-100", "ZX-200", "E9L692L", "22-325"]
    assert recall.products[0].name == "Chaperone E9L692L Cowmoof"
    assert recall.products[2].name == "My Ride 3-in-1"


def test_a_long_list_of_models_is_shortened_in_the_title():
    [recall] = parse_recalls([row(name) for name in ("ONEA", "TWOB", "THREE", "FOUR", "FIVE")])
    assert recall.title.endswith("Onea, Twob, Three and 2 more")
    assert len(recall.products) == 5
