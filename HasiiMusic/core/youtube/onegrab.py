# ==============================================================================
# onegrab.py - OneGrab download API (optional)
# ==============================================================================
# Fetches YouTube audio and video through the OneGrab API instead of yt-dlp, so YouTube
# never sees this server. Used only when ONEGRAB_API_KEY is set; if it fails
# the bot falls back to yt-dlp (then SoundCloud, for audio).
# Get a key from @FallenApiBot on Telegram. ONEGRAB_API_KEY may list several
# keys (space or comma separated); each request picks one of them at random.
#
# API: GET {API_URL}/api/track?url=<youtube url>[&video=true]   header X-API-Key
#   -> {"cdnurl": "https://t.me/<channel>/<message id>" or a file URL, ...}
# ==============================================================================

import asyncio
import os
import random
import re
import time
from pathlib import Path
from typing import Optional

import aiohttp

from HasiiMusic import config, logger

_TG_LINK = re.compile(r"^https?://t\.me/([A-Za-z0-9_]{4,})/(\d+)/?$")
_AUDIO_EXTS = {".mp3", ".m4a", ".webm", ".opus", ".ogg", ".wav", ".flac"}
_VIDEO_EXTS = {".mp4", ".mkv", ".mov"}  # what the download cache treats as video
_MIME_EXT = {
    "audio/mpeg": ".mp3", "audio/mp4": ".m4a", "audio/ogg": ".ogg",
    "audio/webm": ".webm", "audio/opus": ".opus", "audio/flac": ".flac",
    "video/mp4": ".mp4", "video/webm": ".webm",
}


