# ==============================================================================
# speed.py - Playback Speed
# ==============================================================================
# /speed changes how fast the current song plays (0.5x - 2x). Audio only; the
# speed resets to 1x when the next song starts.
# ==============================================================================

from pyrogram import filters, types

from HasiiMusic import app, db, lang, queue, tune
from HasiiMusic.helpers import can_manage_vc

SPEEDS = (0.5, 0.75, 1.0, 1.25, 1.5, 2.0)


def speed_buttons(chat_id: int) -> types.InlineKeyboardMarkup:
    buttons = [
        types.InlineKeyboardButton(f"{s:g}x", callback_data=f"speed {chat_id} {s:g}")
        for s in SPEEDS
    ]
    return types.InlineKeyboardMarkup([buttons[:3], buttons[3:]])


async def set_speed(chat_id: int, speed: float) -> str | None:
    """Restart the current song at the same spot with the new speed.
    Returns the lang key of an error, or None when it worked."""
    media = queue.get_current(chat_id)
    if not media or not await db.get_call(chat_id):
        return "not_playing"
    if media.is_live or getattr(media, "video", False) or not media.duration_sec:
        return "speed_unsupported"

    old = getattr(media, "speed", 1.0) or 1.0
    if speed == old:
        return None
    media.speed = speed
    # replay from the current position (at least 2s, so it counts as a seek)
    if not await tune.seek_stream(chat_id, max(int(media.time), 2)):
        media.speed = old
        return "speed_failed"
    return None


@app.on_message(filters.command(["speed"]) & filters.group & ~app.bl_users)
@lang.language()
@can_manage_vc
async def _speed(_, m: types.Message):
    # Auto-delete command message
    try:
        await m.delete()
    except Exception:
        pass

    if len(m.command) < 2:
        media = queue.get_current(m.chat.id)
        current = getattr(media, "speed", 1.0) or 1.0
        return await m.reply_text(
            m.lang["speed_menu"].format(f"{current:g}"),
            reply_markup=speed_buttons(m.chat.id),
        )

    try:
        speed = float(m.command[1].lower().rstrip("x"))
    except ValueError:
        speed = 0
    if speed not in SPEEDS:
        return await m.reply_text(m.lang["speed_usage"])

    error = await set_speed(m.chat.id, speed)
    if error:
        return await m.reply_text(m.lang[error])
    await m.reply_text(m.lang["speed_set"].format(f"{speed:g}", m.from_user.mention))


@app.on_callback_query(filters.regex(r"^speed ") & ~app.bl_users)
@lang.language()
@can_manage_vc
async def _speed_button(_, query: types.CallbackQuery):
    _, chat_id, value = query.data.split()
    speed = float(value)
    error = await set_speed(int(chat_id), speed)
    if error:
        return await query.answer(
            query.lang[error].replace("<blockquote>", "").replace("</blockquote>", ""),
            show_alert=True,
        )
    await query.answer()
    try:
        await query.message.edit_text(
            query.lang["speed_set"].format(f"{speed:g}", query.from_user.mention))
    except Exception:
        pass
