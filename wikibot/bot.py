import logging
from functools import partial
from typing import List, Tuple

from telegram import Message, Update
from telegram.constants import ChatType, ParseMode
from telegram.ext import Application, ApplicationBuilder, CommandHandler, ContextTypes, MessageHandler

from wikibot.config import config
from wikibot.parser import MessageParser, MessageTypes

logger = logging.getLogger(__name__)


async def parse_command(message_parser: MessageParser, update: Update, _: ContextTypes.DEFAULT_TYPE):
    message = update.message
    if not message or not message.text:
        return
    command = message.text.lstrip("/").replace("@ukwikibot", "").lower()
    logger.debug(f"{message.text} command")
    if response := await message_parser.get_command_response(command):
        await message.reply_text(response, parse_mode=ParseMode.HTML)


async def parse_messages(message_parser: MessageParser, update: Update, _: ContextTypes.DEFAULT_TYPE):
    try:
        message = update.message
        if not message or not message.text:
            return
        private = message.chat.type == ChatType.PRIVATE
        for message_type, responses in await message_parser.get_response(message.text, private):
            responses = [response for response in responses if response]
            if message_type == MessageTypes.COORDS:
                await send_coords(message, responses)
            elif message_type == MessageTypes.IMAGE:
                await send_image(message, responses)
            elif message_type == MessageTypes.TEXT:
                await send_text(message, responses)
    except Exception:  # noqa
        logger.exception("Can parse message")


async def send_text(message: Message, messages: List[str]):
    for text in messages:
        logger.debug(f"Text answer: {text}. Text request: {message.text}")
        await message.reply_text(text, parse_mode=ParseMode.HTML)


async def send_coords(message: Message, messages: List[Tuple[float, float]]):
    for latitude, longitude in messages:
        logger.debug(f"Coords: {latitude} {longitude}. Text: {message.text}")
        await message.reply_location(latitude, longitude)


async def send_image(message: Message, messages: List[Tuple[bytes | None, str | None]]):
    for image, description_message in messages:
        if image:
            logger.debug(f"Sending image. Text: {message.text}")
            await message.reply_photo(photo=image)
        if description_message:
            logger.debug(f"Image: {description_message}. Text: {message.text}")
            await message.reply_text(
                description_message,
                parse_mode=ParseMode.HTML,
                disable_web_page_preview=True,
            )


async def setup_bot() -> Application:
    app = ApplicationBuilder().token(config.telegram_token).build()
    parser = MessageParser()
    for cmd in MessageParser.COMMANDS.keys():
        app.add_handler(CommandHandler(command=cmd, callback=partial(parse_command, parser), block=False))
    app.add_handler(MessageHandler(filters=None, callback=partial(parse_messages, parser), block=False))
    return app
