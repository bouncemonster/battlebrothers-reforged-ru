# Battle Brothers RU

Русские локализации Battle Brothers и отдельных модификаций. Original + DLC, Vanilla+, Reforged и Legends сохраняют собственные профили, инструкции и условия приёмки.

[Сайт проекта](https://bb-reforged-ru.pages.dev/) · [Документация](docs/README.md) · [Текущая очередь](docs/NEXT_ROUNDS.md) · [Журнал изменений](https://bb-reforged-ru.pages.dev/changelog/)

## Текущее состояние · 8 декабря 2026

Общее имя игрока — **Battle Brothers · Vanilla+**. Один ярлык открывает выбор профилей.

| Профиль | Установленный состав | Граница результата |
| --- | --- | --- |
| Original + DLC | Original 471 / ZoG 2.94 | Прежний Original 449 и его кампании сохранены отдельно |
| Vanilla+ | VP5, 16 архивов, восемь игровых дополнений | Доступен отдельный профиль; полная новая кампания VP5 не принята |
| Reforged | 0.9.3 / RF472, 3 867 пар Rosetta | Публичная бета 0.9.3-52 остаётся отдельным выпуском |
| Legends | 20.0.2 / assets 20.0.0 / RU 20.011 / модуль 0.2.10 | RU011 установлен; меню 1920×1080 и штатный выход подтверждены, новая кампания и все сценарии не подтверждены |

Кампании Legends 19.4.23 / RU031 остаются в прежнем профиле. Общий процент перевода всех четырёх сборок не измерен. [Текущая страница Legends](https://bb-reforged-ru.pages.dev/mods/legends/) отличает установленный профиль от публичной загрузки.

[Область правки страниц](docs/VANILLAPLUS_PAGES_20261208.md) · [Очередь](docs/NEXT_ROUNDS.md).

## Где искать исходники и доказательства

| Задача | Поддерживаемый источник |
| --- | --- |
| Изменение перевода или сборщика | `patches/` — собственные правки, рецепты, тесты и квитанции каждого продукта |
| Текущие версии и состояния | `site/product_catalog.json`; согласованная публичная сводка — `site/status.json` |
| Доставка и правила хранения | [DELIVERY_ROUNDS.md](docs/DELIVERY_ROUNDS.md) |
| Состав VP5 и игровые сценарии | [VANILLA_PLUS_GAMEPLAY_PLAN.md](docs/VANILLA_PLUS_GAMEPLAY_PLAN.md) |
| Следующие аддоны | [VANILLA_PLUS_NEXT_GAMEPLAY.md](docs/VANILLA_PLUS_NEXT_GAMEPLAY.md) |
| Полный перевод Legends | [Базовая карта до 031](docs/FULL_TRANSLATION_SCOPE.md) и [текущая очередь](docs/NEXT_ROUNDS.md) |
| Сайт | `site/`; все четыре существующих адреса и Steam-руководства сохраняются |
| История | `site/changelog/` и датированные recovery-документы; они не заменяют текущую очередь |

Приватные игровые пакеты, исходные архивы авторов, сохранения и подробные журналы остаются в рабочем хранилище проекта. Публичный репозиторий содержит собственные исходники и разрешённые материалы.

## Публичная бета Reforged 0.9.3

[Скачать ZIP перевода](https://github.com/bouncemonster/battlebrothers-reforged-ru/releases/download/v0.9.3-52/mod_bbru_reforged_ru-0.9.3-52.zip)

Самостоятельное дополнение Rosetta для Battle Brothers 1.5.2.3 и Reforged 0.9.3. Оно рассчитано на Windows и Steam Deck. В установочном архиве один файл локализации с русским словарём и техническими ключами. Оригинальные моды и зависимости скачиваются у авторов.

## Установка

1. Установите Reforged 0.9.3, его ресурсы и зависимости по [инструкции Battle Modders](https://github.com/Battle-Modders/mod-reforged/wiki/Installation-Guide). Для самого Reforged при первой установке начните новую кампанию.
2. Добавьте оригинальные ZIP [Rosetta 0.5.0](https://www.nexusmods.com/battlebrothers/mods/802?tab=files), [stdlib 2.6](https://www.nexusmods.com/battlebrothers/mods/676?tab=files) и [Modding Script Hooks](https://www.nexusmods.com/battlebrothers/mods/42). Оставьте также Modern Hooks из зависимостей Reforged. Оригинальный Modding Script Hooks нужен для версии stdlib 2.6, которая регистрируется через него.
3. В библиотеке Steam откройте **Battle Brothers → Управление → Просмотреть локальные файлы**. На Steam Deck откройте Steam в режиме рабочего стола. Найдите папку `data` внутри игры.
4. Закройте игру и положите в `data` архив перевода из раздела Releases **целым ZIP**. При обновлении удалите старый ZIP перевода и используйте исходные архивы модов. Запустите игру через Steam.

Этот выпуск переводит Reforged. Язык базовой игры определяется установленной локализацией. Совместимость со сторонними версиями перевода интерфейса зависит от их поддержки вашей версии игры.

## Благодарности

Overhype Studios за Battle Brothers, Battle Modders за Reforged, MSU Team за инструменты моддинга, Suor/hackflow за Rosetta и stdlib. Русский текст и техническая подготовка дополнения сделаны с использованием ИИ.
## Проверка

В словаре 3 133 правила. Все 7 970 сравнений со словарём 051 совпали в Squirrel с оригинальной Rosetta 0.5.0. Этот самостоятельный архив выпущен как бета.


## Проверка и публикация сайта

Из корня репозитория, Python 3.10+:

```sh
python3 -B tools/verify_project_state.py
python3 -B tools/test_project_state.py
```

Проверка включает существующий `tools/verify_reforged_catalog.py`: текущие кандидаты двух JSON, установленную версию Legends, три публикационные копии инструкции Original, маршруты и локальные ссылки сайта. Она не доказывает HTTP-публикацию, игровые сценарии или процент полного перевода.

Для Pages берётся полный `site/` одного проверенного коммита `main` плюс неизменённый ZIP из [выпуска v0.9.3-52](https://github.com/bouncemonster/battlebrothers-reforged-ru/releases/tag/v0.9.3-52), сверенный с `site/releases/SHA256SUMS.txt`. Порядок публикации и обратного чтения — в [правилах доставки](docs/DELIVERY_ROUNDS.md#публикация-статического-сайта).

## Подробная история

| Раунд | Сохранённый результат |
| --- | --- |
| [482](site/changelog/482.md) | Подзаголовок командира Legends026 |
| [483](site/changelog/483.md) | Доставка RF472 и городская подсказка |
| [484](site/changelog/484.md) | Четыре заголовка Legends027; исходная ошибка Const |
| [485](site/changelog/485.md) | Инструкция Original471 и доставка документов |
| [486](site/changelog/486.md) | Исправление Const в Legends028; открытые дефекты вёрстки |
| [487](site/changelog/487.md) | Каталог перков и доставка Legends029 |
| [488](site/changelog/488.md)–[489](site/changelog/489.md) | Подсказки предысторий и предметов, подготовка Legends031 |
| [490](site/changelog/490.md)–[491](site/changelog/491.md) | Подготовка VP3 и VP4 |
| [492](site/changelog/492.md) | Подготовка VP5 / Stronghold |
| [493](site/changelog/493.md) | Нормализация OFF+ и согласование текущего состояния |

[Восстановление 6 декабря](docs/RECOVERY_2026-12-06.md) · [Восстановление 7 декабря](docs/RECOVERY_2026-12-07.md). Их наблюдения сохранены с исходными границами проверки.
