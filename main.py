import asyncio
import logging
import os
from telethon import TelegramClient, events
from dotenv import load_dotenv
from telegram import Bot, InlineKeyboardButton, InlineKeyboardMarkup

load_dotenv()
API_ID = int(os.environ['API_ID'])
API_HASH = os.environ['API_HASH']
PHONE = os.environ['PHONE']
BOT_TOKEN = os.environ['BOT_TOKEN']
TARGET_CHAT_ID = int(os.environ['TARGET_CHAT_ID'])
SOURCE_CHAT = os.environ['SOURCE_CHAT']

logging.basicConfig(level=logging.INFO, format='%(asctime)s | %(levelname)s | %(message)s')
log = logging.getLogger('lot-monitor')
client = TelegramClient('lot_monitor_session', API_ID, API_HASH)
notifier = Bot(BOT_TOKEN)
seen_ids = set()

def has_claim_button(message):
    for row in (message.buttons or []):
        for button in row:
            if 'занять лот' in (getattr(button, 'text', '') or '').casefold():
                return True
    return 'занять лот' in (message.message or '').casefold()

def parse_lot(text):
    if not text:
        return None
    result = []
    for line in (x.strip() for x in text.splitlines()):
        if not line or line.startswith('🔒'):
            continue
        if line.startswith(('🎁', '🎨', '📊', '🏆', '🌐')):
            result.append(line)
    return '\n'.join(result[:8]) if result else '\n'.join(text.splitlines()[:5])

def message_url(chat, message_id):
    username = getattr(chat, 'username', None)
    if username:
        return f'https://t.me/{username}/{message_id}'
    chat_id = str(getattr(chat, 'id', ''))
    if chat_id.startswith('-100'):
        return f'https://t.me/c/{chat_id[4:]}/{message_id}'
    return None

async def main():
    await client.start(phone=PHONE)
    me = await client.get_me()
    log.info('Monitoring as Telegram user id=%s', me.id)

    @client.on(events.NewMessage(chats=SOURCE_CHAT))
    async def on_new_lot(event):
        key = (event.chat_id, event.id)
        if key in seen_ids:
            return
        if not has_claim_button(event.message):
            return
        card = parse_lot(event.raw_text or '')
        if not card:
            return
        seen_ids.add(key)
        chat = await event.get_chat()
        url = message_url(chat, event.id)
        markup = InlineKeyboardMarkup([[InlineKeyboardButton('Открыть лот', url=url)]]) if url else None
        await notifier.send_message(
            chat_id=TARGET_CHAT_ID,
            text=('🆕 Новый NFT-лот\n\n' + card)[:4000],
            reply_markup=markup,
            disable_web_page_preview=True,
        )
        log.info('Forwarded lot post %s', event.id)

    log.info('Monitor running. Stop with Ctrl+C.')
    await client.run_until_disconnected()

if __name__ == '__main__':
    asyncio.run(main())