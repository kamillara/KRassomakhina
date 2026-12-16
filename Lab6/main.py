import argparse
import json
import os

from models import (
    make_shipment, add_reference, remove_reference, DICTS,
    PRODUCTS, STATUSES, TRANSPORT
)
from storage import Registry
from search import (
    by_product, by_destination, by_status,
    by_date_range, by_volume_range, multi
)
from sorting import sort_ids, sort_by_keys
from report import table, summary


def seed(reg):
    data = [
        ("2026-10-05", "АИ-92", 2400, "НПЗ Омск", "жд", "доставлено"),
        ("2026-11-02", "ДТ", 5100, "Станция Войновка", "жд", "в пути"),
        ("2026-11-18", "АИ-95", 1800, "НПЗ Омск", "авто", "погрузка"),
        ("2026-11-20", "мазут М-100", 7300, "Порт Приморск", "вода", "план"),
        ("2026-11-25", "СУГ", 900, "ГНС Челябинск", "авто", "план"),
    ]

    for date, product, volume, destination, transport, status in data:
        shipment = make_shipment(
            reg.next_id(), date, product, volume,
            destination, transport, status
        )
        reg.add(shipment)

    reg.save()


def ask(prompt):
    return input(prompt).strip()


def cmd_add(reg):
    try:
        date = ask("Дата (ГГГГ-ММ-ДД): ")
        product = ask(f"Продукт {sorted(PRODUCTS)}: ")
        volume = float(ask("Объём (т): "))
        destination = ask("Пункт назначения: ")
        transport = ask(f"Транспорт {sorted(TRANSPORT)}: ")
        status = ask(f"Статус {sorted(STATUSES)}: ")

        shipment = make_shipment(
            reg.next_id(), date, product, volume,
            destination, transport, status
        )

        reg.add(shipment)
        reg.save()
        print("Отгрузка добавлена.")

    except (ValueError, KeyError) as exc:
        print(f"Ошибка: {exc}")


def cmd_delete(reg):
    try:
        shipment_id = int(ask("ID отгрузки: "))

        if reg.delete(shipment_id):
            reg.save()
            print("Отгрузка удалена.")
        else:
            print("Отгрузка не найдена.")

    except ValueError:
        print("Некорректный ID.")


def cmd_edit(reg):
    try:
        shipment_id = int(ask("ID отгрузки: "))
        rec = reg.get(shipment_id)

        if rec is None:
            print("Отгрузка не найдена.")
            return

        print("Оставь поле пустым, если не нужно его менять.")

        fields = {}

        for field in (
            "date", "product", "volume",
            "destination", "transport", "status"
        ):
            value = ask(f"{field} [{rec[field]}]: ")

            if value:
                if field == "volume":
                    value = float(value)

                fields[field] = value

        if not fields:
            print("Изменений нет.")
            return

        if reg.edit(shipment_id, **fields):
            print("Отгрузка изменена.")

    except (ValueError, KeyError) as exc:
        print(f"Ошибка: {exc}")


def cmd_list_all(reg):
    ids = sort_ids(reg, reg.all_ids(), key="date")
    print(table(reg, ids))


def cmd_search(reg):
    print("Критерии поиска:")
    print("1. Продукт")
    print("2. Пункт назначения")
    print("3. Статус")
    print("4. Диапазон дат")
    print("5. Диапазон объёма")
    print("6. Несколько критериев")

    choice = ask("Выберите критерий: ")

    try:
        if choice == "1":
            ids = by_product(reg, ask("Продукт: "))

        elif choice == "2":
            ids = by_destination(reg, ask("Пункт назначения: "))

        elif choice == "3":
            ids = by_status(reg, ask("Статус: "))

        elif choice == "4":
            date_from = ask("Дата с: ")
            date_to = ask("Дата по: ")
            ids = by_date_range(reg, date_from, date_to)

        elif choice == "5":
            volume_from = float(ask("Объём от: "))
            volume_to = float(ask("Объём до: "))
            ids = by_volume_range(reg, volume_from, volume_to)

        elif choice == "6":
            product = ask("Продукт (Enter — пропустить): ")
            status = ask("Статус (Enter — пропустить): ")
            destination = ask("Пункт назначения (Enter — пропустить): ")

            volume_from = ask("Объём от (Enter — пропустить): ")
            volume_to = ask("Объём до (Enter — пропустить): ")

            ids = multi(
                reg,
                product=product or None,
                status=status or None,
                destination=destination or None,
                volume_lo=float(volume_from) if volume_from else None,
                volume_hi=float(volume_to) if volume_to else None
            )

        else:
            print("Неизвестный критерий.")
            return

        print(table(reg, sorted(ids)))

    except ValueError as exc:
        print(f"Ошибка: {exc}")


