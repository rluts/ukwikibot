from wikibot.parser import MessageParser, Messages, MessageTypes

DIFF_47548452 = '<a href="https://uk.wikipedia.org/w/index.php?diff=47548452">ред. № 47548452</a>'
TEMPLATE_URL = "https://uk.wikipedia.org/wiki/Шаблон:Other_text_but_not_diff"


async def single_response(p: MessageParser, message: str, private: bool = True):
    responses = await p.get_response(message, private)
    assert len(responses) == 1, responses
    message_type, response = responses[0]
    return response, message_type


async def test_matches_what_is():
    p = MessageParser()
    assert await p.get_matches("Що таке Головна сторінка?") == [(Messages.WHATIS, ["Головна сторінка"])]


async def test_matches_who_is():
    p = MessageParser()
    assert await p.get_matches("хто такий зеленський") == [(Messages.WHATIS, ["зеленський"])]


async def test_contains_ukwikibot():
    p = MessageParser()
    assert await p.get_matches("Чуєш, @ukwikibot, як ти?") == [(Messages.UKWIKIBOT, None)]
    assert await p.get_response("Чуєш, @UkWikiBot, як ти?", private=False) == [(MessageTypes.TEXT, ["Га?"])]


async def test_no_matches():
    p = MessageParser()
    assert await p.get_matches("Просто текст") == []
    assert await p.get_response("Просто текст") == []


async def test_get_response_link():
    p = MessageParser()
    response, message_type = await single_response(p, "Some text [[рейган]] some text")
    assert message_type == MessageTypes.TEXT
    assert response == ["https://uk.wikipedia.org/wiki/Рейган"]
    response, _ = await single_response(p, "Some text [[oooòoooo]] some text")
    assert response == []


async def test_get_image():
    p = MessageParser()
    response, message_type = await single_response(p, "Знайди фото Рейгана")
    assert message_type == MessageTypes.IMAGE
    assert len(response) == 1
    assert isinstance(response[0][0], bytes)
    assert "File:" in response[0][1]
    assert "Category:Ronald Reagan" in response[0][1]


async def test_get_coords():
    p = MessageParser()
    response, message_type = await single_response(p, "Де розташований Київ")
    assert message_type == MessageTypes.COORDS
    assert len(response) == 1
    lat, lon = response[0]
    assert round(lat, 2) == 50.45
    assert round(lon, 2) == 30.52


async def test_whatis_in_private_chat_without_mention():
    p = MessageParser()
    response, message_type = await single_response(p, "Що таке Львів?", private=True)
    assert message_type == MessageTypes.TEXT
    assert "місто на заході України" in response[0]


async def test_whatis_in_group_chat_requires_mention():
    p = MessageParser()
    assert await p.get_response("Що таке Львів?", private=False) == []
    assert await p.get_response("хто такий Рейган", private=False) == []


async def test_whatis_in_group_chat_with_mention():
    p = MessageParser()
    assert await p.get_matches("@ukwikibot що таке Львів?", private=False) == [(Messages.WHATIS, ["Львів"])]
    assert await p.get_matches("Що таке Львів @UkWikiBot?", private=False) == [(Messages.WHATIS, ["Львів"])]
    response, _ = await single_response(p, "@ukwikibot що таке Львів?", private=False)
    assert "місто на заході України" in response[0]


async def test_other_rules_in_group_chat_without_mention():
    p = MessageParser()
    response, message_type = await single_response(p, "Де розташований Київ", private=False)
    assert message_type == MessageTypes.COORDS and len(response) == 1


async def test_diff():
    p = MessageParser()
    response, message_type = await single_response(p, "Дивись {{diff|47548452}} і {{ Diff | 123 }}", private=False)
    assert message_type == MessageTypes.TEXT
    assert response == [DIFF_47548452, '<a href="https://uk.wikipedia.org/w/index.php?diff=123">ред. № 123</a>']


async def test_template():
    p = MessageParser()
    response, message_type = await single_response(p, "Додай {{other_text_but_not_diff}}", private=False)
    assert message_type == MessageTypes.TEXT
    assert response == [TEMPLATE_URL]
    response, _ = await single_response(p, "{{Other text but not diff|param=1}}")
    assert response == [TEMPLATE_URL]
    response, _ = await single_response(p, "{{Missing template}}")
    assert response == []


async def test_all_rules_are_answered():
    p = MessageParser()
    message = "@ukwikibot [[рейган]], {{diff|47548452}} та {{other_text_but_not_diff}}. Де розташований Київ"
    assert await p.get_response(message, private=False) == [
        (MessageTypes.TEXT, ["https://uk.wikipedia.org/wiki/Рейган"]),
        (MessageTypes.TEXT, [DIFF_47548452]),
        (MessageTypes.TEXT, [TEMPLATE_URL]),
        (MessageTypes.COORDS, [(50.450001, 30.523333)]),
    ]


async def test_page_not_found():
    p = MessageParser()
    assert await p.get_response("Коли народився Неіснуючий") == [(MessageTypes.TEXT, [])]
    assert await p.get_response("Коли помер Неіснуючий") == [(MessageTypes.TEXT, [])]
    assert await p.get_response("Де знаходиться Неіснуюче") == [(MessageTypes.COORDS, [])]
    assert await p.get_response("Координати Неіснуючого") == [(MessageTypes.COORDS, [])]
