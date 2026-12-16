"""Тесты без pytest: только assert и счётчик пройденных.

Запуск: python test_dispatch.py
"""

import os

from models import make_shipment, add_reference, PRODUCTS
from storage import Registry
from search import multi, by_product, by_status
from sorting import sort_ids, sort_by_keys
from report import summary


TEST_JSON = "shipments_test.json"

# Подготовка чистого тестового реестра
if os.path.exists(TEST_JSON):
    os.remove(TEST_JSON)

reg = Registry(TEST_JSON)

_demo = [
    ("2026-10-05", "АИ-92", 2400, "НПЗ Омск", "жд", "доставлено"),
    ("2026-11-02", "ДТ", 5100, "Станция Войновка", "жд", "в пути"),
    ("2026-11-18", "АИ-95", 1800, "НПЗ Омск", "авто", "погрузка"),
    ("2026-11-20", "мазут М-100", 7300, "Порт Приморск", "вода", "план"),
    ("2026-11-25", "СУГ", 900, "ГНС Челябинск", "авто", "план"),
]

for date, product, volume, dest, transport, status in _demo:
    rec = make_shipment(
        reg.next_id(), date, product, volume, dest, transport, status
    )
    reg.add(rec)


results = []


def raises(exc, fn):
    """Проверяет, что функция вызывает ожидаемое исключение."""
    try:
        fn()
    except exc:
        return
    except Exception as other:
        raise AssertionError(
            f"ожидался {exc.__name__}, получен {type(other).__name__}"
        ) from other

    raise AssertionError(f"{exc.__name__} не поднят")


def check(name, fn):
    """Запускает один тест и сохраняет результат."""
    try:
        fn()
        results.append((name, True, ""))
    except AssertionError as exc:
        results.append((name, False, f"assert: {exc}"))
    except Exception as exc:
        results.append((name, False, f"{type(exc).__name__}: {exc}"))


# Тест 1. Поиск без критериев
def t01_multi_empty():
    ids = multi(reg)

    assert ids == set()
    assert isinstance(ids, set)


# Тест 2. Поиск по одному критерию
def t02_multi_one_criterion():
    ids = multi(reg, status="в пути")

    assert ids == by_status(reg, "в пути") == {2}
    assert multi(
        reg, status="в пути", date_from=None, date_to=None
    ) == ids


# Тест 3. Функция возвращает копию множества, а не сам индекс
def t03_copy_not_link():
    ids = by_product(reg, "АИ-92")
    ids.add(999)

    assert 999 not in reg.by_product["АИ-92"]
    assert reg.by_product["АИ-92"] == {1}


# Тест 4. Повторное пополнение справочника
def t04_add_reference_twice():
    if "Керосин ТС-1" not in PRODUCTS:
        assert add_reference("products", "Керосин ТС-1") is True

    assert "Керосин ТС-1" in PRODUCTS
    assert add_reference("products", "Керосин ТС-1") is False

    raises(KeyError, lambda: add_reference("no_such", "x"))


# Тест 5. Создание отгрузки после пополнения справочника
def t05_shipment_after_refill():
    rec = make_shipment(
        reg.next_id(), "2026-11-30", "Керосин ТС-1",
        1200, "НПЗ Омск", "жд", "план"
    )

    assert rec["product"] == "Керосин ТС-1"

    raises(
        ValueError,
        lambda: make_shipment(
            reg.next_id(), "2026-11-30", "бензин Б-70",
            100, "Омск", "жд", "план"
        )
    )


# Тест 6. Проверка границ объёма
def t06_volume_bounds():
    raises(
        ValueError,
        lambda: make_shipment(
            reg.next_id(), "2026-11-30", "АИ-92",
            0, "Омск", "жд", "план"
        )
    )

    raises(
        ValueError,
        lambda: make_shipment(
            reg.next_id(), "2026-11-30", "АИ-92",
            100_001, "Омск", "жд", "план"
        )
    )

    rec = make_shipment(
        reg.next_id(), "2026-11-30", "АИ-92",
        100_000, "Омск", "жд", "план"
    )

    assert rec["volume"] == 100_000


# Тест 7. Удаление последнего ID из индекса
def t07_delete_removes_index_key():
    assert reg.by_destination["Порт Приморск"] == {4}

    assert reg.delete(4) is True

    assert "Порт Приморск" not in reg.by_destination
    assert 4 not in reg.by_status["план"]
    assert reg.get(4) is None
    assert reg.delete(999) is False


# Тест 8. Сортировка по двум ключам
def t08_sort_two_keys_ties():
    assert sort_by_keys(
        reg, {3, 5}, "transport", "date"
    ) == [3, 5]

    assert sort_by_keys(reg, set(), "status", "date") == []
    assert sort_ids(reg, set()) == []


# Тест 9. Проверка неправильных ключей сортировки
def t09_bad_key_before_sort():
    snapshot = dict(reg.records)

    raises(
        ValueError,
        lambda: sort_by_keys(reg, reg.all_ids(), "product ")
    )

    raises(
        ValueError,
        lambda: sort_ids(reg, reg.all_ids(), "date ")
    )

    assert reg.records == snapshot


# Тест 10. Проверка сводки
def t10_summary_equal_groups():
    ids = reg.all_ids()
    s = summary(reg, ids)

    assert s["shipments"] == len(ids) == 5

    assert abs(
        sum(s["volume_by_product"].values())
        - sum(s["volume_by_status"].values())
    ) < 1e-9

    assert s["unique_destinations"] == 4


# Тест 11. Сохранение и повторная загрузка
def t11_save_load_roundtrip():
    reg.save()

    reg2 = Registry(TEST_JSON)

    assert reg2.records == reg.records
    assert reg2.by_product == reg.by_product
    assert reg2.by_status == reg.by_status


# Запуск тестов
tests = [
    t01_multi_empty,
    t02_multi_one_criterion,
    t03_copy_not_link,
    t04_add_reference_twice,
    t05_shipment_after_refill,
    t06_volume_bounds,
    t10_summary_equal_groups,
    t11_save_load_roundtrip,
    t07_delete_removes_index_key,
    t08_sort_two_keys_ties,
    t09_bad_key_before_sort,
]

for fn in tests:
    check(fn.__name__, fn)


passed = sum(1 for _, ok, _ in results if ok)

for name, ok, detail in results:
    print(
        f"{'ok   ' if ok else 'FAIL '} {name}"
        + (f" — {detail}" if detail else "")
    )
print(f"\n{passed} из {len(results)} пройдено")

if passed != len(results):
    raise SystemExit(1)
