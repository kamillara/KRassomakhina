import json
import os

FIELDS = ("id", "date", "product", "volume", "destination", "transport", "status")

DICT_PATH = "dicts.json"

_DEFAULTS = {
    "products": [
        "АИ-92", "АИ-95", "АИ-100", "ДТ",
        "мазут М-100", "бензин-растворитель", "СУГ"
    ],
    "statuses": [
        "план", "погрузка", "в пути", "доставлено", "отменено"
    ],
    "transports": ["жд", "авто", "труба", "вода"]
}


def _load_dicts():
    if not os.path.exists(DICT_PATH):
        return {k: set(v) for k, v in _DEFAULTS.items()}

    with open(DICT_PATH, encoding="utf-8") as fh:
        raw = json.load(fh)

    return {k: set(v) for k, v in raw.items()}


DICTS = _load_dicts()

PRODUCTS = DICTS["products"]
STATUSES = DICTS["statuses"]
TRANSPORT = DICTS["transports"]


DATE_FMT = "%Y-%m-%d"


def add_reference(name, value):
    if name not in DICTS:
        raise KeyError(f"нет такого справочника: {name!r}")

    if value in DICTS[name]:
        return False

    DICTS[name].add(value)

    with open(DICT_PATH, "w", encoding="utf-8") as fh:
        json.dump(
            {k: sorted(v) for k, v in DICTS.items()},
            fh,
            ensure_ascii=False,
            indent=2
        )

    return True


def remove_reference(name, value, reg):
    if name not in DICTS:
        raise KeyError(f"нет такого справочника: {name!r}")

    if value not in DICTS[name]:
        return False

    if name == "products":
        used = reg.by_product.get(value)

    elif name == "statuses":
        used = reg.by_status.get(value)

    elif name == "transports":
        used = any(
            rec["transport"] == value
            for rec in reg.records.values()
        )

    if used:
        raise ValueError(
            f"нельзя удалить {value!r}: значение используется в отгрузках"
        )

    DICTS[name].remove(value)

    with open(DICT_PATH, "w", encoding="utf-8") as fh:
        json.dump(
            {k: sorted(v) for k, v in DICTS.items()},
            fh,
            ensure_ascii=False,
            indent=2
        )

    return True


def make_shipment(shipment_id, date, product, volume, destination,
                  transport, status):

    if product not in PRODUCTS:
        raise ValueError(f"нефтепродукт не из справочника: {product!r}")

    if status not in STATUSES:
        raise ValueError(f"статус не из справочника: {status!r}")

    if transport not in TRANSPORT:
        raise ValueError(f"транспорт не из справочника: {transport!r}")

    if not (0 < volume <= 100_000):
        raise ValueError(f"объём вне диапазона (0; 100000]: {volume}")

    return {
        "id": int(shipment_id),
        "date": date,
        "product": product,
        "volume": float(volume),
        "destination": destination.strip(),
        "transport": transport,
        "status": status
    }
