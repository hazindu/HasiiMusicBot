# ==============================================================================
# cookies.py - YouTube Cookies Manager
# ==============================================================================
# This file manages the downloading and loading of YouTube cookies.
# Features:
# - Downloads cookies from an external raw URL
# - Caches and randomizes cookies for requests
# - Hands each yt-dlp run a private copy of the cookie file. yt-dlp rewrites
#   the cookie file it is given when it finishes, so parallel runs sharing one
#   file overwrite each other, and one response that clears the login would
#   leave every later request with dead cookies.
# ==============================================================================

import os
import random
import shutil
import tempfile
import time
from urllib.parse import urlparse

import aiohttp
from HasiiMusic import config, logger

_TEMP_DIR = os.path.join(tempfile.gettempdir(), "hasii-cookie-copies")
_TEMP_MAX_AGE = 1800  # seconds a private copy is kept (downloads are far shorter)

class CookieManager:
    def __init__(self):
        self.cookies = []  # List of available cookie files
        self.checked = False  # Whether cookies directory has been checked
        self.warned = False  # Whether missing cookies warning has been shown
        shutil.rmtree(_TEMP_DIR, ignore_errors=True)  # copies left by a previous run

    @staticmethod
    def _private_copy(path: str) -> str:
        # A throwaway copy for one yt-dlp run; the original file is never rewritten
        try:
            os.makedirs(_TEMP_DIR, exist_ok=True)
            now = time.time()
            for name in os.listdir(_TEMP_DIR):
                old = os.path.join(_TEMP_DIR, name)
                if now - os.path.getmtime(old) > _TEMP_MAX_AGE:
                    os.remove(old)
            fd, copy = tempfile.mkstemp(prefix="cookies-", suffix=".txt", dir=_TEMP_DIR)
            os.close(fd)
            shutil.copyfile(path, copy)
            return copy
        except OSError as e:
            logger.warning(f"Could not make a private cookie copy ({e}); using the file directly.")
            return path

    def get_cookies(self):
        if not self.checked:
            if os.path.exists("HasiiMusic/cookies"):
                for file in os.listdir("HasiiMusic/cookies"):
                    if file.endswith(".txt"):
                        self.cookies.append(file)
            self.checked = True
        if not self.cookies:
            if not self.warned:
                self.warned = True
                logger.warning("Cookies are missing; downloads might fail.")
            return None
        path = f"HasiiMusic/cookies/{random.choice(self.cookies)}"
        if config.COOKIE_WRITE_BACK:
            return path
        return self._private_copy(path)

    @staticmethod
    def raw_url(url: str) -> str:
        # get the raw link for a paste url
        parsed = urlparse(url if "://" in url else f"https://{url}")
        host = parsed.netloc.lower().removeprefix("www.")
        parts = [p for p in parsed.path.split("/") if p]
        if not parts:
            return url

        if host in ("batbin.me", "pastebin.com"):
            # batbin.me/<id> or batbin.me/raw/<id>
            return f"https://{host}/raw/{parts[-1]}"
        if host == "paste.ee":
            # paste.ee/p/<id> or paste.ee/r/<id>
            return f"https://paste.ee/r/{parts[-1]}"
        if host == "rentry.co":
            # rentry.co/<id> or rentry.co/<id>/raw
            return f"https://rentry.co/{parts[0]}/raw"
        return url

    def clear(self) -> int:
        # Delete all stored cookie files so stale ones are never picked again
        removed = 0
        if os.path.isdir("HasiiMusic/cookies"):
            for file in os.listdir("HasiiMusic/cookies"):
                if file.endswith(".txt"):
                    try:
                        os.remove(f"HasiiMusic/cookies/{file}")
                        removed += 1
                    except OSError as e:
                        logger.error(f"❌ Could not remove {file}: {e}")
        self.cookies = []
        self.checked = True
        self.warned = False
        return removed

    def add_file(self, content: bytes) -> str:
        # Store raw cookie content as a new cookie file and register it
        os.makedirs("HasiiMusic/cookies", exist_ok=True)
        name = f"cookie{random.randint(10000, 99999)}.txt"
        with open(f"HasiiMusic/cookies/{name}", "wb") as fw:
            fw.write(content)
        self.cookies.append(name)
        self.checked = True
        return name

    @staticmethod
    def looks_valid(content: bytes) -> bool:
        # Netscape cookie file that includes YouTube/Google cookies
        text = content.decode("utf-8", errors="ignore")
        return len(text) >= 50 and (".youtube.com" in text or ".google.com" in text)

    async def save_cookies(self, urls: list[str]) -> None:
        logger.info("🍪 Saving cookies from urls...")
        saved_count = 0
        os.makedirs("HasiiMusic/cookies", exist_ok=True)
        for url in urls:
            try:
                path = f"HasiiMusic/cookies/cookie{random.randint(10000, 99999)}.txt"
                link = self.raw_url(url)
                async with aiohttp.ClientSession() as session:
                    async with session.get(link) as resp:
                        if resp.status != 200:
                            logger.error(f"❌ Cookie download failed: HTTP {resp.status} from {url}")
                            continue
                        content = await resp.read()
                        if not content or len(content) < 50:
                            logger.error(f"❌ Cookie file empty or invalid from {url}")
                            continue
                        with open(path, "wb") as fw:
                            fw.write(content)
                        if os.path.exists(path) and os.path.getsize(path) > 0:
                            saved_count += 1
                            # Update cookie list
                            cookie_filename = os.path.basename(path)
                            if cookie_filename not in self.cookies:
                                self.cookies.append(cookie_filename)
                            logger.info(f"✅ Saved: {cookie_filename} ({len(content)} bytes)")
            except Exception as e:
                logger.error(f"❌ Cookie download error from {url}: {e}")
        
        # Refresh cookie list
        self.checked = True
        
        if saved_count > 0:
            logger.info(f"✅ Cookies saved. ({saved_count} file(s))")
        else:
            logger.error("❌ No cookies saved! Check COOKIE_URL in .env. YouTube downloads will fail!")
