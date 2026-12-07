# Финальный контроль публичных заявлений VP4.1

## Вердикт

**Открытых Critical, Important или Minor findings в проверенных заявлениях не обнаружено.** README, PAGE_NOTE_RU и машинные квитанции согласованы с подтверждёнными результатами и границами проверки.

Контроль выполнен только чтением и сравнением JSON/хешей; тесты, упаковка, runtime и игра не запускались. В bb-public ничего не записывалось. Авторские игровые архивы повторно не собирались и не изменялись.

## Что сверено

- Два Windows build receipt имеют одинаковые 6 675 108 байт и SHA b526c936b446581c5fc0c3b7ebe661f00649d24f79533be7b78b236f0768fd2a. Оба содержат 18 входов с точными name/SHA из текущего manifest, 9 gameplay, 5 frameworks и 4 собственных модуля; сумма squirrel_files равна 551.
- Итоговые счётчики Linux и Windows совпадают: baseline14 — 60, joint17 — 219, joint18 — 226, missing-msu — 1. Заявленные числа равны фактической длине checks в JSON. В joint17/joint18 исполнены соответственно 147/148 файлов.
- Списки assertions, warnings и executed_members на двух ОС совпадают. Во всех трёх положительных сценариях ровно те же 19 warnings, что в baseline14.
- В обоих joint-сценариях есть 135 проверок прежнего набора, 65 случаев XBE и 16 явно обозначенных assertions о существующем ограничении Rosetta. README корректно указывает, что 65 и 16 входят в 219/226, а не прибавляются. Исправление RU-to-Off для уже переведённых объектов перков не обещается.
- Linux receipt прямо обозначает verified-script-export, raw_base_archives_verified_here=false: 15 входов имеют только provenance metadata, 3 новых имеют exact raw ZIP verification. Windows receipt обозначает verified-15-raw-archives и exact raw verification всех 18 входов. README не смешивает эти уровни доказательств.
- Обе ОС имеют source_closure_count=551 и SHA af354d9c7b828f75a05aaf543c1e2d9576db763a8a31c878e26be37136f9eaf5. Runner SHA в обеих квитанциях и verification совпадает: 9d915771331316dd63817f297b40de910b74f1d0c26263fbbeae8550e8bebe38.
- Хеши обеих integration receipts фактически совпадают с receipt_sha256 в verification.json.
- Текущий manifest SHA4913435bd4213c07666afc310b66fd904946a7a0a6a64de00a09fc43027d3d79 совпадает с source_manifest_sha256 и обоими package receipt. Его exact18 name/SHA/role contract не изменился: это отдельно сверено с literal EXPECTED_INPUTS сборщика.

## Границы заявлений

README:7 и PAGE_NOTE_RU:7 оставляют установку, нативный запуск, сохранение/холодную загрузку и полный перевод неподтверждёнными. verification содержит installed=false, native_verified=false, save_compatibility_verified=false, locale_complete=false и round_complete=false. Будущая нативная приёмка явно вынесена в отдельный план.

README:46 разделяет cloud script export и полные Windows ZIP. README:48 раскрывает смоделированные движковые службы; сведения о полном MSU и нативной игре не выдаются за результат скриптового стенда. Known Rosetta limitation описана прямо в README:28 и PAGE_NOTE_RU:5.

README:79 ограничивает откат восстановлением состава архива; artifact_inventory_rollback.installed_profile_rollback_tested=false в обеих сводных квитанциях. Безопасность удаления Druid/Necro из начатой кампании не обещана; полный цикл установки/отката остаётся будущей проверкой.

## Проверенный снимок

| Файл | SHA-256 |
|---|---|
| README.md | c69407093d07779ac32f5e04c245a19f6948ffe5997eb4b775a4128a63f074b5 |
| PAGE_NOTE_RU.md | a7811ade121ff2374aa9febd585fabb608b9c1cd4bdb475b15ff7a513e2a440d |
| verification.json | 47bf0feee923ddaaa821bc14cb22a56f682ef08e4e63949498fc92238d769ecb |
| evidence/package-windows.json | 15fb6f6ae42fa9275099924c06c9b762d786542a91abe667aa9af495a613742b |
| evidence/integration-linux.json | 916bbe16659edb86c28ec6e023b91c17b86b3e373917f7baeec741aae291d314 |
| evidence/integration-windows.json | 055cbc24edc8b3434381be8d404f81946d505101a4fbbf74f42c751e5f0d511c |

Это проверка согласованности публичных заявлений с представленными квитанциями, а не независимый повтор Windows-сборок, игровые испытания или системный аудит локальных операций. Изменения документов после перечисленных SHA требуют новой привязки заключения к версии.
