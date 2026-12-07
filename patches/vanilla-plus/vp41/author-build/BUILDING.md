# Приватные кандидаты VP4.1: Druid и Necromancer

Проверено 7 декабря 2026 года. Все записи этой работы ограничены каталогом `vp41-candidates`. Выполнены четыре неизменённые авторские сборки `make zip`: по две из чистых worktree для каждого мода. Авторские `install`, `upload`, игровые сценарии и сама игра не запускались.

## Точные источники

Репозиторий автора: https://github.com/Suor/battle-brothers-mods.git

| Кандидат | Тег | Commit | Авторские SOURCES | INCLUDES |
|---|---|---|---|---|
| Proper Druid 0.5.2 | `druid-0.5.2` | `3b19f145c721e21de33740586cc2eeb8d13ed368` | brushes, gfx, druid, scripts, ui | пусто |
| Proper Necromancer 0.5.2 | `necro-0.5.2` | `b1e3905b20d0376315d86cedc14fa73c5bbf3432` | gfx, necro, scripts, ui | пусто |

Каждый кандидат использует свой `Makefile`, корневой `Makefile.common` и остальные исходники из собственного commit. Проверенные деревья находятся в `source/druid` и `source/necro`. `source/locked-refs.json`, `source/provenance.json` и `source/author-build-inputs.json` содержат точные refs, пути и хеши входных файлов.

Оба LICENSE совпадают: BSD-2-Clause, SHA-256 `a55268d78040e2ed1e46215d611f6136e1a91438350c7008ee1e3dce7bdeba47`. Полные notices скопированы без изменений в `notices/` и должны сопровождать архивы. Подробнее — `SOURCE_NOTICES.md`.

## Готовые архивы

| Архив | Размер | Файлов | SHA-256 |
|---|---:|---:|---|
| `dist/mod_druid_0.5.2.zip` | 381 675 байт | 52 | `c8b43aa2716f7d7f9fd475ac3275588c42b8a2c0813fa44a3fc89dfd1a138e29` |
| `dist/mod_necro_0.5.2.zip` | 167 618 байт | 40 | `3761f05593604756b9290d59895d2c4ef256c1c51e5ec32dcabc5c0ea8811987` |

Канонические архивы двух чистых сборок побайтно совпали. Весь набор файлов и каждый распакованный байт сверены с Git blobs соответствующего commit. Оригинальные авторские ZIP сохранены в `work/build-a/druid/druid`, `work/build-b/druid/druid`, `work/build-a/necro/necro` и `work/build-b/necro/necro`. Канонические копии каждой попытки находятся в `dist/build-a/` и `dist/build-b/`.

Нормализация сортирует имена, задаёт UTC timestamp закреплённого commit с точностью ZIP две секунды, Unix-права 0644 для файлов / 0755 для директорий, убирает extra/comment и применяет Python deflate level 9. Содержимое членов не меняется. Равенство сжатых байтов доказано в записанном Python/zlib-окружении; оно не обещается между произвольными версиями zlib.

## Локальные инструменты

Использованы уже имевшиеся Python 3.12.16, Git 2.56.1, GNU Make 4.4.1, GCC/G++ 14.2.0, Info-ZIP, Perl, ImageMagick 7.1.1-43, Bash и обычные утилиты. Пакетный менеджер и глобальная установка не использовались. Полные версии: `logs/host-tool-versions.log`, краткие: `toolchain/versions.json`.

- Squirrel **3.0.7 stable, 64 bits**. Официальный архив: https://downloads.sourceforge.net/project/squirrel/squirrel3/squirrel%203.0.7%20stable/squirrel_3_0_7_stable.tar.gz
- SHA-256 архива Squirrel: `c7c2548e2d2d74116303445118e197f585a3a5e6bde06fdfe668c05b1cb43fa2`.
- Перед запуском прочитаны все четыре Makefile из архива. Выполнен локальный `make sq64`, журнал — `logs/build-squirrel-3.0.7.log`.
- Runtime: `toolchain/squirrel-3.0.7/SQUIRREL3/bin/sq`, ссылка `toolchain/bin/squirrel`. SHA-256 бинарника: `a0380c59b28159b42b469cf9eeb8b1499c4e802e804395dcf666a9ccb20bb99a`.
- Rosetta CLI: https://github.com/Suor/battle-brothers-rosetta.git, tag `0.5.0`, commit `dde98e99fd95ed0e7474a4328555144b4e913678`.
- stdlib: https://github.com/Suor/battle-brothers-stdlib.git, tag `2.6`, commit `3dfaa3ae85462aeb0f5892d3475102ce5a1bd50e`.

