import logging
import re
from enum import Enum
from typing import Any, List, Tuple
from urllib.parse import unquote

from httpx import AsyncClient

from wikibot.wiki import WikiManager

logger = logging.getLogger(__name__)


class MessageTypes(Enum):
    TEXT = "text"
    COORDS = "coords"
    IMAGE = "image"


class Messages(Enum):
    WIKI = ("wiki", MessageTypes.TEXT)
    UKWIKIBOT = ("ukwikibot", MessageTypes.TEXT)
    WHATIS = ("whatis", MessageTypes.TEXT)
    LINK = ("link", MessageTypes.TEXT)
    DIFF = ("diff", MessageTypes.TEXT)
    TEMPLATE = ("template", MessageTypes.TEXT)
    RANDOM = ("random", MessageTypes.TEXT)
    HELP = ("help", MessageTypes.TEXT)
    BIRTHDAY = ("birthday", MessageTypes.TEXT)
    DEATHDAY = ("deathday", MessageTypes.TEXT)
    COORDS = ("coords", MessageTypes.COORDS)
    COORDS_GEN = ("coords_gen", MessageTypes.COORDS)
    IMAGE = ("image", MessageTypes.IMAGE)
    FIELD_OF_WORK = ("field_of_work", MessageTypes.TEXT)
    EDUCATION = ("education", MessageTypes.TEXT)


HELP_TEXT = """Привіт! Я WikiBot, автоматичний робот, який допоможе вам знайти потрібну \
інформацію в українській Вікіпедії.
Приклади команд:
Ви: Що таке Вікіпедія? [у групових чатах — лише зі згадкою: @ukwikibot що таке Вікіпедія?]
WikiBot: Вікіпе́дія (англ. Wikipedia, МФА: [ˌwɪkɪˈpiːdɪə]) — загальнодоступна вільна багатомовна онлайн-енциклопедія, \
якою опікується неприбуткова організація «Фонд Вікімедіа».
Будь-хто, у кого є доступ до читання Вікіпедії, також може редагувати практично всі її статті.
Ви: дата народження джорджа буша старшого
WikiBot: Джордж Герберт Вокер Буш народився 12 червня 1924
Ви: Коли помер Майкл Джексон?
WikiBot: Майкл Джексон помер 25 червня 2009
Ви: Де розташований Київ? [також реагує на: Координати Києва]
WikiBot: (мапа з координатами)
Ви: Знайди фото Києва
WikiBot: (фото)
WikiBot: Дивіться також фото в категорії «Kyiv» на Вікісховищі
Ви: [[Вікіпедія]]
WikiBot: https://uk.wikipedia.org/wiki/Вікіпедія
Ви: {{diff|47548452}}
WikiBot: ред. № 47548452 (посилання на редагування)
Ви: {{Цитування}}
WikiBot: https://uk.wikipedia.org/wiki/Шаблон:Цитування
Ви: /wiki
WikiBot: https://uk.wikipedia.org"""


class Matcher(Enum):
    contains = "contains"
    re_match = "match"
    equal = "equal"


