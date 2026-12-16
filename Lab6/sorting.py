KEYS = {
    "id", "date", "product", "volume",
    "destination", "transport", "status"
}


def sort_ids(reg, ids, key="date", reverse=False):
    if key not in KEYS:
        raise ValueError(f"неизвестный ключ сортировки: {key!r}")

    return sorted(
        ids,
        key=lambda sid: reg.records[sid][key],
        reverse=reverse
    )


def sort_by_keys(reg, ids, *keys, reverse=False):
    # Проверяем все ключи до начала сортировки
    for key in keys:
        if key not in KEYS:
            raise ValueError(f"неизвестный ключ сортировки: {key!r}")

    # ID используется как дополнительный ключ
    # для одинаковых значений основных ключей
    keys = list(keys)

    if "id" not in keys:
        keys.append("id")

    return sorted(
        ids,
        key=lambda sid: tuple(
            reg.records[sid][key] for key in keys
        ),
        reverse=reverse
    )


def binary_search(reg, sorted_ids, key, target):
    # Бинарный поиск по уже отсортированному списку ID
    low = 0
    high = len(sorted_ids) - 1

    while low <= high:
        mid = (low + high) // 2
        mid_value = reg.records[sorted_ids[mid]][key]

        if mid_value == target:
            return sorted_ids[mid]

        if mid_value < target:
            low = mid + 1
        else:
            high = mid - 1

    return None
