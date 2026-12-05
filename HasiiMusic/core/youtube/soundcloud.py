# ==============================================================================
# soundcloud.py - SoundCloud fallback
# ==============================================================================
# When YouTube refuses an audio download, find the same song on SoundCloud and
# download that instead, so the track still plays. Audio only: video playback
# and live streams have no fallback. Disable with SOUNDCLOUD_FALLBACK=False.
# ==============================================================================

import asyncio
import re
import unicodedata
from pathlib import Path
from typing import Optional

import aiohttp
import yt_dlp
from py_yt import VideosSearch

from HasiiMusic import config, logger

# Words that describe the upload, not the song
_NOISE = {
    "official", "video", "audio", "music", "lyric", "lyrics", "lyrical", "hd", "4k",
    "full", "song", "mv", "visualizer", "ft", "feat", "featuring", "new",
}
# Different versions of a song: only accepted if the YouTube title asks for them
# Matched anywhere, because uploaders often glue them ("SlowedReverb")
_VERSION_PARTS = (
    "remix", "slowed", "reverb", "sped up", "spedup", "nightcore", "karaoke",
    "instrumental", "mashup", "bootleg", "lofi", "lo-fi", "tiktok",
)
# Matched as whole words only ("cover" must not match "discover")
_VERSION_WORDS = ("cover", "live", "8d", "flip")
_TIMEOUT = 90  # seconds for search + download


def _words(text: str) -> list[str]:
    # Letters, digits and combining marks (needed for Sinhala/Tamil) form words
    cleaned = "".join(
        c if unicodedata.category(c)[0] in "LNM" or c == "‍" else " "
        for c in text.lower()
    )
    return [w for w in cleaned.split() if w not in _NOISE]


def build_query(title: str) -> str:
    bare = re.sub(r"[\(\[\{].*?[\)\]\}]", " ", title)  # "(Official Video)" etc.
    words = _words(bare) or _words(title)
    return " ".join(list(dict.fromkeys(words))[:8])


def _other_version(found: str, original: str) -> bool:
    found, original = found.lower(), original.lower()
    if any(v in found and v not in original for v in _VERSION_PARTS):
        return True
    return any(
        re.search(rf"\b{v}\b", found) and not re.search(rf"\b{v}\b", original)
        for v in _VERSION_WORDS
    )


def pick_match(entries: list[dict], title: str, duration: int) -> Optional[dict]:
    """Best SoundCloud result that is plausibly the same recording, or None."""
    wanted = set(_words(title))
    best, best_score = None, 0.0
    for entry in entries:
        if not entry:
            continue
        found_title = f"{entry.get('title', '')} {entry.get('uploader', '')}"
        length = int(entry.get("duration") or 0)
        if duration:
            if abs(length - duration) > max(10, duration * 0.07):
                continue  # other edit, or a 30 second preview
        elif length < 60:
            continue
        if _other_version(found_title, title):
            continue
        found = set(_words(found_title))
        name = set(_words(entry.get("title", "")))
        if not wanted or not name:
            continue
        # share of the SoundCloud title that appears in the YouTube title, and back
        precision = len(name & wanted) / len(name)
        coverage = len(found & wanted) / len(wanted)
        if len(found & wanted) < min(2, len(wanted)) or max(precision, coverage) < 0.5:
            continue
        score = precision + coverage - (abs(length - duration) / 100 if duration else 0)
        if score > best_score:
            best, best_score = entry, score
    return best


def _parse_duration(value) -> int:
    try:
        total = 0
        for part in str(value).split(":"):
            total = total * 60 + int(part)
        return total
    except ValueError:
        return 0


class SoundCloudFallback:
    def __init__(self, storage_manager):
        self._storage = storage_manager
        self._locks: dict[str, asyncio.Lock] = {}

    async def _youtube_info(self, video_id: str) -> tuple[str, int]:
        # Full title and duration, without touching YouTube's blocked player API
        try:
            results = await VideosSearch(video_id, limit=5).next()
            for item in (results or {}).get("result", []):
                if item.get("id") == video_id:
                    return item.get("title") or "", _parse_duration(item.get("duration"))
        except Exception as e:
            logger.debug(f"SoundCloud fallback: search lookup failed for {video_id}: {e}")
        try:
            async with aiohttp.ClientSession() as session:
                async with session.get(
                    "https://www.youtube.com/oembed",
                    params={"url": f"https://www.youtube.com/watch?v={video_id}", "format": "json"},
                    timeout=aiohttp.ClientTimeout(total=8),
                ) as resp:
                    if resp.status == 200:
                        data = await resp.json(content_type=None)
                        return data.get("title") or "", 0
        except Exception as e:
            logger.debug(f"SoundCloud fallback: oEmbed failed for {video_id}: {e}")
        return "", 0

    def _search_and_download(self, video_id: str, title: str, duration: int) -> Optional[str]:
        base = {"quiet": True, "no_warnings": True, "noprogress": True, "noplaylist": True, "socket_timeout": 20, "retries": 2}
        # The full title first, then just its first part ("Song | Artist | Label")
        queries = [build_query(title), build_query(re.split(r"\|| - ", title)[0])]
        match = None
        for query in dict.fromkeys(q for q in queries if q):
            # ignoreerrors: one unavailable result must not discard the others
            with yt_dlp.YoutubeDL({**base, "ignoreerrors": True}) as ydl:
                found = ydl.extract_info(f"scsearch8:{query}", download=False)
            match = pick_match((found or {}).get("entries") or [], title, duration)
            if match:
                break
        if not match:
            logger.info(f"SoundCloud has no matching track for '{title[:50]}'.")
            return None
        opts = {
            **base,
            # same name pattern as YouTube downloads, so the cache finds it
            "outtmpl": f"downloads/{video_id}.%(ext)s",
            "format": "bestaudio/best",
        }
        with yt_dlp.YoutubeDL(opts) as ydl:
            ydl.extract_info(match.get("webpage_url") or match["url"], download=True)
        path = self._storage.locate_download_file(video_id, video=False)
        if path:
            logger.info(
                f"🟠 Playing from SoundCloud: '{(match.get('title') or '')[:50]}' ({Path(path).name})"
            )
        return path

    async def fetch(self, video_id: str) -> Optional[str]:
        if not config.SOUNDCLOUD_FALLBACK or not re.fullmatch(r"[A-Za-z0-9_-]{11}", video_id):
            return None
        async with self._locks.setdefault(video_id, asyncio.Lock()):
            existing = self._storage.locate_download_file(video_id, video=False)
            if existing and self._storage.is_valid_file(existing):
                return existing
            title, duration = await self._youtube_info(video_id)
            if not title:
                return None
            try:
                path = await asyncio.wait_for(
                    asyncio.to_thread(self._search_and_download, video_id, title, duration), _TIMEOUT
                )
            except Exception as e:
                logger.warning(f"⚠️ SoundCloud fallback failed for {video_id}: {type(e).__name__}: {e}")
                return None
            return path if path and self._storage.is_valid_file(path) else None
