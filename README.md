# Battle Brothers RU

Русские локализации для Battle Brothers, Reforged и Legends. Vanilla+ — подборка аддонов и отдельных фиксов для оригинальной игры и DLC.

| Профиль | Текущий статус |
| --- | --- |
| [Original + DLC](https://bb-reforged-ru.pages.dev/mods/original/) | Закрытый Original 471 на ZoG 2.94. Установщик и откат проверены в Windows и SteamOS. |
| [Vanilla+](https://bb-reforged-ru.pages.dev/collections/vanilla-plus/) | Закрытый VP2 на Original 452. Установка и откат проверены в Windows и SteamOS. |
| [Reforged](https://bb-reforged-ru.pages.dev/mods/reforged/) | Публичная бета `0.9.3-52`. Закрытый RF472 прошёл файловый цикл в Windows и SteamOS. |
| [Legends](https://bb-reforged-ru.pages.dev/mods/legends/) | Закрытый Legends 026 (модуль 0.1.25) установлен на Steam Deck. В Coherent при 1920×1080 подзаголовок палатки командира показан полностью. Проверка 1280×800 остаётся открытой. |

[Сайт проекта](https://bb-reforged-ru.pages.dev/) · [Руководства в Steam](https://bb-reforged-ru.pages.dev/guides/steam/) · [Отдельные фиксы](https://bb-reforged-ru.pages.dev/fixes/) · [Журнал проекта](https://bb-reforged-ru.pages.dev/changelog/)

## Авторская правка Legends 026

[Исходник, рецепт сборки и границы проверки](patches/legends/commander-subtitle/README.md) · [Квитанция доставки](patches/legends/commander-subtitle/delivery-manifest.json) · [Результаты проверок](patches/legends/commander-subtitle/verification.json) · [Правила доставки и завершения раундов](docs/DELIVERY_ROUNDS.md)

Для подзаголовка палатки командира подготовлена более короткая русская строка. Точные байты модуля 026 воспроизведены независимой проверкой. На Steam Deck в Coherent при 1920×1080 виден полный подзаголовок, включая завершающую точку; это подтверждено независимым визуальным ревью. Установка, откат и повторная установка проверены. Раунд 482 доставлен с приёмкой подзаголовка при 1920×1080. Запрос 1280×800 во втором запуске не применился: игра осталась в 1920×1080, проверено только меню. Проверка экрана командира при 1280×800 остаётся отдельной задачей.

## Публичная бета Reforged 0.9.3

[Скачать ZIP перевода](https://github.com/bouncemonster/battlebrothers-reforged-ru/releases/download/v0.9.3-52/mod_bbru_reforged_ru-0.9.3-52.zip)

Самостоятельное дополнение Rosetta для Battle Brothers 1.5.2.3 и Reforged 0.9.3. Оно рассчитано на Windows и Steam Deck. В установочном архиве один файл локализации с русским словарём и техническими ключами. Оригинальные моды и зависимости скачиваются у авторов.

## Установка

1. Установите Reforged 0.9.3, его ресурсы и зависимости по [инструкции Battle Modders](https://github.com/Battle-Modders/mod-reforged/wiki/Installation-Guide). Для самого Reforged при первой установке начните новую кампанию.
2. Добавьте оригинальные ZIP [Rosetta 0.5.0](https://www.nexusmods.com/battlebrothers/mods/802?tab=files), [stdlib 2.6](https://www.nexusmods.com/battlebrothers/mods/676?tab=files) и [Modding Script Hooks](https://www.nexusmods.com/battlebrothers/mods/42). Оставьте также Modern Hooks из зависимостей Reforged. Оригинальный Modding Script Hooks нужен для версии stdlib 2.6, которая регистрируется через него.
3. В библиотеке Steam откройте **Battle Brothers → Управление → Просмотреть локальные файлы**. На Steam Deck откройте Steam в режиме рабочего стола. Найдите папку `data` внутри игры.
4. Закройте игру и положите в `data` архив перевода из раздела Releases **целым ZIP**. При обновлении удалите старый ZIP перевода и используйте исходные архивы модов. Запустите игру через Steam.

Этот выпуск переводит Reforged. Язык базовой игры определяется установленной локализацией. Совместимость со сторонними версиями перевода интерфейса зависит от их поддержки вашей версии игры.

## Благодарности

Overhype Studios за Battle Brothers, Battle Modders за Reforged, MSU Team за инструменты моддинга, Suor/hackflow за Rosetta и stdlib. Русский текст и техническая подготовка дополнения сделаны с использованием ИИ.
## Проверка

В словаре 3 133 правила. Все 7 970 сравнений со словарём 051 совпали в Squirrel с оригинальной Rosetta 0.5.0. Этот самостоятельный архив выпущен как бета.

## Сайт и ближайшие работы

Исходники каталога находятся в `site/`. Для Cloudflare Pages возьмите `site/` из выбранного коммита `main` и добавьте в корень подготовленной папки ZIP из [GitHub Release `v0.9.3-52`](https://github.com/bouncemonster/battlebrothers-reforged-ru/releases/tag/v0.9.3-52). Перед загрузкой сверяйте его с `site/releases/SHA256SUMS.txt`.

В первую очередь проверяем изолированный запуск, короткий бой, сохранение и загрузку на каждом профиле. Аддоны Vanilla+ добавляются по одному после сверки версии, порядка загрузки, русских строк и отката. Полный текст, игра, установка и условия распространения принимаются отдельно для каждого выпуска.

## Согласованность метрик каталога

После изменения статуса Reforged и перед подготовкой сайта запускайте из корня репозитория (Python 3.10+):

```sh
python3 tools/verify_reforged_catalog.py
```

Текущие числа берутся из `products.reforged.private_candidate` в `site/product_catalog.json` и сверяются с `site/status.json`. Дублирующий счётчик `coverage.private_dictionary_pairs` привязан к `coverage.private_candidate_revision`. Исторические 3 854 пары и 124 привязки кандидата 363 сохранены в `historical_private_candidate_364`; новое количество привязок для RF472 не заявлено. Прежнее поле `coverage.private_source_bindings` удалено как не привязанное к актуальному кандидату.

Проверка читает только JSON и объявленную контрольную сумму. Она не скачивает ZIP, не проверяет его байты, не запускает игру и не устанавливает процент полного перевода. Код 0 означает согласованность проверенных метаданных, 1 — расхождение, 2 — недоступный или некорректный вход.