def cmd_sort(reg):
    print("Поля: id, date, product, volume, destination, transport, status")
    keys = ask("Введите поля сортировки через пробел: ").split()

    reverse = ask("По убыванию? (да/нет): ").lower() == "да"

    try:
        if len(keys) == 1:
            ids = sort_ids(
                reg, reg.all_ids(), key=keys[0], reverse=reverse
            )
        else:
            ids = sort_by_keys(
                reg, reg.all_ids(), *keys, reverse=reverse
            )

        print(table(reg, ids))

    except ValueError as exc:
        print(f"Ошибка: {exc}")


def cmd_summary(reg):
    result = summary(reg, reg.all_ids())

    print("Количество отгрузок:", result["shipments"])
    print("Уникальных пунктов назначения:", result["unique_destinations"])

    print("\nОбъём по продуктам:")
    for product, volume in result["volume_by_product"].items():
        print(f"{product}: {volume} т")

    print("\nОбъём по статусам:")
    for status, volume in result["volume_by_status"].items():
        print(f"{status}: {volume} т")


def cmd_export(reg):
    if not reg.records:
        print("Экспорт невозможен: реестр пуст.")
        return

    result = summary(reg, reg.all_ids())

    directory = os.path.dirname(os.path.abspath(reg.path))
    path = os.path.join(directory, "summary.json")

    with open(path, "w", encoding="utf-8") as file:
        json.dump(
            result,
            file,
            ensure_ascii=False,
            indent=2
        )

    print(f"Сводка сохранена в файл: {path}")


def cmd_add_ref(reg):
    name = ask("Справочник (products/statuses/transports): ")
    value = ask("Новое значение: ")

    try:
        added = add_reference(name, value)
    except KeyError as exc:
        print(f"Ошибка: {exc}")
        return

    print("добавлено" if added else "уже есть")


def cmd_remove_ref(reg):
    name = ask("Справочник (products/statuses/transports): ")
    value = ask("Значение для удаления: ")

    try:
        removed = remove_reference(name, value, reg)
    except (KeyError, ValueError) as exc:
        print(f"Ошибка: {exc}")
        return

    print("удалено" if removed else "такого значения нет")


def main():
    parser = argparse.ArgumentParser()
    parser.add_argument("--demo", action="store_true")
    parser.add_argument("--file", default="shipments.json")
    args = parser.parse_args()

    reg = Registry(args.file)
    reg.load()

    if args.demo and not reg.records:
        seed(reg)

    menu = {
        "1": ("Добавить отгрузку", cmd_add),
        "2": ("Удалить по ID", cmd_delete),
        "3": ("Реестр (все, сортировка по дате)", cmd_list_all),
        "4": ("Поиск по критериям", cmd_search),
        "5": ("Сортировка", cmd_sort),
        "6": ("Сводка", cmd_summary),
        "7": ("Пополнить справочник", cmd_add_ref),
        "8": ("Удалить значение из справочника", cmd_remove_ref),
        "9": ("Редактировать отгрузку", cmd_edit),
        "10": ("Экспорт сводки в summary.json", cmd_export),
        "0": ("Выход", None),
    }

    while True:
        print("\n=== Диспетчерская по отгрузке ===")

        for key, (title, _) in menu.items():
            print(f"{key}. {title}")

        choice = ask("Ваш выбор: ")

        if choice == "0":
            reg.save()
            print("Выход.")
            break

        if choice in menu:
            menu[choice][1](reg)
        else:
            print("Неизвестный пункт меню.")


if __name__ == "__main__":
    main()
