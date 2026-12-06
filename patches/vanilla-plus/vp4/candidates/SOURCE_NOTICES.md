# Источники и уведомления об условиях использования

Это опубликованная сводка закрытого исходного аудита. Полные квитанции, исходные кэши, Squirrel COPYRIGHT и лицензии инструментов хранятся в личном контрольном пакете; инструменты и их бинарники здесь не распространяются. В этом каталоге опубликован `notices/Suor-BSD-2-Clause.txt`, относящийся к показанному исходному исправлению. Публичные итоговые проверки — [../verification.json](../verification.json).


Это приватная локальная подготовка, выполненная 6 декабря 2026 года. Публичная публикация, vendor redistribution или релиз сборки не выполнялись и данным отчётом не одобрены. Указанные ниже различия между Git и страницами Nexus сохранены как ограничение дальнейшего распространения, а не устранены предположением.

## Зафиксированная лицензия Git

Во всех трёх точных commits корневой `LICENSE` имеет один Git blob: `7e4e3416f8dd25996784be99c6f1dc6538ec8cb8`. Это BSD 2-Clause с уведомлением **Copyright (c) 2020–2025, Alexander Schepanovski, a.k.a. hackflow, a.k.a. Suor**. Полный текст сохранён в `notices/Suor-BSD-2-Clause.txt` без изменения. Лицензия требует сохранять copyright, условия и disclaimer в исходниках и сопровождающих материалах бинарного распространения.

Точные первичные источники:

- Standout: https://github.com/Suor/battle-brothers-mods/blob/586a455ae52df5ca7c450dee0fa791afe3e64dd5/LICENSE
- Retinue: https://github.com/Suor/battle-brothers-mods/blob/44c341f2ad7d9c72a16bf8eed68cbc34a3ca1b5c/LICENSE
- Accessory Companions fixed: https://github.com/Suor/battle-brothers-mods/blob/46d214cf3f375df56d791fa7cbb45a0dadbd4912/LICENSE

В каталогах этих трёх модов и `_includes/levelup_changes` дополнительных LICENSE/COPYING/NOTICE не найдено. Это не является самостоятельным доказательством происхождения каждого графического ассета. Авторские ZIP не изменены добавлением документов; уведомления приложены отдельно.

## Страницы авторов Nexus

| Источник | Наблюдавшиеся условия | Следствие для этой подготовки |
|---|---|---|
| https://www.nexusmods.com/battlebrothers/mods/331?file_id=5352 | Загрузка и изменения с указанием авторства; дополнительные ограничения AI modification/training и forks/parallel versions | Условия страницы шире Git LICENSE; публичный изменённый пакет не одобряется автоматически |
| https://www.nexusmods.com/battlebrothers/mods/681?file_id=5348&tab=requirements | Загрузка и изменения с указанием авторства; дополнительные ограничения AI modification/training и forks/parallel versions | Сохранить авторство; отдельно уточнить применимые условия перед публичным производным релизом |
| https://www.nexusmods.com/battlebrothers/mods/1054 | Запрет перезагрузки на другие сайты; изменения и использование ассетов требуют разрешения | Обнаружено явное расхождение с BSD в Git; публичный vendor repack не одобрен |
| https://www.nexusmods.com/battlebrothers/mods/314?BH=1 | Оригинальный Accessory Companions автора Vazl: перезагрузка с указанием авторства; изменения и использование ассетов разрешены | Оригинал не следует ошибочно описывать как закрытый; сохранить происхождение Vazl |

Страницы Nexus получены через индекс поиска; заголовки версий Standout/Retinue там отстают от выбранных Git-тегов. Они используются здесь для фиксации наблюдаемых notices, а не для определения собранной версии. Параметры URL сохранены в исходном виде для повторной проверки.

В README AC точного commit автор прямо указывает происхождение от **Accessory Companions by Vazl**. Кандидат — фиксированная vanilla-compatible ветка hackflow, не отдельный Legends port. Упоминание поддержки Reforged автором не означает добавление Reforged в Vanilla+.

## Инструменты сборки

- Squirrel 3.0.7: официальный source archive SourceForge; полный `COPYRIGHT` Alberto Demichelis сохранён в `notices/Squirrel-3.0.7-COPYRIGHT.txt`.
- Rosetta 0.5.0 и stdlib 2.6: авторские Git-репозитории Suor, точные commits в `source/provenance.json`; их LICENSE сохранены отдельно в `notices`.
- Системные GNU/Info-ZIP/ImageMagick/Python-инструменты не включены в игровые ZIP. Версии записаны в `toolchain/versions.json`.

Проверка условий не требует отправки сообщений авторам; сообщений никому не отправляли. При дальнейшем публичном релизе понадобятся конкретные разрешения или однозначное документирование применимых прав на его состав.

