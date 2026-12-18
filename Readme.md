<div align="center">

# 🎵 ˹ʜᴀꜱɪɪ ꭙ ᴍᴜꜱɪᴄ˼
### A Modern Telegram Music Bot for High-Quality Voice Chat Streaming

<br>

[![Python](https://img.shields.io/badge/Python-3.10+-3776AB?style=for-the-badge&logo=python&logoColor=white)](https://www.python.org/)
![Repo Views](https://komarev.com/ghpvc/?username=hazindu-HasiiMusicBot&label=Repo%20views&color=0e75b6&style=for-the-badge)
[![License: GPL v3](https://img.shields.io/badge/License-GPLv3-blue.svg?style=for-the-badge)](LICENSE)
[![Telegram Support](https://img.shields.io/badge/Telegram-Support-26A5E4?style=for-the-badge&logo=telegram&logoColor=white)](https://t.me/Hasindu_Lakshan)

<img src="https://github.com/user-attachments/assets/0a447dfd-961f-4f81-87e1-976392320c49" alt="Hasii Music" width="720" height="auto"/>

Open-source Telegram music bot built with **Python**, **Pyrogram**, **PyTgCalls** and **FFmpeg**.<br>
Delivering fast, reliable and high-quality audio streaming directly to Telegram voice chats.

</div>

---

---

# 📖 About

**˹ʜᴀꜱɪɪ ᴍᴜꜱɪᴄ˼** is a powerful and modern Telegram music bot built for seamless voice chat streaming. It enables users to play music directly in Telegram voice chats using YouTube links, search queries, and live radio stations while offering administrators complete control over playback. Designed with performance, stability, and simplicity in mind, the project combines modern asynchronous technologies to provide a fast, reliable, and highly customizable music streaming experience. Whether you're hosting a small community or managing a large Telegram group, Hasii Music is built to deliver consistent performance with minimal configuration.

---

# ⭐ Why Hasii Music?

Choosing the right Telegram music bot shouldn't mean sacrificing performance, reliability, or ease of deployment. Hasii Music is designed with developers and communities in mind, providing a clean architecture, modern technologies, and powerful features while remaining simple to deploy and maintain.

### Highlights

- 🚀 Fast and lightweight architecture
- 🎵 High-quality voice chat streaming
- 🎧 YouTube search and direct URL playback
- 📻 Built-in live radio support
- 📝 Smart queue management
- 🛡 Powerful administrator controls
- 👥 User authorization system
- 🔄 Automatic voice chat cleanup
- 🐳 Docker and Docker Compose support
- ⚙️ Environment-based configuration
- 📂 Modular and maintainable codebase
- ❤️ Open-source under the GPL-3.0 License

---

# ✨ Features

### 🎵 High-Quality Audio Streaming

Experience smooth and crystal-clear music playback optimized for Telegram voice chats using the Opus codec and FFmpeg.

### 🎧 YouTube Integration

Play music instantly from:

- YouTube links
- Search queries
- Supported playlists

### 📻 Live Radio Streaming

Access and stream a collection of online radio stations directly within Telegram voice chats.

### 📝 Smart Queue Management

Manage playlists effortlessly with a built-in queue system.

- Add songs
- View queue
- Skip tracks
- Clear queue

### ⚡ Optimized Performance

Built with asynchronous libraries for efficient resource usage and responsive performance.

### 🎛 Playback Controls

Complete playback management with support for:

- Play
- Pause
- Resume
- Skip
- Stop
- Seek

### 👥 Authorization System

Restrict playback controls to:

- Chat administrators
- Authorized users
- Bot owner
- Sudo users

### 🔄 Automatic Voice Chat Cleanup

Automatically detects inactive voice chats and leaves them to conserve server resources.

### 🐳 Docker Ready

Deploy effortlessly using Docker or Docker Compose for a consistent production environment.

### 🔧 Easy Configuration

Configure the bot entirely through environment variables without modifying the source code.

---

# 🏗 Tech Stack

| Category | Technology |
|-----------|------------|
| Language | Python 3.10+ |
| Telegram Framework | Pyrogram |
| Voice Chat | PyTgCalls |
| Database | MongoDB |
| Media Processing | FFmpeg |
| Runtime | Deno |
| Containerization | Docker & Docker Compose |
| Version Control | Git |

---

# 📋 Requirements

Before deploying **˹ʜᴀꜱɪɪ ᴍᴜꜱɪᴄ˼**, ensure your system meets the following requirements.

| Software | Version |
|-----------|---------|
| Python | 3.10 or higher |
| FFmpeg | Latest |
| Deno | Latest |
| MongoDB | Atlas or Self-hosted |
| Git | Latest |

### 🔧 Installing Prerequisites (Linux/Ubuntu)

Before starting, install the required runtimes:

```bash
# Install FFmpeg
sudo apt update && sudo apt install ffmpeg -y

# Install Deno
curl -fsSL https://deno.land/x/install/install.sh | sh

```

---

# 🚀 Quick Start

Clone the repository.

```bash
git clone https://github.com/hazindu/HasiiMusicBot.git
```

Move into the project directory.

```bash
cd HasiiMusicBot
```

Install the required dependencies.

```bash
pip install -r requirements.txt
```

Create your environment configuration.

```bash
cp sample.env .env
```

Update the values inside `.env`.


Start the bot in another session.

```bash
bash start
```

---

# ⚙️ Environment Variables

Create a `.env` file in the project's root directory.

```env
# Telegram API
API_ID=
API_HASH=
BOT_TOKEN=

# MongoDB
MONGO_DB_URI=

# Bot Configuration
OWNER_ID=
LOGGER_ID=

# Assistant Account
STRING_SESSION=

# Essential
COOKIE_URL=

# Optional: OneGrab download API (see "YouTube Downloads" below)
# Several keys can be listed, separated by spaces.
ONEGRAB_API_KEY=
```

| Variable | Description |
|-----------|-------------|
| `API_ID` | Telegram API ID obtained from **my.telegram.org** |
| `API_HASH` | Telegram API Hash |
| `BOT_TOKEN` | Bot Token received from **@BotFather** |
| `MONGO_DB_URI` | MongoDB connection URI |
| `OWNER_ID` | Telegram User ID of the bot owner |
| `LOGGER_ID` | Group ID used for bot logs |
| `STRING_SESSION` | Pyrogram String Session for the assistant account |
| `COOKIE_URL` | YouTube cookies URL |
| `ONEGRAB_API_KEY` | *(Optional)* OneGrab API key(s). Several keys can be separated by spaces; one is picked at random per download |

---

# 🎧 YouTube Downloads

YouTube often blocks datacenter/VPS IPs with *"Sign in to confirm you're not a bot"*, and cookies can expire within hours. To keep songs playing, audio is fetched in this order:

1. **Cache** – a file already in `downloads/`
2. **OneGrab API** – used only when `ONEGRAB_API_KEY` is set; YouTube never sees your server
3. **yt-dlp + cookies** – set `COOKIE_URL` (or use the sudo `/cookies` command)
4. **SoundCloud** – automatic match by title and duration when YouTube refuses

The bot does not need PO tokens, WARP or Docker helpers for this.

## OneGrab API (recommended)

1. Open **@FallenApiBot** on Telegram and get an API key.
2. Add it to `.env`:

```env
ONEGRAB_API_KEY=your_key
```

Several keys (for a higher daily limit) go on one line:

```env
ONEGRAB_API_KEY=key1 key2 key3 key4
```

- Each request uses a random key; a key that is refused (limit reached/invalid) is skipped for 1 hour and the others are used.
- When every key is refused the bot falls back to yt-dlp and then SoundCloud.
- Keys are never written to the logs. Keep them only in `.env`.
- Leave it empty to disable the API. It is used for both audio and video (`/vplay`); live streams always use yt-dlp.
- Optional: `ONEGRAB_API_URL` (default `https://api.onegrab.fun`), `SOUNDCLOUD_FALLBACK=False` to disable SoundCloud, `YT_PROXY` to route yt-dlp through a proxy.

---

# 🛠 Installation

## Local Installation

Clone the repository.

```bash
git clone https://github.com/hazindu/HasiiMusicBot.git
```

Enter the project directory.

```bash
cd HasiiMusicBot
```

Install Python dependencies.

```bash
pip install -r requirements.txt
```

Create the environment file.

```bash
cp sample.env .env
```

Configure all required environment variables.


Start the bot.

```bash
bash start
```

---

## Docker (recommended)

Docker keeps the bot running for you: it restarts after a crash or a server reboot, and the setup is the same on every server.

**1. Install Docker** (Ubuntu, once). Skip this if `docker compose version` already works.

```bash
curl -fsSL https://get.docker.com | sh
```

**2. Get the code and create your `.env`.**

```bash
git clone https://github.com/hazindu/HasiiMusicBot.git
cd HasiiMusicBot
cp sample.env .env
nano .env
```

Every line in `.env` must be `KEY=VALUE`, a `#` comment or empty. Docker is stricter than Python here: a stray line such as a shell command stops it from starting.

**3. Start the bot.** The first build takes a few minutes.

```bash
docker compose up -d --build
```

**4. Check that it works.**

```bash
docker compose ps
docker compose logs -f
```

Look for `Bot started successfully` in the log. `Ctrl+C` only stops watching; the bot keeps running.

### Everyday commands

| What | Command |
|---|---|
| Watch the log | `docker compose logs -f` |
| Restart | `docker compose restart` |
| Stop | `docker compose down` |
| Update to the latest code | `git pull && docker compose up -d --build` |
| Is it running? | `docker compose ps` |
| Remove old, unused images | `docker image prune -f` |

### What stays on the server
Downloaded songs (`downloads/`) and cookies (`HasiiMusic/cookies/`) are kept on the server and reused after a rebuild, so songs you played before are not downloaded again. Your `.env` stays too. If you use the radio, put your `radio.py` in `HasiiMusic/plugins/playback/` before you build.

### Moving from tmux to Docker
Stop the old bot first (`tmux kill-session -t HasiiMusic`). Two copies on the same Telegram sessions will fight each other.

---

## Auto Deploy (GitHub Actions)

[`.github/workflows/deploy.yml`](.github/workflows/deploy.yml) updates the server every time you push to `main` (or when you run it by hand from the **Actions** tab). It connects to the server, pulls `main`, and runs `docker compose up -d --build`.

Setup, once:

1. Finish the Docker steps above on the server, with the repo in `~/HasiiMusicBot` and a working `.env`.
2. In the GitHub repo open **Settings → Environments → production** and add these secrets: `HOST`, `USERNAME`, `PASSWORD`, `PORT` (your server's SSH details).
3. Push to `main`. The deploy shows up in the **Actions** tab.

---

# 📖 Commands

## 👤 User Commands

| Command | Description |
|---------|-------------|
| `/play <song/url>` | Play a song from a YouTube URL or search query |
| `/radio` | Browse available radio stations |
| `/queue` | Display the current music queue |
| `/ping` | Check the bot's latency and status |
| `/help` | Show the help menu |

---

## 🛡 Admin Commands

| Command | Description |
|---------|-------------|
| `/pause` | Pause the current playback |
| `/resume` | Resume playback |
| `/skip` | Skip the current track |
| `/next` | Play the next track in the queue |
| `/stop` | Stop playback |
| `/end` | Stop playback and clear the queue |
| `/seek <time>` | Seek to a specific timestamp |
| `/reload` | Reload administrator cache |

---

## 👑 Owner Commands

| Command | Description |
|---------|-------------|
| `/stats` | Display bot statistics |
| `/broadcast` | Broadcast a message to all served chats |
| `/addsudo` | Add a sudo user |
| `/rmsudo` | Remove a sudo user |

| `/maintenance` | Enable or disable maintenance mode |
| `/restart` | Restart the bot |
| `/logs` | Retrieve the latest bot logs |

---

# 📂 Project Structure

```text
HasiiMusicBot/
├── HasiiMusic/
│   ├── __init__.py
│   ├── __main__.py
│   ├── cookies/
│   ├── core/
│   ├── helpers/
│   ├── locales/
│   └── plugins/
│
├── config.py
├── sample.env
├── requirements.txt
├── Dockerfile
├── docker-compose.yml
├── setup
├── start
├── LICENSE
└── Readme.md
```

---

# 🤝 Contributing

Contributions are welcome and greatly appreciated.

Whether you're fixing bugs, improving documentation, optimizing performance, or adding new features, your contributions help make **˹ʜᴀꜱɪɪ ᴍᴜꜱɪᴄ˼** better for everyone.

Please read the [CONTRIBUTING.md](CONTRIBUTING.md) guide before opening an issue or submitting a pull request.

---

# 📞 Support

Need help with deployment or encountered an issue?

Feel free to reach out through the following platforms.

| Platform | Link |
|----------|------|
| 💻 GitHub Repository | https://github.com/hazindu/HasiiMusicBot |
| 📢 Telegram Channel | https://t.me/TheInfinityAI |
| 💬 Telegram Support | https://t.me/Hasindu_Lakshan |

If you discover a bug, please open a GitHub Issue with detailed information so it can be reproduced and fixed quickly.

---

# 🙏 Credits

This project would not have been possible without the amazing open-source community.

Special thanks to:

- **[Anony](https://github.com/AnonymousX1025)** — Inspiration for the original project.
- **[Pyrogram](https://github.com/pyrogram/pyrogram)** — Telegram MTProto framework.
- **[PyTgCalls](https://github.com/pytgcalls/pytgcalls)** — Telegram voice chat streaming library.
- **[FFmpeg](https://ffmpeg.org/)** — Audio processing and transcoding.

Thank you to everyone who has contributed through code, bug reports, feature suggestions, testing, and community support.

---

# 📄 License

This project is licensed under the **GNU General Public License v3.0 (GPL-3.0)**.

You are free to use, modify, and distribute this software. However, any derivative works must also be open-source and released under the exact same license. 

For more information, see the [LICENSE](LICENSE) file.

---

<div align="center">

## ⭐ Support the Project

If you find **˹ʜᴀꜱɪɪ ᴍᴜꜱɪᴄ˼** useful, consider giving this repository a ⭐ on GitHub.

Your support helps increase the project's visibility and encourages future development.

<br>

**Made with ❤️ by <a href="https://github.com/hazindu">Hasindu Nagolla</a>**

</div>
