# ==============================================================================
# rank.py - Play Ranking
# ==============================================================================
# /rank shows the most played songs and the users who request the most:
# first across all chats, then for the chat it was used in.
# ==============================================================================

import asyncio
from html import escape

from pyrogram import filters, types

from HasiiMusic import app, db, lang

MEDALS = ["🥇", "🥈", "🥉", "4.", "5."]


def song_lines(songs: list[dict]) -> str:
    lines = []
    for medal, song in zip(MEDALS, songs):
        title = escape(song.get("title") or "Unknown")
        url = song.get("url") or ""
        if url.startswith("http"):
            title = f"<a href=\"{escape(url)}\">{title}</a>"
        lines.append(f"{medal} {title} — {song['count']}")
    return "\n".join(lines) or "-"


def user_lines(users: list[dict]) -> str:
    lines = []
    for medal, user in zip(MEDALS, users):
        # per-chat entries keep the user id in "item"
        user_id = user.get("item", user["_id"])
        name = escape(user.get("name") or "Unknown")
        lines.append(
            f"{medal} <a href=\"tg://user?id={user_id}\">{name}</a> — {user['count']}")
    return "\n".join(lines) or "-"


@app.on_message(filters.command(["rank"]) & filters.group & ~app.bl_users)
@lang.language()
async def _rank(_, m: types.Message):
    # Auto-delete command message
    try:
        await m.delete()
    except Exception:
        pass

    songs, users, chat_songs, chat_users = await asyncio.gather(
        db.top_songs(), db.top_users(),
        db.top_songs(m.chat.id), db.top_users(m.chat.id),
    )
    if not songs and not users:
        return await m.reply_text(m.lang["rank_empty"])

    await m.reply_text(
        m.lang["rank_text"].format(
            song_lines(songs), user_lines(users),
            song_lines(chat_songs), user_lines(chat_users),
        ),
        link_preview_options=types.LinkPreviewOptions(is_disabled=True),
    )
