# Legends 20.0.6 · перенос русской сборки

Сборщик принимает пять точных архивов. Основа будущего профиля состоит из нового русского ядра, исходных ресурсов автора 20.0.6 и отдельного русского модуля с точной проверкой зависимостей. Все 76 прежних русских ресурсов переносятся только при побайтном совпадении их исходной английской версии в 20.0.5 и 20.0.6. Два перевода событий «Беглых рабов» проходят прежнюю проверку литералов и дают те же проверенные байты. Остальные 4 466 членов нового ядра остаются авторскими, включая обе добавленные записи UI. Четыре PNG остаются только в авторском архиве ресурсов.

На стороне русского модуля меняются только три строки в `scripts/!mods_preload/zzz_bbru_legends20_ru.nut`. `mod.require` и последующая проверка установленного модуля теперь требуют точную пару `20.0.6 / 20.0.6`. Все проверки наличия, идентичности и версии MSU, Modern Hooks и Legends сохранены.

## Сборка

В репозитории откройте PowerShell в `patches/legends/release-port-20.0.6`. Команда использует уже проверенные входы рабочей копии. Требуется Python 3.11 или новее. Точные SHA-256, число членов и CRC проверяются до сборки.

```powershell
$artifact = 'J:/project/simundis/artifacts'
$author = Join-Path $artifact 'legends-upstream-20.0.6-20261213'
$pipeline = 'J:/project/battlebrothers-reforged-ru/runtime-verification-043/audit_482_legends_commander_20261206/public-source/patches/legends/camp-events-20.0.4-20.0.5/build.py'
$escaped = Join-Path $PWD '../escaped-slaves-20.0.5/translations.json'
$out = Join-Path $author 'ru-port-reproduction-r1'
py -3 -B .\build.py `
  --author-205 (Join-Path $artifact 'battle-brothers-legends205-20261211/official-legends-20.0.5.zip') `
  --ru-205 (Join-Path $artifact 'legends-origin-intros-20261211-r1/build-20.0.5/mod_legends-20.0.5-bbru-origin-intros-r1.zip') `
  --author-206 (Join-Path $author 'mod_legends-20.0.6.zip') `
  --assets-206 (Join-Path $author 'mod_legends-assets-20.0.6.zip') `
  --companion-205 (Join-Path $artifact 'simundis-deck-fleet-20261212-08d9/town-details/compact/mod_bbru_legends_ru-20.0.5-town-details-compact-r2.zip') `
  --pipeline $pipeline --escaped-data $escaped --out $out
if ($LASTEXITCODE -ne 0) { throw 'Legends build failed' }
```

Вместо `--out $out` можно указать `--verify-only`. В этом режиме все те же проверки, сборка ZIP и обратное чтение проходят в памяти. В режиме записи каталог результата должен быть новым. Создаются `mod_legends-20.0.6-bbru-r1.zip`, `mod_bbru_legends_ru-20.0.6-r1.zip`, временные исходники изменённых скриптов для приватной проверки и `build-receipt.json`. Точный авторский `mod_legends-assets-20.0.6.zip` используется без пересборки. В квитанции записаны хеши результатов и версия zlib. Сравнение полных хешей ZIP между машинами требует одинаковой версии zlib. Хеши содержимого членов сверяются независимо от этого.

## Офлайн-компиляция изменённых сценариев

Команды выполняются после сборки и используют тот же `$out`. Для приёмки нужны три исходника с новыми изменениями в этом переносе. Это два перевода событий и обновлённый preload. Расширенная проверка может пройти также по 76 перенесённым сценариям, которые совпадают с русскими членами прежней сборки побайтно. Вывод компилятора хранится отдельно от игровых ZIP.

