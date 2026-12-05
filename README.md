[![Build Status](https://github.com/rluts/ukwikibot/actions/workflows/ci.yaml/badge.svg)](https://github.com/rluts/ukwikibot/actions/workflows/ci.yaml)
[![Build Status](https://github.com/rluts/ukwikibot/actions/workflows/build.yaml/badge.svg)](https://github.com/rluts/ukwikibot/actions/workflows/build.yaml)
[![Version](https://img.shields.io/badge/version-0.5.0-blue)](#)

* Telegram Bot for retrieving information from Wikipedia and Wikidata. Now, we support only uk language: https://t.me/ukwikibot
* v0.5.0
### Приклади команд:
- Ви: Що таке Вікіпедія? \[у групових чатах — лише зі згадкою бота: @ukwikibot що таке Вікіпедія?]
- WikiBot: Вікіпе́дія (англ. Wikipedia, МФА: [ˌwɪkɪˈpiːdɪə]) — загальнодоступна вільна багатомовна онлайн-енциклопедія, якою опікується неприбуткова організація «Фонд Вікімедіа».
Будь-хто, у кого є доступ до читання Вікіпедії, також може редагувати практично всі її статті.
- Ви: дата народження джорджа буша старшого
- WikiBot: Джордж Герберт Вокер Буш народився 12 червня 1924
- Ви: Коли помер Майкл Джексон?
- WikiBot: Майкл Джексон помер 25 червня 2009
- Ви: Де розташований Київ? \[також реагує на: Координати Києва]
- WikiBot: (мапа з координатами)
- Ви: Знайди фото Києва
- WikiBot: (фото)
- WikiBot: [Автор та ліцензія](https://commons.wikimedia.org/wiki/File:Kyiv_(234807751).jpeg). Дивіться також фото в категорії [«Kyiv»](https://commons.wikimedia.org/wiki/Category:Kyiv) на Вікісховищі
- Ви: [[Вікіпедія]]
- WikiBot: [https://uk.wikipedia.org/wiki/Вікіпедія](https://uk.wikipedia.org/wiki/Вікіпедія)
- Ви: {{diff|47548452}}
- WikiBot: [ред. № 47548452](https://uk.wikipedia.org/w/index.php?diff=47548452)
- Ви: {{Цитування}}
- WikiBot: [https://uk.wikipedia.org/wiki/Шаблон:Цитування](https://uk.wikipedia.org/wiki/Шаблон:Цитування)
- Ви: /wiki
- WikiBot: [https://uk.wikipedia.org](https://uk.wikipedia.org)

Якщо повідомлення містить кілька команд (наприклад, `[[Київ]]` і `{{diff|47548452}}`), бот відповідає на кожну.

### Розробка
Потрібен [uv](https://docs.astral.sh/uv/).
```bash
uv sync                  # встановити залежності
cp .env.example .env     # заповнити TELEGRAM_TOKEN та облікові дані Вікіпедії
uv run python run.py     # запустити бота
uv run pytest            # тести (без доступу до мережі)
uv run ruff check && uv run ty check
```
