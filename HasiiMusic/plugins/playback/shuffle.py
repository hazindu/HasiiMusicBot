# ==============================================================================
# shuffle.py - Shuffle Queue
# ==============================================================================
# /shuffle randomizes the upcoming tracks; the one playing is not touched.
# ==============================================================================

import asyncio

from pyrogram import filters, types

from HasiiMusic import app, lang, preload, queue
from HasiiMusic.helpers import can_manage_vc


async def shuffle_queue(chat_id: int) -> int:
    """Shuffle the upcoming tracks and preload the new next ones."""
    count = queue.shuffle(chat_id)
    if count:
        await preload.cancel_preload(chat_id)
        asyncio.create_task(preload.start_preload(chat_id, count=2))
    return count


@app.on_message(filters.command(["shuffle"]) & filters.group & ~app.bl_users)
@lang.language()
@can_manage_vc
async def _shuffle(_, m: types.Message):
    # Auto-delete command message
    try:
        await m.delete()
    except Exception:
        pass

    count = await shuffle_queue(m.chat.id)
    if not count:
        return await m.reply_text(m.lang["shuffle_empty"])
    await m.reply_text(m.lang["shuffle_done"].format(m.from_user.mention, count))
