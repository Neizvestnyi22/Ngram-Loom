<p align="center"><img src="brand/icon.svg" width="112" alt="Ngram Loom"></p>
<h1 align="center">Ngram Loom</h1>

Проба: неофициальный клиент Telegram для Android на основе [Loom](https://github.com/TelegramMessenger/Loom) — того же кода,
из которого Telegram делает своё приложение для macOS, Linux и Windows
([telegram-macos](https://github.com/TelegramMessenger/telegram-macos/tree/loom), ветка `loom`).
Ставится рядом с обычным [Ngram](https://github.com/Neizvestnyi22/Ngram) и ничего в нём не меняет.

**Это ранняя проба, а не замена обычному клиенту.** Android-версия у самих авторов только появилась, в ней много недоделок.

An experimental unofficial Telegram client for Android, built from the `loom` branch of telegram-macos. Not affiliated with Telegram.

## Как устроено

Здесь нет копии чужого кода, только рецепт:

| Файл | Что делает |
|---|---|
| `upstream.json` | из каких веток авторов берётся код; каждая сборка берёт самый новый, а точные версии пишет в `sources.txt` рядом с APK |
| `prepare.py` | своё имя, свой значок, сборка на Linux |
| `.github/workflows/build.yml` | сборка на бесплатном сервере GitHub |
| `finish.py` | вставляет ваши ключи Telegram и подписывает APK |

APK из сборки GitHub **без ключей**: войти с ним в аккаунт нельзя. Свои ключи берутся на [my.telegram.org](https://my.telegram.org)
и добавляются на своём компьютере через `finish.py`, на GitHub они не попадают.

Нужен телефон с Android 9 или новее и процессором arm64.

## Лицензия

GPL-2.0, как у telegram-macos. Loom — MIT, © Telegram Messenger LLP.