Rosetta запускается только как локальный checker, без переводческих API. Авторский русский текст не редактировался.

## Воспроизведение

Для нового каталога перенесите `prepare_sources.py`, `build_candidates.py`, `audit_candidates.py`, `test_reuse_guards.py`, `SHA256SUMS`, `SOURCE_NOTICES.md` и каталог `notices/`. Все три сценария определяют корень по собственному расположению. Абсолютные `.git` worktree-ссылки из текущего кэша переносить не нужно: bootstrap создаёт собственные новые trees.

Сначала скачайте и проверьте только закреплённые исходники:

```bash
PYTHONDONTWRITEBYTECODE=1 python3 prepare_sources.py --sources-only
```

До выполнения Makefile прочитайте `source/druid/druid/Makefile`, `source/druid/Makefile.common`, `source/necro/necro/Makefile`, `source/necro/Makefile.common` и четыре Makefile под `toolchain/squirrel-3.0.7/SQUIRREL3`: корневой, `squirrel/Makefile`, `sqstdlib/Makefile`, `sq/Makefile`. Затем:

```bash
PYTHONDONTWRITEBYTECODE=1 python3 prepare_sources.py
PYTHONDONTWRITEBYTECODE=1 python3 build_candidates.py
PYTHONDONTWRITEBYTECODE=1 python3 audit_candidates.py
sha256sum -c SHA256SUMS
```

`prepare_sources.py` проверяет уже существующие refs и tracked-файлы, официальный hash Squirrel, каждый член распакованного source tree относительно pinned tar.gz и точный SHA проверенного Linux x86_64 runtime перед его запуском. Затем проверяются версия runtime и локальные ссылки инструментов. Неизвестный binary блокируется до исполнения и до обновления provenance; другой compiler/platform output требует отдельной проверки и не объявляется побайтно эквивалентным. Его путь проверки подготовленного кэша и режим `--sources-only` выполнены. Первоначальные fetch/extract и `make sq64` выполнены отдельно с сохранением журналов; полный bootstrap одним вызовом из нового пустого каталога отдельно не повторялся.

Сборщик отказывается перезаписывать существующую пару. Для новой пары в уже подготовленном каталоге:

```bash
PYTHONDONTWRITEBYTECODE=1 python3 build_candidates.py --run-prefix verify
PYTHONDONTWRITEBYTECODE=1 python3 audit_candidates.py --run-prefix verify
```

Фактические четыре авторские сборки относятся к `build-a` / `build-b`. Режим второго префикса документирован по коду и отдельно не выполнялся. Не запускайте Python с `-O`: в исходном рецепте сохранены проверки через `assert`.

## Фактически пройденные gates

Перед запуском прочитаны оба точных авторских Makefile и их общий Makefile. `.env` каждой сборки направляет stdlib/Rosetta на локальные инструменты; `DATA_DIR`, `SCRIPTS_DIR`, `LOG_FILE` указывают на неиспользуемые пути под этим же каталогом. `TMPDIR` также локальный. Наследуемые Make/bash startup overrides удаляются из окружения сборки.

`make zip` каждого мода фактически выполнил:

1. Компиляцию всех найденных `.nut` через Squirrel 3.0.7: `Syntax OK`.
2. Собственный `test.nut`: `Tests OK`.
3. Авторскую проверку PNG: `GFX OK`.
4. `rosetta -qc` по неизменённому словарю: `Rosetta OK`.
5. Создание единственного ZIP с точным ожидаемым именем.

Druid дополнительно напечатал `isPerkBlocked OK`, `perkBlockReason OK`, `beastformAllows OK`, `config OK`, `wolfChance OK`. Это проверки веток Nature/Beast, причин блокировки, ограничений экипировки, параметров Rage и кривой вероятности волка. Necro standalone-тест — только smoke загрузки stdlib/mocks/словаря; при отсутствии Rosetta его словарь сразу возвращает управление.

В четырёх полных журналах отсутствуют `failed N`, traceback и сообщения ошибок Squirrel. Это проверено отдельно от exit code, поскольку обработчик extraction-ошибок Rosetta может продолжить работу после предупреждения. Результаты сборок — `build-results.json`; отдельного аудита исходных/канонических ZIP и журналов — `build-audit.json`.

Словари в архивах совпадают с автором:

- `druid/rosetta_ru.nut`: `87f077ac1d202a28fde33a64f9327301a599ae0724298880dffd4a90b756b098`.
- `necro/rosetta_ru.nut`: `3fb20ffd323e53ef58c2359e5490466ad69b135fc563e1b3299a58d1688ec7cb`.