```powershell
$compiler = 'J:/project/battlebrothers-reforged-ru/runtime-verification-043/audit_vp3_gameplay_20261206/vm-run2/sq.exe'
$compilerSha = '9c56f6d0961bd602fcf2cfaec045e8ad5bb1fda4eba774c8f119bc50ab42fc57'
if ((Get-FileHash -LiteralPath $compiler -Algorithm SHA256).Hash -ne $compilerSha) { throw 'Compiler pin differs' }
$receipt = Get-Content -Raw -LiteralPath (Join-Path $out 'build-receipt.json') | ConvertFrom-Json
$allMembers = @($receipt.compile_inputs.PSObject.Properties)
if ($allMembers.Count -ne 79) { throw 'Expected 79 changed Squirrel sources' }
$focus = @(
    'companion/scripts/!mods_preload/zzz_bbru_legends20_ru.nut',
    'core/scripts/events/events/legends/scenario/escaped_slaves/legend_slave_finds_company_event.nut',
    'core/scripts/events/events/legends/scenario/escaped_slaves/legend_slave_recovers_event.nut'
)
$members = @($allMembers | Where-Object { $_.Name -in $focus })
if ($members.Count -ne 3) { throw 'Expected all three new Squirrel sources' }
$compiled = Join-Path $out 'compiled'
$null = New-Item -ItemType Directory -Path $compiled -ErrorAction Stop
foreach ($member in $members) {
    $source = Join-Path (Join-Path $out 'compile-inputs') $member.Name
    $target = Join-Path $compiled ($member.Name + '.cnut')
    if ((Get-FileHash -LiteralPath $source -Algorithm SHA256).Hash -ne $member.Value) { throw "Input pin differs: $source" }
    $null = [IO.Directory]::CreateDirectory((Split-Path -Parent $target))
    & $compiler -c -o $target $source
    if ($LASTEXITCODE -ne 0 -or !(Test-Path -LiteralPath $target -PathType Leaf) -or !(Get-Item -LiteralPath $target).Length) {
        throw "Compilation failed: $source"
    }
}
```

Для расширенной компиляции перед созданием `$compiled` используйте `$members = $allMembers`. Выбирайте новую папку результата компиляции для отдельного прохода.

## Фактическая проверка

На точных пяти архивах Windows выполнены сборка в памяти, обратное чтение обоих ZIP и проверка CRC и содержимого всех членов. Приватная `in-memory-receipt.json` фиксирует статус `VERIFIED_IN_MEMORY`, хеши входов и результатов, 78 изменённых членов ядра и один изменённый член модуля, хеш оставленного в исходном виде архива ресурсов и хеши 79 сценариев, пригодных для дальнейшей локальной проверки. Архивы в этом проходе не записывались. На этапе проверки в памяти компиляцию Squirrel не выполняли. Результат следующего этапа с тремя компиляциями записан в [verification.json](verification.json). Установка, запуск, поведение хуков и совместимость существующих русских кампаний ещё не проверены. Установленный до этого Legends 20.0.5 сохраняет собственную папку сохранений.

## Фактический результат 13 декабря 2026 года

Владелец интеграции записал отдельные ZIP на Windows и перечитал их. Все пять входных архивов после сборки сохранили SHA-256. Три выбранных Squirrel-файла скомпилированы закреплённым `sq.exe`, каждый с кодом 0. Предыдущие 76 точных русских файлов заново не компилировались.

| Пакет | Байты | SHA-256 |
| --- | --- | --- |
| `mod_legends-20.0.6-bbru-r1.zip` | 5 567 478 | `80ba3499b76205401ef5532d230bc4d520ecc60ba5f79be3efc926d63ced1b54` |
| `mod_bbru_legends_ru-20.0.6-r1.zip` | 2 429 588 | `35af6961ba07d618091974e56fbaa3021fc743ab3e469a1cf828f33e64956f3e` |
| Авторский `mod_legends-assets-20.0.6.zip` | 399 386 084 | `1f89369a9884333393a024adb17a7dad7dce43bd7cb5c26b0179d2df2f4d1fdf` |

Статус — отдельный собранный кандидат. На Deck остаётся прежний Legends 20.0.5. Установка 20.0.6, загрузка кампании, игровые события и обычный выход ещё не проверены. Исходная квитанция сборщика сохраняет `squirrel_compilation=pending`, поскольку компиляция выполнена отдельным шагом; её фактический результат записан в `compile-three.json` и `integration-result.json` рядом с приватным кандидатом.
