# Независимое статическое ревью исходников

Reviewer: /root/build_vp41_mods/review_sources. Проверены точные деревья Druid 3b19f145c721e21de33740586cc2eeb8d13ed368 и Necro b1e3905b20d0376315d86cedc14fa73c5bbf3432. Ревью выполнялось только чтением; make, Squirrel и игра reviewer не запускал.

## Вердикт

Статических препятствий для локального неизменённого make zip не обнаружено при собственном TMPDIR и .env внутри каждого worktree. В цепочке zip → include/check → test/check-compile/check-gfx/Rosetta нет вызовов install, upload, сети или игры.

## Независимо подтверждено

- Druid: 52 payload-файла — brushes 2, gfx 26, druid 2, scripts 20, ui 2.
- Necro: 40 payload-файлов — gfx 20, necro 2, scripts 16, ui 2.
- Оба INCLUDES пусты; в ожидаемом payload нет i_*, symlink/executable/special Git modes; все 100644.
- HEAD/tag и LICENSE совпали; tracked diff пуст.
- LICENSE не входит в авторские SOURCES; требуется сопровождение полным notice.
- MSU.asWeakTableRef нужен обоим кандидатам.
- Druid standalone проверяет конфиг, ветки, лимиты экипировки и wolfChance. Necro standalone — только smoke загрузки, без исполнения игровых механик или runtime переводов.

## Условия приёма, реализованные сборкой и аудитом

- TMPDIR ограничен выделенной областью; compilers и mktemp не используют внешний temp.
- Проверяется единственное ожидаемое имя ZIP; это обнаруживает ранний выход ветки debug без архива.
- Неигнорируемые untracked из SOURCES исключаются чистым checkout и точным сравнением ZIP с Git blobs.
- Полные логи проверяются на failed N / traceback, а не только на exit code и Rosetta OK.
- Нативная совместимость, сохранения и полный baseline остаются отдельным уровнем проверки.