## Зависимости и граница результата

Оба тега требуют `mod_msu >= 1.6.0`, `stdlib >= 2.1` и регистрируются через Modern Hooks. Русские словари требуют присутствия Rosetta, но сами не объявляют минимум версии. Для сборки использованы stdlib 2.6 и Rosetta CLI 0.5.0.

Оба кандидата вызывают `MSU.asWeakTableRef`. Родительская проверка точного архива MSU 1.9.0 из VP4 подтвердила этот символ в `msu/utils/globals.nut`; SHA-256 member `b15f5cfe5f2420d8462a1b7aa1abd5a938ab7302892a1042f532aeca6707fbd0`. В этой сборочной задаче полный baseline не загружался и не запускался. Necromancer 0.5.3 не использован: его минимум stdlib 2.7 выходит за выбранный baseline 2.6.

Артефакты готовы для дальнейшего изолированного интеграционного теста. Нативные начало кампании, найм, summons, raise/possess/soul-link, сохранение/загрузка и реальный русский интерфейс этой работой не проверялись. Успех standalone gates не заменяет эти проверки.

## Подтверждённые приёмы

- Для тегов модов монорепозитория брать также общий Makefile из того же commit. Проверка: HEAD/tag, хеш Makefile и пустой tracked diff.
- При авторском `git ls-files --cached --others` собирать в новом чистом worktree. Проверка: точный набор payload относительно Git blobs; это исключает случайные untracked-файлы.
- Канонизировать только упаковку ZIP. Проверка: равенство member maps и каждого распакованного байта авторскому ZIP, затем равенство двух канонических архивов.
- Для локального author test задавать собственный `TMPDIR`. Проверка: все возможные make outputs и временные файлы лежат внутри выделенного каталога.
- Для Rosetta 0.5.0 проверять полный журнал на `failed N` и traceback вместе с `Rosetta OK`. Проверка: `audit_candidates.py`, журнал каждой попытки.
- Различать compile, author standalone tests, Rosetta extraction check, полную скриптовую интеграцию и нативную игру. Каждый уровень получает отдельный фактический статус.

## Независимое ревью и усиление повторной проверки

Статический обзор точных источников сохранён в `REVIEW_SOURCE.md`, первоначальный независимый обзор рецепта и всех десяти ZIP — в `REVIEW_BUILD.md`. После четырёх авторских сборок, по запросу родительской задачи, устранены оба замечания к повторному использованию рецепта:

1. `prepare_sources.py` сравнивает каждый файл и директорию из SHA-проверенного Squirrel tar.gz с существующим деревом. Все 80 исходных файлов проверяются побайтно. Existing runtime принимается только после этой проверки и совпадения с известным SHA Linux x86_64 runtime `a0380c59b28159b42b469cf9eeb8b1499c4e802e804395dcf666a9ccb20bb99a`. Неизвестный binary блокируется до исполнения `-v` и перезаписи provenance. Та же политика применяется к новому результату `make sq64`: другие compiler/platform outputs требуют отдельной верификации, равенство между платформами не обещается.
2. `audit_candidates.py` самостоятельно читает `SOURCES` из закреплённого Git Makefile, выводит ожидаемый набор имён из того же Git tree и сравнивает его с ZIP. Ожидаемые имена не берутся из прежнего build report; замена одного payload-файла другим при прежнем количестве и лишние directory entries отвергаются.

**Эти gates улучшены после авторских сборок. Четыре исходных author ZIP, два итоговых ZIP и первоначальные журналы make не изменены; make повторно не запускался.** Усиленные проверки применены к существующему комплекту.

Фактически выполнены четыре узкие проверки `test_reuse_guards.py`: исходный cache+binary принят; изменённая копия source-файла отвергнута; изменённая копия binary отвергнута без исполнения; реальный payload принят, а in-memory замена одного имени на README.md при прежнем количестве отвергнута. Временные копии создавались и удалялись только под собственным `work/`.

```bash
PYTHONDONTWRITEBYTECODE=1 python3 test_reuse_guards.py
```

Сохранены `logs/reuse-guards-tests.log` (4/4 PASS), `logs/reuse-cache-validation.log` (реальный cache принят) и `logs/reuse-artifact-audit.log` (четыре усиленных audit PASS). Финальные SHA ZIP остались прежними. Инкрементальное независимое ревью подтвердило закрытие обоих замечаний без blockers; результат — `REVIEW_REUSE_GUARDS.md`.
