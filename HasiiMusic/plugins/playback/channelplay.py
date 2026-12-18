# ==============================================================================
# channelplay.py - Play in a Telegram channel
# ==============================================================================
# Channels can't take commands from members, so the commands are sent in the
# group that is linked to the channel. A c in front of a command means "do it
# in the channel": /cplay, /cvplay, /cplayforce, /cskip, /cpause, /cresume,
# /cstop, /cloop, /cseek, /cshuffle, /cspeed, /cqueue ...
#
# The channel uses the normal queue and player, keyed by the channel's id, so
# nothing is duplicated. This file only finds the channel and hands the command
# over to the normal handler.
# ==============================================================================

import inspect

from pyrogram import enums, filters, types

from HasiiMusic import app, db, lang
from HasiiMusic.helpers._admins import use_anonymous_admin

# command typed in the group -> the normal command it runs
CHANNEL_COMMANDS = {
    "cplay": "play",
    "cplayforce": "playforce",
    "cvplay": "vplay",
    "cvplayforce": "vplayforce",
    "cskip": "skip",
    "cnext": "next",
    "cpause": "pause",
    "cresume": "resume",
    "cstop": "stop",
    "cend": "end",
    "cloop": "loop",
    "cseek": "seek",
    "cseekback": "seekback",
    "cshuffle": "shuffle",
    "cspeed": "speed",
    "cqueue": "queue",
    "cplaying": "playing",
}
# anyone in the group may look at the queue; everything else needs an admin
OPEN_TO_ALL = {"queue", "playing"}


class ChannelCommand:
    """The group's command message, but pointing at the channel.

    The normal handlers read m.chat and m.command; everything else (replies,
    delete, from_user, reply_to_message) still goes to the group message.
    """

    def __init__(self, m: types.Message, channel: types.Chat, command: list[str]):
        self._m = m
        self.chat = channel
        self.command = command
        self.channel_play = True

    def __getattr__(self, name):
        return getattr(self._m, name)


def _handlers() -> dict:
    # imported here so this file doesn't depend on the order plugins load in
    from HasiiMusic.plugins.playback import (
        loop, pause, play, queue, resume, seek, shuffle, skip, speed, stop,
    )

    # play is wrapped by language + checkUB; the others by language + a
    # permission check we already did in the group. unwrap those two layers.
    raw = inspect.unwrap
    check_ub_play = raw(play.play_hndlr)  # checkUB's wrapper (not wrapped further)
    table = {
        "pause": pause._pause, "resume": resume._resume, "skip": skip._skip,
        "next": skip._skip, "stop": stop._stop, "end": stop._stop,
        "loop": loop._loop, "seek": seek._seek, "seekback": seek._seek,
        "shuffle": shuffle._shuffle, "speed": speed._speed,
        "queue": queue._queue_func, "playing": queue._queue_func,
    }
    table = {k: raw(v) for k, v in table.items()}
    for name in ("play", "playforce", "vplay", "vplayforce"):
        table[name] = check_ub_play
    return table


async def resolve_channel(group_id: int) -> int | None:
    """The channel set with /channelplay, else the group's linked channel."""
    channel_id = await db.get_channel_play(group_id)
    if channel_id == 0:  # turned off
        return None
    if channel_id:
        return channel_id
    try:
        linked = (await app.get_chat(group_id)).linked_chat
    except Exception:
        return None
    if linked and linked.type == enums.ChatType.CHANNEL:
        return linked.id
    return None


async def _is_group_controller(m: types.Message) -> bool:
    user_id = m.from_user.id
    return (
        user_id == m.chat.id  # anonymous admin
        or user_id in app.sudoers
        or await db.is_auth(m.chat.id, user_id)
        or user_id in await db.get_admins(m.chat.id)
    )


@app.on_message(filters.command(list(CHANNEL_COMMANDS)) & filters.group & ~app.bl_users)
@lang.language()
async def _channel_command(_, m: types.Message):
    use_anonymous_admin(m)
    if not m.from_user:
        return

    name = CHANNEL_COMMANDS[m.command[0].lower()]
    if name not in OPEN_TO_ALL and not await _is_group_controller(m):
        return await m.reply_text(m.lang["user_no_perms"])

    channel_id = await resolve_channel(m.chat.id)
    if not channel_id:
        return await m.reply_text(m.lang["cplay_not_linked"])
    try:
        channel = await app.get_chat(channel_id)
    except Exception:
        return await m.reply_text(m.lang["cplay_unreachable"])

    # the now-playing panel and its buttons belong in this group, not the channel
    db.panel_chats[channel.id] = m.chat.id
    await _handlers()[name](app, ChannelCommand(m, channel, [name] + m.command[1:]))


@app.on_message(filters.command(["channelplay"]) & filters.group & ~app.bl_users)
@lang.language()
async def _channelplay(_, m: types.Message):
    anonymous = use_anonymous_admin(m)
    if not m.from_user:
        return
    try:
        await m.delete()
    except Exception:
        pass
    if not await _is_group_controller(m):
        return await m.reply_text(m.lang["user_no_perms"])

    group_id = m.chat.id
    arg = m.command[1] if len(m.command) > 1 else ""

    if not arg:
        channel_id = await resolve_channel(group_id)
        if not channel_id:
            return await m.reply_text(m.lang["cplay_usage"])
        try:
            title = (await app.get_chat(channel_id)).title
        except Exception:
            title = str(channel_id)
        return await m.reply_text(m.lang["cplay_status"].format(title))

    if arg.lower() in ("disable", "off"):
        await db.set_channel_play(group_id, 0)
        return await m.reply_text(m.lang["cplay_disabled"])
    if arg.lower() in ("linked", "auto"):
        await db.set_channel_play(group_id, None)
        return await m.reply_text(m.lang["cplay_auto"])

    # a channel given by @username or id: its admin must be the one who sets it
    if anonymous:
        return await m.reply_text(m.lang["cplay_anon"])
    try:
        channel = await app.get_chat(int(arg) if arg.lstrip("-").isdigit() else arg)
        if channel.type != enums.ChatType.CHANNEL:
            raise ValueError
    except Exception:
        return await m.reply_text(m.lang["cplay_unreachable"])

    admin_status = (enums.ChatMemberStatus.ADMINISTRATOR, enums.ChatMemberStatus.OWNER)
    try:
        if (await app.get_chat_member(channel.id, app.me.id)).status not in admin_status:
            raise ValueError
    except Exception:
        return await m.reply_text(m.lang["cplay_bot_not_admin"])
    if m.from_user.id not in app.sudoers:
        try:
            if (await app.get_chat_member(channel.id, m.from_user.id)).status not in admin_status:
                raise ValueError
        except Exception:
            return await m.reply_text(m.lang["cplay_user_not_admin"])

    await db.set_channel_play(group_id, channel.id)
    await m.reply_text(m.lang["cplay_set"].format(channel.title))
