# Воспроизведение приватных кандидатов VP4

Проверено 6 декабря 2026 года. Все команды работают локально внутри каталога `candidates`. Авторские `install` и `upload` не вызываются.

## Зафиксированные источники

Авторский репозиторий: https://github.com/Suor/battle-brothers-mods.git

| Мод | Стабильный тег | Commit | Авторские SOURCES | INCLUDES |
|---|---|---|---|---|
| Standout Enemies | standout-enemies-1.4.1 | 586a455ae52df5ca7c450dee0fa791afe3e64dd5 | scripts | нет |
| Retinue Promotions | retinue-ups-1.3.0 | 44c341f2ad7d9c72a16bf8eed68cbc34a3ca1b5c | gfx, retinue_ups, scripts, ui | levelup_changes |
| Accessory Companions fixed | ac-2.1 | 46d214cf3f375df56d791fa7cbb45a0dadbd4912 | gfx, scripts, ui | нет |

Для каждого мода используются `Makefile`, корневой `Makefile.common` и `_includes` из его собственного commit. Общий Makefile текущего `master` не подставляется. `source/locked-refs.json`, `source/provenance.json` и `logs/remote-tags.txt` сохраняют фиксацию источников. Веб-заголовки Nexus могут показывать устаревшие версии; версии кандидатов прочитаны из preloads точных тегов.

## Требования к локальной сборке

Нужны уже установленные Python 3.12+, Git, GNU Make, C++ compiler, Info-ZIP, Perl, ImageMagick `identify` и обычные утилиты Bash. Автоматической установки пакетов нет. Проверенное окружение записано в `toolchain/versions.json`: Python 3.12.16, zlib 1.3.2, GCC 14.2.0, Make 4.4.1, Git 2.56.1, Zip 3.0.

Локальные инструменты:

- Squirrel **3.0.7 stable, 64 bits**. У официального GitHub нет тега 3.0.7; его начальная история уже относится к 3.1. Использован официальный архив SourceForge: https://downloads.sourceforge.net/project/squirrel/squirrel3/squirrel%203.0.7%20stable/squirrel_3_0_7_stable.tar.gz
- SHA-256 исходного Squirrel: `c7c2548e2d2d74116303445118e197f585a3a5e6bde06fdfe668c05b1cb43fa2`.
- Сборка Squirrel: авторский `make sq64`, без `install`. Бинарник — `toolchain/squirrel-3.0.7/SQUIRREL3/bin/sq`; удобная ссылка — `toolchain/bin/squirrel`.
- Rosetta CLI: https://github.com/Suor/battle-brothers-rosetta.git, тег `0.5.0`, commit `dde98e99fd95ed0e7474a4328555144b4e913678`. Используется локальный `rosetta.py` в режиме проверки, без переводческих API, ключей и pip.
- stdlib для авторского standalone-теста Standout: https://github.com/Suor/battle-brothers-stdlib.git, тег `2.6`, commit `3dfaa3ae85462aeb0f5892d3475102ce5a1bd50e`.

`prepare_sources.py` проверяет уже имеющиеся источники; при отсутствии скачивает только эти точные теги и официальный архив, проверяет commit/hash и создаёт локальные ссылки. Полный новый bootstrap в пустом каталоге после написания сценария повторно не выполнялся. Его путь проверки существующего кэша фактически выполнен успешно; первоначальные скачивания и сборка инструмента выполнены отдельно и сохранены в журнале.

## Первичная сборка из подготовленного кэша

```bash
cd patches/vanilla-plus/vp4/candidates
PYTHONDONTWRITEBYTECODE=1 python3 prepare_sources.py
PYTHONDONTWRITEBYTECODE=1 python3 build_candidates.py
PYTHONDONTWRITEBYTECODE=1 python3 audit_paths.py
PYTHONDONTWRITEBYTECODE=1 python3 audit_languages.py
sha256sum -c SHA256SUMS
```

Эта последовательность рассчитана на отсутствие `work/build-a` и `work/build-b`. Сборщик создаёт исходную пару и прекращает работу, если целевой каталог уже существует. `audit_languages.py` читает именно `work/build-a`; после сборки с другим префиксом этот аудит нельзя считать проверкой новой пары. Файл `SHA256SUMS` содержит три ожидаемых хеша `dist/` из принятой сборки.