class MessageParser:
    REGEXES_MATCH = [
        (Messages.WHATIS, r"(?:[шщ]о таке |хто такий |хто так[аіе] )([\w,\s]+)\??"),
        (Messages.LINK, r"\[\[(.+?)]]"),
        (Messages.DIFF, r"\{\{\s*diff\s*\|\s*(\d+)\s*}}"),
        (Messages.TEMPLATE, r"\{\{(?!\s*diff\s*\|)\s*([^{}|]+?)\s*(?:\|[^{}]*)?}}"),
        (Messages.BIRTHDAY, r"(?:коли народи(?:вся|лась) |дата народження )([\w,\s]+)\??"),
        (Messages.DEATHDAY, r"(?:коли помер(?:ла)? |дата смерті )(.+)\??"),
        (Messages.FIELD_OF_WORK, r"@ukwikibot.*(?:спеціалізація |сфера роботи )(.+)\??"),
        (Messages.COORDS, r"(?:де розташован(?:ий|а|е|і) |де знаходиться )(.+)\??"),
        (Messages.COORDS_GEN, r"координати (.+)\??"),
        (Messages.IMAGE, r"(?:знайди|покажи) (?:фото |зображення )(.+)\??"),
    ]

    COMMANDS = {
        "help": Messages.HELP,
        "start": Messages.HELP,
        "random": Messages.RANDOM,
        "wiki": Messages.WIKI,
    }

    BOT_MENTION = "@ukwikibot"
    # In group chats these messages are answered only when the bot is mentioned in the same message
    MENTION_REQUIRED_IN_GROUPS = {Messages.WHATIS}

    def __init__(self) -> None:
        self.wiki_manager = WikiManager()
        self.wiki_manager.login()
        self.regex_match = [
            (message_group, re.compile(regex, re.IGNORECASE)) for message_group, regex in self.REGEXES_MATCH
        ]

    async def get_matches(self, message: str, private: bool = True) -> List[Tuple[Messages, List[str] | None]]:
        """Return every rule that matches the message, in rule order.

        A bare mention of the bot is answered only when no other rule matched.
        """
        mentioned = self.BOT_MENTION in message.lower()
        results = []
        for message_group, pattern in self.regex_match:
            if not private and not mentioned and message_group in self.MENTION_REQUIRED_IN_GROUPS:
                continue
            if matches := re.findall(pattern, message):
                results.append((message_group, [match.strip() for match in matches]))
        if not results and mentioned:
            results.append((Messages.UKWIKIBOT, None))
        return results

    async def get_ukwikibot_message(self, *args):
        yield "Га?"

    async def get_random_command(self):
        return await self.wiki_manager.random()

    async def get_help_command(self):
        return HELP_TEXT

    async def get_wiki_command(self):
        return "https://uk.wikipedia.org/"

    async def get_image_message(self, matches):
        for match in matches:
            image_url, description_url, commons_category = await self.wiki_manager.get_images_genitive(match)
            description_message = ""
            content = None
            if image_url and description_url:
                description_message += f'<a href="{description_url}">Автор та ліцензія.</a> Дивіться також'
                async with AsyncClient() as client:
                    response = await client.get(image_url)
                    if response.status_code == 200 and response.headers.get("content-type") == "image/jpeg":
                        content = response.content
            if commons_category:
                description_message = (
                    f"{description_message or 'Основне фото не знайдено. Дивіться'} фото в категорії "
                    f'<a href="https://commons.wikimedia.org/wiki/Category:{commons_category}">'
                    f"«{commons_category}»"
                    f"</a> на Вікісховищі"
                )
            yield content, description_message or None

    async def get_birthday_message(self, matches):
        for match in matches:
            page = await self.wiki_manager.search_page(match)
            if page is None:
                continue
            gender = await self.wiki_manager.get_gender(page)
            date = await self.wiki_manager.get_birthday(page)
            w = "народилась" if gender == "female" else "народився"
            if date:
                yield f"{page.title()} {w} {date}"

    async def get_coords_gen_message(self, matches):
        for match in matches:
            page = await self.wiki_manager.genitive_search(match)
            if page is None:
                continue
            yield await self.wiki_manager.get_coords(page)

    async def get_coords_message(self, matches):
        for match in matches:
            page = await self.wiki_manager.search_page(match)
            if page is None:
                continue
            yield await self.wiki_manager.get_coords(page)

    async def get_deathday_message(self, matches):
        for match in matches:
            page = await self.wiki_manager.search_page(match)
            if page is None:
                continue
            gender = await self.wiki_manager.get_gender(page)
            date = await self.wiki_manager.get_deathday(page)
            if date:
                yield f"{page.title()} помер{'ла' if gender == 'female' else ''} {date}"

    @staticmethod
    async def get_existing_page_urls(titles):
        async with AsyncClient(http2=True) as client:
            for title in titles:
                url = f"https://uk.wikipedia.org/wiki/{title.replace(' ', '_')}"
                response = await client.get(url, follow_redirects=True, timeout=10)
                if response.status_code != 404:
                    yield unquote(str(response.url))
                else:
                    logger.info(f"Error while fetching {url}. Status code: {response.status_code}")

    async def get_link_message(self, matches):
        async for url in self.get_existing_page_urls(matches):
            yield url

    async def get_template_message(self, matches):
        titles = (f"Шаблон:{name[:1].upper()}{name[1:]}" for name in matches)
        async for url in self.get_existing_page_urls(titles):
            yield url

    async def get_diff_message(self, matches):
        for diff_id in matches:
            yield f'<a href="https://uk.wikipedia.org/w/index.php?diff={diff_id}">ред. № {diff_id}</a>'

    async def get_whatis_message(self, matches):
        for query in matches:
            yield await self.wiki_manager.search(query)

    async def get_field_of_work_message(self, matches):
        for query in matches:
            value = await self.wiki_manager.get_field_of_work(page=query)
            logger.debug(f"{query} - {value}")
            if value:
                yield value

    async def get_command_response(self, message: str) -> str:
        message_name, message_type = self.COMMANDS[message].value
        func = getattr(self, f"get_{message_name}_command")
        return await func()

    async def get_response(self, message: str, private: bool = True) -> List[Tuple[MessageTypes, List[Any]]]:
        """Return a (message type, responses) pair for every matched rule."""
        responses = []
        for message_group, matches in await self.get_matches(message, private):
            message_name, message_type = message_group.value
            func = getattr(self, f"get_{message_name}_message")
            responses.append((message_type, [response async for response in func(matches)]))
        return responses
