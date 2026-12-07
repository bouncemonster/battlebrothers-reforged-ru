# Независимое ревью двух усиленных проверок

Reviewer: /root/build_vp41_mods/review_build. Инкрементальное ревью выполнено только чтением; reviewer не запускал тесты, make, runtime или игру.

## Вердикт

Resolved: оба замечания закрыты. Блокирующих проблем в исправлениях нет. Готовность текущего комплекта к приватной передаче сохраняется.

## Проверка cache

prepare_sources.py проверяет SHA pinned tar.gz, содержимое каждого source-файла и наличие каталогов; symlink/unsafe paths отклоняются. Source verification предшествует принятию существующего binary. Точный известный SHA binary проверяется до -v и до обновления provenance, а также после новой компиляции. Неизвестный compiler/platform output явно блокируется. Reviewer независимо подтвердил все80 файлов и10 каталогов относительно tar.gz и точные hashes tar/runtime.

## Проверка member set

audit_candidates.py выводит expected member names из SOURCES точного авторского Git Makefile и Git tree того же commit. Прежний build report не задаёт expected set. Сравнивается полный набор имён canonical ZIP, включая лишние directory entries. Reviewer независимо подтвердил52/40 файлов итоговыхZIP по этимroots.

## Проверенная версия

- prepare_sources.py: 613042319a78ffe444ace76f4a71fd1a9f0ccf72fce343c59b1f2d5db9376418.
- audit_candidates.py: 614d123e5306aa4134dc8a6ff99c9657728f3b75770f4559736eaa52fc635eca.
- test_reuse_guards.py: a8dd7bbf905072adc77bc09c7afeb67fc21e43f7a15bd1cfd16c79c3cbb6913d.

Прочитанные четыре теста проверяют выявленные риски: принятие исходного cache; отказ изменённому source copy; отказ изменённому binary copy до исполнения; отказ same-count in-memory замене payload-файла на README.md. Журнал logs/reuse-guards-tests.log подтверждает4/4PASS. Повторный аудит logs/reuse-artifact-audit.log содержит4PASS с exact-member-set validation.

build_candidates.py, четыре author ZIP, два итоговых ZIP и первоначальные make-логи не изменены. Gates усилены после авторских сборок, без повторного make. Область заключения остаётся приватной сборочной/артефактной проверкой; нативная игра и полныйVP4baseline сюда не входят.
