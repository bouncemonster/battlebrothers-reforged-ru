# Независимое финальное ревью сборки

Reviewer: /root/build_vp41_mods/review_build. Ревью выполнялось только чтением; reviewer не запускал make, runtime, моды или игру и не изменял файлы.

## Вердикт

Текущий комплект готов к приватной передаче вместе с SOURCE_NOTICES.md и каталогом notices/. Critical и Important замечаний не обнаружено. Два Minor замечания ниже относятся к устойчивости повторных проверок рецепта; текущие артефакты по обоим критериям проверены отдельно.

## Проверенная версия рецепта

- build_candidates.py SHA-256 b0b82f6683f970a8e194c1a4865ee0934c7902e7024c6200be217ea46b547312.
- prepare_sources.py SHA-256 066f26668e7e425b82464ecd033690d8c29927c6a0cbf28183d1122941067f43.
- audit_candidates.py SHA-256 472bcb2dd03c9874f8b6688c9fe090ae462161ce5e3d8ffd3f4df5f585de30ed.

Этот раздел фиксирует первоначальный снимок ревью. После авторских сборок prepare_sources.py и audit_candidates.py усилены по дополнительному запросу родительской задачи; исходные ZIP и make-логи не менялись. Новая версия и проверки описаны ниже.

## Независимо подтверждено

- Оба source HEAD/tag и четыре clean build worktree имеют точные pinned commits; tracked diff пуст во всех шести деревьях.
- Все модовые Makefile, Makefile.common и LICENSE совпадают с закреплёнными Git blobs.
- Проверены все 10 ZIP: 4 author, 4 canonical, 2 final. CRC корректны, повторяющихся и небезопасных имён нет.
- Druid52/Necro40: точный набор payload относительно авторских SOURCES и каждый распакованный байт совпадают с Git blobs.
- Canonical build-a, build-b и final каждого мода побайтно одинаковы. Проверены сортировка, UTC-время commit, Unix0644 и отсутствие extra/comment.
- Все четыре полных журнала имеют Syntax OK, Tests OK, GFX OK, Rosetta OK, без traceback, failed N>0 и ошибок Squirrel/make.
- Авторские русские словари и обе сопроводительные лицензии неизменны.
- Rosetta0.5.0 и stdlib2.6 имеют exact refs и пустой tracked diff.
- SHA Squirrel tar.gz совпадает; все 80 обычных файлов распакованного source tree совпадают с tar.gz, включая четыре Makefile.
- Squirrel binary ELF64 имеет SHA a0380c59b28159b42b469cf9eeb8b1499c4e802e804395dcf666a9ccb20bb99a. Лог сохраняет локальную компиляцию make sq64 и предупреждения компилятора.
- Прочитанная цепочка make zip не вызывает install/upload/network/game. Фактические .env, TMPDIR, tool symlinks и worktree-ссылки ограничены выделенным каталогом.

## Первоначальные Minor — закрыты последующим изменением

1. prepare_sources.py проверяет SHA исходного Squirrel tar.gz, но при reuse не сверяет уже распакованные файлы с tar.gz. Существующий binary принимается по строке версии, затем его SHA перезаписывается в provenance. Для будущего reuse полезно проверять extracted source bytes и прежнюю provenance до обновления. В текущем комплекте reviewer отдельно подтвердил все80 source files и exact binary hash, поэтому это не blocker.
2. audit_candidates.py проверяет число файлов и каждый присутствующий Git blob, но самостоятельно не сравнивает полный ожидаемый набор имён из SOURCES. Эта проверка уже обязательна в build_candidates.py; reviewer независимо проверил полный набор всех текущих ZIP. Для использования audit_candidates.py отдельно от полного процесса полезно добавить самостоятельное exact-set сравнение.

## Границы заключения и решения исполнителя

- Нативные игровые сценарии и полный VP4 baseline вне сборочной задачи. Решение: оставить статус явно непроверенным; не запускать дополнительные игровые скрипты. Цена ошибочного расширения заключения — ложная гарантия игровой совместимости, поэтому такая гарантия не даётся.
- MSU1.9 asWeakTableRef проверен родительской задачей и обозначен именно как внешний результат; reviewer не имел точного MSU ZIP в собственной области.
- Полный bootstrap одним вызовом из пустого каталога и новый run-prefix не переисполнялись; документация фиксирует выполненные пути и не выдаёт остальные за проверенные.
- Reproducibility ZIP относится к записанному Python/zlib-окружению. Независимая пересборка binary Squirrel и другие платформы не проверялись.
- Код, пути и логи согласуются с bounded scope. Это не абсолютный системный аудит исторических изменений вне каталога.

## Последующее закрытие двух Minor

Оба замечания устранены после авторских сборок. prepare_sources.py SHA613042319a78ffe444ace76f4a71fd1a9f0ccf72fce343c59b1f2d5db9376418 проверяет каждый80 source file+directories pinned tar и exact известный LinuxruntimeSHA до исполнения. audit_candidates.py SHA614d123e5306aa4134dc8a6ff99c9657728f3b75770f4559736eaa52fc635eca независимо derive expectedmembernames из pinned Git+authorSOURCES. Четыре узких positive/negative проверки прошли; полные журналы находятся в logs/reuse-*.log. Повторный make не запускался, старые логи сохранены. Инкрементальное независимое ревью завершено: оба замечания resolved, blockers отсутствуют; см. REVIEW_REUSE_GUARDS.md.
