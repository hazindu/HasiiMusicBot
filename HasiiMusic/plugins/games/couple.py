# ==============================================================================
# couple.py - Couple of the Day
# ==============================================================================
# /couple picks two random members of the group and keeps them as the couple
# until the end of the day, so everyone sees the same pair. Just for fun.
# ==============================================================================

import asyncio
import random
from datetime import datetime
from html import escape

from pyrogram import enums, filters, types

from HasiiMusic import app, db, lang, logger

MEMBER_LIMIT = 250  # how many members are looked at when picking
_locks: dict[int, asyncio.Lock] = {}


def mention(user_id: int, name: str) -> str:
    return f'<a href="tg://user?id={user_id}">{escape(name or "User")}</a>'


async def pick_pair(chat_id: int) -> list | None:
    """Two random members as [[id, name], [id, name]], or None if there are too few."""
    people = []
    async for member in app.get_chat_members(chat_id, limit=MEMBER_LIMIT):
        user = member.user
        if user and not user.is_bot and not user.is_deleted:
            people.append([user.id, user.first_name or "User"])
    if len(people) < 2:
        return None
    return random.sample(people, 2)


@app.on_message(filters.command(["couple"]) & filters.group & ~app.bl_users)
@lang.language()
async def _couple(_, m: types.Message):
    chat_id = m.chat.id
    day = datetime.now().strftime("%Y-%m-%d")

    # two people asking at once must get the same pair
    async with _locks.setdefault(chat_id, asyncio.Lock()):
        record = await db.get_couple(chat_id, day)
        if not record:
            try:
                pair = await pick_pair(chat_id)
            except Exception as e:
                logger.warning(f"/couple could not list members of {chat_id}: {e}")
                return await m.reply_text(m.lang["couple_error"])
            if not pair:
                return await m.reply_text(m.lang["couple_few"])
            percent = random.randint(40, 100)
            await db.save_couple(chat_id, day, pair, percent)
            record = {"pair": pair, "percent": percent}

    (id1, name1), (id2, name2) = record["pair"]
    await m.reply_text(
        m.lang["couple_text"].format(
            mention(id1, name1), mention(id2, name2), record["percent"]
        )
    )
