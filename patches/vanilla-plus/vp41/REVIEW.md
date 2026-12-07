# Независимое ревью RU overlay и приватного сборщика VP4.1

## Итог

**Принято для приватной передачи рецепта и дальнейшей изолированной проверки. Открытых Critical, Important или Minor замечаний в рассмотренной области нет.** Первоначальное Important замечание о приёме неполного custom manifest устранено и проверено отдельным инкрементальным ревью.

Reviewer: /root/build_vp41_mods. Ревью выполнялось только чтением файлов родительской задачи. Файлы под bb-public/patches/vanilla-plus/vp41 не изменялись. Авторские сборки Druid/Necro повторно не рассматривались и не выполнялись. Этот отчёт записан отдельно в каталоге reviewer.

## Проверенный финальный снимок

| Файл | SHA-256 |
|---|---|
| build.py | 1cf08d2e644cb836c1b738b7301445ca937ffe0267f4530a179cee9a04619eeb |
| test_build.py | a1ce307f68595ffa837834d5d0ad959638a2d622146cd81d8998075b184f4cd8 |
| manifest.json | 29e0048bf26afbb8d845d72d033c4672ce917d9da4800ddc549fd6d1fd1d782b |
| ru-fix/build.py | b8892a6e02f07793671a5826d132dfa83b9161e8466f1fc64212ac04bfbe7eb1 |
| ru-fix/scripts/!mods_preload/mod_bbru_vp41_ru.nut | 14ee6d9501403dcd37cf6354d66fc3cc1c63f885c414bd8b9ab7c3d79171d9c3 |

Все SHA независимо пересчитаны и совпали с замороженными значениями.

## Findings и закрытие замечания

### Critical

Нет.

### Important

Нет открытых. Первоначальный finding: старый public build_pack принимал любой непустой files с названием VP4.1, при этом README безусловно заявлял девять игровых модов и сохранение пятнадцати архивов VP4. Это позволяло неполному custom manifest получить обозначение полноценного профиля.

**Resolved в текущем снимке:** build.py:99 проверяет schema/profile, точную Original base, список ровно 18 входов, отсутствие duplicate/unknown имён и полное равенство name/SHA/role закреплённому контракту. build.py:117 читает manifest bytes один раз, валидирует и передаёт тот же snapshot private ZIP helper. main вызывает строгий public entrypoint (build.py:237). В report hash и вложенный input-manifest попадают те же проверенные байты (build.py:183,187). Contract независимо прочитан через AST и сопоставлен с frozen manifest: точное равенство 18 пар name/SHA/role.

### Minor

Новых замечаний нет.

## RU overlay

- Exact guards для Necro 0.5.2 и Rosetta 0.5.0, наличие и типы maps.ru, ids и strs проверены до изменения (overlay:8 и overlay:22).
- Точные key, English и прежняя Russian string закреплены (overlay:17). Обе существующие lookup-записи должны содержать ожидаемый старый RU.
- Единственная переданная Rosetta pair исправляет отсутствующий пробел после предложения в necro_raise_undead.Description (overlay:28). Текст других пар не меняется.
- Прочитана семантика Rosetta 0.5.0.add: эта pair обновляет ids[key] и strs[english], представляющие одно переводимое поле. Rules и active не изменяются. В overlay нет activate и gameplay hooks.
- Независимая упаковка RU source в памяти с параметрами ru-fix/build.py дала 1071 байт и SHA c20c96ea6b49f4c712feadefcfe210ea374e5555d2b4b30896fdef50bda91dfe. Результат совпал с manifest. Runtime/gameplay сценарии reviewer не запускал.

## Состав и сохранность профиля

- Manifest содержит 18 уникальных входов, из них 9 gameplay.
- Первые 15 пар имя+SHA независимо сравнены с VP4 manifest из Git commit 7a546ae237124f146efebff5d5f0232d60280d23: missing/changed отсутствуют.
- Добавлены только точный Druid SHA c8b43aa2716f7d7f9fd475ac3275588c42b8a2c0813fa44a3fc89dfd1a138e29, точный Necro SHA 3761f05593604756b9290d59895d2c4ef256c1c51e5ec32dcabc5c0ea8811987 и указанный RUzip.
- Private helper читает и проверяет каждый ZIP по SHA и упаковывает его raw bytes под mods/. Установки или удаления прежних игровых ZIP в коде нет. Existing output защищён начальной проверкой и exclusive xb при финальной записи.
- report жёстко содержит installed=false, native_verified=false, private_bundle=true. Frozen manifest также честно оставляет locale_complete, staged и round_complete ложными.
- README называет пакет частным кандидатом, перечисляет 9 модов и 15 сохранённых архивов, отделяет подготовку от запуска игры, полной русификации и установки на Deck. После strict admission эти утверждения согласованы с принимаемым составом.

## ZIP safety и notices

Проверки ZIP сравнивались с pinned VP4/build.py: input filenames/SHA,общий лимит 32 MB, expandedlimit, canonical paths, traversal, casefold, symlink, encryption, CRC, conflicting payload и exclusive output не ослаблены. Новая strict admission добавлена перед этим механизмом; прежние fixture tests теперь адресуют private helper.

Notices включаются как notices/SOURCE_NOTICES.md, notices/druid-0.5.2-LICENSE.txt и notices/necro-0.5.2-LICENSE.txt (build.py:202). Существование и отсутствие symlink проверяются до записи. Обе лицензии независимо сверены: SHA a55268d78040e2ed1e46215d611f6136e1a91438350c7008ee1e3dce7bdeba47, совпадают с автором.

## Проверки и доказательства

Прочитан evidence/package-tests-linux-strict-snapshot.log: 11 tests PASS. Это 9 низкоуровневых проверок ZIP и 2 проверки публичного контракта. Во втором contract-test отдельно охвачены missing, duplicate, extra, wrong hash, wrong role и wrong base; все вызывают ожидаемый отказ до доступа к отсутствующим входным архивам и оставляют output отсутствующим. Код тестов прочитан. Reviewer не переисполнял эти тесты и не создавал файлов в рабочей области родителя.

Собственные фактические проверки reviewer: SHA пяти файлов; exact 18 AST contract/manifest equality; сравнение 15 baseline name/SHA с pinned Git; чтение Rosetta.add semantics; RU ZIP в памяти SHA; SHA и типы notice files; diff неизменности ZIP safety.

## Границы заключения

Полный 18-input private ZIP в этом ревью не собирался; готовый итоговый пакет не предоставлялся для отдельного byte audit. Нативная игра, installed state, полная runtime-интеграция VP4 и реальные сценарии срабатывания guards не запускались. Успех 11 tests относится к прочитанному журналу родительской задачи, а не к независимому повторному запуску reviewer. Сравнение ZIP safety устанавливает отсутствие ослабления относительно pinned VP4, а не исчерпывающий аудит всех исторически унаследованных corner cases.

Заключение относится только к перечисленным SHA. Изменение кода после этого снимка требует новой привязки результата к версии.
