# Совместный стенд VP5

Стенд принимает полный частный пакет с закреплённым SHA-256. Сначала извлекаются **15 архивов без нашего XBE RU**, выполняется базовый проход и сохраняются четыре результата Rosetta. Затем извлекаются все 16 архивов и выполняется итоговый проход. Входы VP4 сверяются с прежним манифестом; новая сборка не подменяет эти 15 ZIP.

Выполняются настоящие закреплённые Hooks и код дополнений. Bootstrap MSU ограничен настоящими registry/mod/settings/tooltips/keybinds; прочие сервисы и границы игры смоделированы. Это проверка сценариев, без запуска Battle Brothers, Coherent, кампании или сохранений. Регистрация JS не доказывает порядок его исполнения в игре.

Для расположения закрытых входов `private/` из README сборщика и Windows Squirrel 3.0.7:

```powershell
python patches/vanilla-plus/vp5/vm/run_compat.py --package private/BBRU_VanillaPlus_VP5.private.zip --package-sha256 9c67ffa6afaeec8a5f46c007df4c647356aac0a86069e9d7f3d48b58bbfb8bca --sq private/toolchain/sq.exe --sq-sha256 9c56f6d0961bd602fcf2cfaec045e8ad5bb1fda4eba774c8f119bc50ab42fc57 --node "C:/Program Files/nodejs/node.EXE" --corpus private/delivery_regression_cases.json --output private/vp5-vm
```

Корпус — прежние 65 закреплённых примеров XBE; он не публикуется вместе с авторскими текстами. Каталог результата должен отсутствовать. Сохранены исходные stdout/stderr и SHA исполненных файлов. Одного exit 0 Squirrel недостаточно: требуются завершающий PASS, отсутствие SUITE FAIL, ERROR, stderr и запроса завершения.

После общего прохода запускаются настоящие JS consumers бокового меню и обмена гарнизона с подменёнными DOM/RPC. Squirrel consumers проверяют `MoveAtoB`, два происхождения XBE и восстановление обработчиков фракций. [Фактические результаты](../verification.json).
