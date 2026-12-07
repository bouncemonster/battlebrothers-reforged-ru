# Узкое независимое ревью метаданных VP4.1

**Итог: изменение корректно; замечаний нет.** Оно меняет только описание среды и непроверенных областей в квитанции. Загрузка исходников, проверка ZIP/export, сценарии, assertions и критерии PASS не изменены.

## Проверенные версии

- Исходный замороженный runner: `/workspace/scratch/1a6d74ded98a/vp41-integration/run_integration.py`.
  SHA-256: `f2e515b6267721c1f4c8943d8c922c9083cd1d9c80a803d09351b42187683c56`.
- Новый runner: `/workspace/scratch/1a6d74ded98a/bb-public/patches/vanilla-plus/vp41/vm/run_integration.py`.
  SHA-256: `9d915771331316dd63817f297b40de910b74f1d0c26263fbbeae8550e8bebe38`.

Оба SHA подтверждены чтением файлов.

## Точная дельта

1. Импортирован стандартный модуль `platform`.
2. В receipt добавлен `host_platform: platform.system()`.
3. В `not_covered` общая формулировка `Windows or Deck runtime reproduction` заменена на `Steam Deck runtime reproduction`; запись `Raw VP4 ZIP validation in cloud export mode` добавляется только при `a.base_export`.

Механическая отмена только этих трёх замен **в памяти**, без записи файлов, полностью восстановила байты старого runner и его SHA `f2e515b6267721c1f4c8943d8c922c9083cd1d9c80a803d09351b42187683c56`. Иных изменений кода нет.

Единственный новый выполняемый вызов получает название ОС для receipt. Он не меняет команды Squirrel, входные данные, источники, очереди, тестовые сценарии или их оценки.

## Корректность двух режимов

| Режим | Полные исходные ZIP | Метаданные после изменения |
|---|---|---|
| `--base-export` | В этом запуске не проверяются; проверяются pinned export и script closure | `raw_base_archives_verified_here=false`; ограничение про raw ZIP остаётся в `not_covered` |
| `--base-inputs` | Каждый из 15 ZIP проверяется по закреплённому SHA, затем проверяется та же script closure | `raw_base_archives_verified_here=true`; неверное ограничение про отсутствие raw ZIP проверки не добавляется |

Эти аргументы по-прежнему находятся в обязательной взаимоисключающей группе. Поэтому условие `a.base_export` точно соответствует режиму источника.

Поле `host_platform` описывает ОС текущего запуска. Оно не утверждает запуск Battle Brothers. Флаги `native_verified`, `save_compatibility_verified`, `campaign_verified`, `ui_verified` и `installed` остаются `false`. Ограничение по Steam Deck также остаётся явным.

## Что дополнительно подтверждено чтением

Все семь остальных runtime-файлов побайтно совпадают между замороженным каталогом и новым `vp41/vm`:

- `base-lock.json`
- `harness.nut`
- `engine_vp41.nut`
- `checks_vp4.nut`
- `checks_curse.nut`
- `checks_xbe.nut`
- `checks_vp41.nut`

Прочитана уже существующая квитанция `/workspace/scratch/1a6d74ded98a/vp41-integration-final/runs/linux-final/receipt.json`. В ней:

- `host_platform=Linux`;
- `runner_sha256=9d915771331316dd63817f297b40de910b74f1d0c26263fbbeae8550e8bebe38`;
- режим `verified-script-export`, raw ZIP verification `false`;
- ограничение raw ZIP присутствует, формулировки Windows-or-Deck больше нет;
- `run_complete=true`, `harness_checks_pass=true`;
- числа проверок `60 / 219 / 226 / 1`;
- source closure `af354d9c7b828f75a05aaf543c1e2d9576db763a8a31c878e26be37136f9eaf5`.

## Граница этого ревью

Runner, Squirrel, тесты и игра повторно не запускались. Проверка была статической: diff, SHA, побайтовое сравнение и чтение существующего Linux receipt. Новый Windows receipt в рамках этого узкого ревью не проверялся; корректность raw-режима метаданных подтверждена неизменной логикой проверки ZIP и новым условием формирования `not_covered`.

Авторские ZIP, исходники, замороженный runner и новая версия в `bb-public` не изменялись. Единственный записанный файл — этот отчёт по запросу родительского агента.