class OneGrabApi:
    REFUSED_PAUSE = 3600  # key rejected or quota used up
    OUTAGE_PAUSE = 600    # API unreachable
    TIMEOUT = 180         # seconds for the whole request + file download
    VIDEO_TIMEOUT = 600   # video files are much bigger

    def __init__(self):
        self.keys = list(dict.fromkeys(config.ONEGRAB_API_KEY.replace(",", " ").split()))
        self.api_url = config.ONEGRAB_API_URL.rstrip("/")
        self._paused_until = 0.0  # the whole API (unreachable)
        self._key_paused: dict[str, float] = {}  # single keys (refused)
        self._no_video: dict[str, float] = {}  # keys refused for video only
        if self.keys:
            logger.info(
                f"🎵 OneGrab download API enabled with {len(self.keys)} key(s) "
                "(yt-dlp and SoundCloud as fallback)."
            )

    def _usable_keys(self, video: bool = False) -> list[str]:
        now = time.monotonic()
        return [
            k for k in self.keys
            if now >= self._key_paused.get(k, 0.0)
            and not (video and now < self._no_video.get(k, 0.0))
        ]

    @property
    def enabled(self) -> bool:
        return time.monotonic() >= self._paused_until and bool(self._usable_keys())

    def _pause(self, seconds: int, reason: str) -> None:
        self._paused_until = time.monotonic() + seconds
        logger.warning(f"⚠️ OneGrab API {reason}; paused for {seconds // 60} min.")

    def _pause_key(self, key: str, reason: str, video_only: bool = False) -> None:
        paused = self._no_video if video_only else self._key_paused
        paused[key] = time.monotonic() + self.REFUSED_PAUSE
        # Keys are secrets: log only their position in the list
        logger.warning(
            f"⚠️ OneGrab key #{self.keys.index(key) + 1} {reason}; paused for "
            f"{self.REFUSED_PAUSE // 60} min{' (video only)' if video_only else ''} "
            f"({len(self._usable_keys(video_only))}/{len(self.keys)} keys usable)."
        )

    async def download(self, video_id: str, video: bool = False) -> Optional[str]:
        """Return the path of the downloaded file, or None to fall back."""
        if not self.enabled or not self._usable_keys(video):
            return None
        timeout = self.VIDEO_TIMEOUT if video else self.TIMEOUT
        try:
            return await asyncio.wait_for(self._download(video_id, video), timeout)
        except (aiohttp.ClientConnectionError, asyncio.TimeoutError) as e:
            # a slow video must not switch the API off for audio too
            if video and isinstance(e, asyncio.TimeoutError):
                logger.warning(f"⚠️ OneGrab video download timed out for {video_id}")
            else:
                self._pause(self.OUTAGE_PAUSE, f"unreachable ({type(e).__name__})")
        except Exception as e:
            logger.warning(f"⚠️ OneGrab failed for {video_id}: {type(e).__name__}: {e}")
        return None

    async def _track(self, session: aiohttp.ClientSession, video_id: str, video: bool) -> Optional[dict]:
        # Random key per request; if one is refused, try the others
        keys = self._usable_keys(video)
        random.shuffle(keys)
        params = {"url": f"https://www.youtube.com/watch?v={video_id}"}
        if video:
            params["video"] = "true"
        for key in keys:
            async with session.get(
                f"{self.api_url}/api/track",
                params=params,
                headers={"X-API-Key": key},
            ) as resp:
                try:
                    data = await resp.json(content_type=None)
                except Exception:
                    data = {}
                if not isinstance(data, dict):
                    data = {}
                if resp.status in (401, 402, 403, 429):
                    # 402/403 on a video request can mean the plan has no video
                    self._pause_key(
                        key,
                        f"was refused (HTTP {resp.status} {data.get('message', '')})",
                        video_only=video and resp.status in (402, 403),
                    )
                    continue
                if resp.status != 200:
                    logger.warning(f"⚠️ OneGrab HTTP {resp.status} for {video_id}: {data.get('message', '')}")
                    return None
                return data
        return None

    async def _download(self, video_id: str, video: bool) -> Optional[str]:
        # the session's default 5 minute limit is too short for big videos
        timeout = aiohttp.ClientTimeout(total=None, sock_connect=30)
        async with aiohttp.ClientSession(timeout=timeout) as session:
            data = await self._track(session, video_id, video)
            if data is None:
                return None

            link = data.get("cdnurl") or ""
            if not link:
                logger.warning(f"⚠️ OneGrab returned no file for {video_id}")
                return None
            if video and data.get("is_video") is False:
                logger.warning(f"⚠️ OneGrab has no video for {video_id}")
                return None

            os.makedirs("downloads", exist_ok=True)
            match = _TG_LINK.match(link)
            if match:
                return await self._from_telegram(video_id, match.group(1), int(match.group(2)), video)
            return await self._from_url(session, video_id, link, video)

    @staticmethod
    def _cache_ext(ext: str, video: bool) -> str:
        # The download cache tells audio and video apart by the extension
        if video:
            return ext if ext in _VIDEO_EXTS else ".mkv"
        return ".m4a" if ext in _VIDEO_EXTS else ext

    async def _from_telegram(self, video_id: str, channel: str, message_id: int, video: bool) -> Optional[str]:
        from HasiiMusic import app, userbot

        message = None
        # The bot can read public channels; an assistant account is the backup
        for client in [app, *getattr(userbot, "clients", [])[:1]]:
            try:
                found = await client.get_messages(channel, message_id)
                if found and (found.audio or found.document or found.video or found.voice):
                    message = found
                    break
            except Exception as e:
                logger.debug(f"OneGrab: could not read t.me/{channel}/{message_id}: {e}")
        if not message:
            logger.warning(f"⚠️ OneGrab file t.me/{channel}/{message_id} could not be read.")
            return None

        media = message.audio or message.document or message.video or message.voice
        ext = Path(getattr(media, "file_name", None) or "").suffix.lower()
        if ext not in _AUDIO_EXTS | _VIDEO_EXTS:
            ext = _MIME_EXT.get(getattr(media, "mime_type", "") or "", ".mp4" if video else ".mp3")

        final = f"downloads/{video_id}{self._cache_ext(ext, video)}"
        part = os.path.abspath(final + ".part")  # absolute: relative paths resolve elsewhere
        try:
            saved = await message.download(file_name=part)
            if not saved:
                return None
            os.replace(saved, final)
            return final
        finally:
            if os.path.exists(part):
                os.remove(part)

    async def _from_url(self, session: aiohttp.ClientSession, video_id: str, link: str, video: bool) -> Optional[str]:
        async with session.get(link) as resp:
            if resp.status != 200:
                logger.warning(f"⚠️ OneGrab file download HTTP {resp.status} for {video_id}")
                return None
            ext = _MIME_EXT.get(resp.content_type, ".mp4" if video else ".mp3")
            final = f"downloads/{video_id}{self._cache_ext(ext, video)}"
            part = final + ".part"
            try:
                with open(part, "wb") as f:
                    async for chunk in resp.content.iter_chunked(128 * 1024):
                        f.write(chunk)
                os.replace(part, final)
                return final
            finally:
                if os.path.exists(part):
                    os.remove(part)
