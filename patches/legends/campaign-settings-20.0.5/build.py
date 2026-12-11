#!/usr/bin/env python3
"""Extend the pinned Legends 20.0.5 Russian companion for new campaigns."""

import argparse
from copy import copy
from hashlib import sha256
from io import BytesIO
import json
from pathlib import Path
import re
from zipfile import ZIP_STORED, ZipFile


CORE_SHA = "be51343286471ebab7130a978e5282b0eec4ea878f8ea6836fb4fcd64759b3fe"
COMPANION_SHA = "d135a6517c7646f717aa8b0afe9a69ed1bfb68883b663a0c55ab29eef0378960"
REGISTERED = "mod_legends/register/modsettings.nut"
SETTINGS = "bbru/legends/settings_data.nut"
ENUM_UI = "ui/mods/bbru/legends_ru_settings.js"
CAMPAIGN = "Campaign Options"

TRANSLATIONS = {
    "WaterLevel": ("Вода на карте", "Количество воды на карте. По умолчанию 50."),
    "Snowline": ("Граница снегов", "Положение границы снегов. По умолчанию 85. Чем меньше значение, тем больше область снега."),
    "Settlements": ("Поселения", "Максимальное число поселений. По умолчанию 19. Генератор учитывает размер карты и обычное соотношение типов поселений. Минимальное расстояние между поселениями составляет 12 клеток."),
    "Factions": ("Фракции", "Максимальное число фракций. Фактическое число зависит от размера карты."),
    "GenderStatDifference": (
        "Характеристики по полу",
        "При включении запас выносливости женщин на 10 выше, а здоровье на 10 ниже.\n\n"
        "[u]Включено[/u]\nПол влияет на характеристики.\n\n"
        "[u]Только внешность[/u]\nПол влияет только на внешность.",
    ),
    "CommanderAvatarGender": (
        "Пол командира",
        "Пол командира в фиксированных происхождениях с собственным персонажем. "
        "Вариант «Случайно» использует значение поля «Женщины в отряде игрока, %».",
    ),
    "StackCitadels": ("Оснащённые цитадели", "Все цитадели получают полный набор пристроек при создании карты."),
    "AllTradeLocations": ("Все торговые постройки", "На карте будет минимум по одному зданию каждого торгового типа."),
}
ENUM_LABELS = {
    "GenderStatDifference": {"Enabled": "Включено", "Disabled (Cosmetic)": "Только внешность"},
    "CommanderAvatarGender": {"Random": "Случайно", "Male": "Мужчина", "Female": "Женщина"},
}
STRING = r'"(?:[^"\\]|\\.)*"'
REGISTRATION = re.compile(
    rf'^addNCSetting\(campaign, ::MSU\.Class\.\w+\("(?P<id>\w+)", .*, '
    rf'(?P<name>{STRING}), (?P<description>{STRING})\)\);$', re.MULTILINE,
)


def pinned_archive(path, expected):
    content = path.read_bytes()
    if sha256(content).hexdigest() != expected:
        raise ValueError(f"Unexpected input archive: {path.name}")
    return ZipFile(BytesIO(content))


def data_rows(registration):
    rows = {}
    for match in REGISTRATION.finditer(registration):
        key = match["id"]
        if key in TRANSLATIONS:
            if key in rows:
                raise ValueError(f"Repeated campaign registration: {key}")
            rows[key] = [
                CAMPAIGN, key, json.loads(match["name"]), json.loads(match["description"]),
                *TRANSLATIONS[key],
            ]
    if rows.keys() != TRANSLATIONS.keys():
        raise ValueError("Campaign settings registered by Legends have changed")
    return rows


def migrate_rows(source, rows):
    ids = "|".join(re.escape(key) for key in rows)
    pattern = re.compile(r'\["(?:Map Options|Campaign Options)",\s*"(' + ids + r')",')
    replaced = set()
    for match in reversed(list(pattern.finditer(source))):
        key = match.group(1)
        if key in replaced:
            raise ValueError(f"Repeated translation row: {key}")
        old, length = json.JSONDecoder().raw_decode(source[match.start():])
        if len(old) != 6:
            raise ValueError(f"Unexpected translation row shape: {key}")
        source = source[:match.start()] + json.dumps(rows[key], ensure_ascii=False) + source[match.start() + length:]
        replaced.add(key)
    added = [row for key, row in rows.items() if key not in replaced]
    return source + "\n::BBRULegends.SettingsData.Elements.extend(" + json.dumps(added, ensure_ascii=False) + ");\n"


def extend_enum_table(source, anchor, entries):
    if source.count(anchor) != 1:
        raise ValueError("The Settings UI table changed")
    new_rows = "".join(f"        {key}: {json.dumps(value, ensure_ascii=False)},\n" for key, value in entries.items())
    return source.replace(anchor, anchor + new_rows, 1)


def build(core_path, companion_path, destination):
    with pinned_archive(core_path, CORE_SHA) as core, pinned_archive(companion_path, COMPANION_SHA) as companion:
        rows = data_rows(core.read(REGISTERED).decode("utf-8-sig"))
        settings = migrate_rows(companion.read(SETTINGS).decode("utf-8-sig"), rows)
        ui = extend_enum_table(companion.read(ENUM_UI).decode("utf-8-sig"), "    var labelsById = {\n", ENUM_LABELS)
        contracts = {key: {"page": CAMPAIGN, "name": TRANSLATIONS[key][0], "values": list(labels)}
                     for key, labels in ENUM_LABELS.items()}
        ui = extend_enum_table(ui, "    var expectedById = {\n", contracts)

        updated = {SETTINGS: settings.encode(), ENUM_UI: ui.encode()}
        members = companion.infolist()
        if len(members) != len({member.filename for member in members}):
            raise ValueError("Duplicate members in Russian companion")
        result = BytesIO()
        with ZipFile(result, "w") as archive:
            for entry in members:
                body = updated.get(entry.filename)
                archive.writestr(copy(entry), companion.read(entry) if body is None else body, compress_type=ZIP_STORED)
        contents = result.getvalue()
    with ZipFile(BytesIO(contents)) as verified:
        if verified.testzip() is not None or verified.namelist() != [entry.filename for entry in members]:
            raise ValueError("Unexpected output member list or CRC")
    with destination.open("xb") as file:
        file.write(contents)
    return {"archiveSha256": sha256(contents).hexdigest(), "settings": len(rows),
            "enumChoices": sum(map(len, ENUM_LABELS.values())), "members": len(members)}


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("legends", type=Path)
    parser.add_argument("companion", type=Path)
    parser.add_argument("output", type=Path)
    args = parser.parse_args()
    print(json.dumps(build(args.legends, args.companion, args.output), ensure_ascii=False))


if __name__ == "__main__":
    main()