Для отдельного повторного запуска сборщика предусмотрен `python3 build_candidates.py --run-prefix verify`: он создаёт `work/verify-a`, `work/verify-b` и `verify-results.json`, не перезаписывая исходную пару. Параметр рассмотрен статически; фактические шесть авторских сборок относятся к исходной паре `build-a`/`build-b`. Языковой аудит выше не параметризован для `verify`.

Для воспроизведения в пустом каталоге достаточно перенести эти сценарии и документированные lock-файлы. `prepare_sources.py` и `build_candidates.py` вычисляют рабочий корень по собственному расположению; абсолютные `.git` worktree-ссылки из имеющегося кэша переносить не нужно. После bootstrap первоначальная команда — `python3 build_candidates.py`; она создаёт пару `build-a`/`build-b`. Инвентаризация фактических VP3 ZIP требует отдельно предоставленных `../support/vp3-exact/inputs` и `final-source/manifest.json`; сами три новых архива собираются без них.

## Что проверяет сборка

1. Создаётся новый sparse worktree точного commit. В `.env` задаются только локальные пути инструментов; `DATA_DIR` указывает на неиспользуемый `never-install`.
2. Запускается неизменённый авторский **`make zip`**. Он сам копирует `_includes` и запускает свои зависимости `check`/`test`/`check-compile`.
3. Standout компилирует Squirrel и выполняет свой standalone `test.nut`. У него **нет** Rosetta-check в авторском gate. Retinue и AC также запускают свои Rosetta-check и получили `Rosetta OK`. Наличие или отсутствие дополнительных авторских проверок определяется Makefile данного commit.
4. Успешный авторский ZIP сохраняется в исходном build-каталоге. Его содержимое не редактируется.
5. Создаётся канонический ZIP: сортировка имён, UTC-время pinned commit с точностью ZIP 2 секунды, права 0644/0755, удаление метаданных extra/comment, deflate level 9. Это меняет упаковку, но сохраняет каждый распакованный байт.
6. Повторяется сборка в другом чистом worktree. Совпадение SHA-256 и полного списка хешей членов обязательно; только после этого архив копируется в верхний `dist`.

Воспроизводимость доказана **дважды в данном Python/zlib-окружении**. Одинаковые bytes deflate между другими версиями zlib отдельно не обещаются; содержимое и source refs можно сверять независимо. Оригинальные author ZIP без нормализации не обязаны иметь одинаковые метаданные времени.

## Подтверждённые приёмы для будущих партий

- При монорепозитории с разными тегами модов брать общий Makefile и `_includes` из **того же commit**, что и мод. Проверка: сравнить HEAD/tag, tracked diff и конечные payload blobs.
- Проверять авторские `SOURCES` и `INCLUDES`, а не архивировать весь checkout. Проверка: независимое сравнение набора конечных файлов с Git blobs; generated includes должны воспроизводить авторскую замену `<mod_name>`.
- Не считать `NEW` Rosetta числом непереведённых игровых строк. Проверка: классифицировать динамические имена, общие шаблоны, служебные ID и тесты; подтверждать конкретный видимый путь.
- Разделять синтаксис, авторские тесты, интеграционный service harness и нативную игру. В отчёте каждому уровню давать собственный фактический статус.
- Для точного path audit сначала проверить SHA-256 входных ZIP по манифесту. Сравнивать также case-folded пути; общие директории не считать конфликтами. Нулевые пересечения не доказывают совместимость hooks и сохранений.
- При соседстве Rosetta-словарей сравнивать спорные строки в реальном полном baseline до и после нового overlay. Exact-пары могут раскрывать уже существующие рекурсивные `<name:t>` правила другого мода. Проверка: сохранить failing-пример, установить конкретный источник композиции и в новом явном контракте различать известный составной перевод, unchanged baseline и полностью неизвестный текст. Не обещать универсальное exact-only display поведение по одному лишь способу регистрации ключей.

