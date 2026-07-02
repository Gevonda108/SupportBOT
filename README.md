# Discord Support Ticket Bot

A server-ready Discord support ticket bot with automatic category and role setup.

## Features

- `/support` to create a support ticket channel
- `/faq` to browse FAQs and search entries
- `/claim` for moderators to claim tickets
- `/setup` to create or refresh server support categories and moderator role
- Automatic category/role setup when the bot joins a guild
- SQLite storage for tickets and FAQ data

## Requirements

- Python 3.9+
- Discord bot token with `applications.commands` and `bot` OAuth2 scopes
- `discord.py==2.3.2`
- `python-dotenv==1.0.0`

## Installation

```bash
cd PROJECT
python -m pip install -r requirements.txt
```

## Configuration

1. Copy `.env.example` to `.env`
2. Add your bot token to `DISCORD_TOKEN`
3. Leave the following values blank to use automatic setup, or provide existing IDs if preferred:

```env
DISCORD_TOKEN=your_bot_token_here
GUILD_ID=
SUPPORT_CATEGORY_ID=
ARCHIVE_CATEGORY_ID=
MODERATOR_ROLE_ID=
```

## Running the bot

```bash
python bot.py
```

## Slash Commands

- `/support title description severity` — Create a ticket
- `/faq` — Browse FAQ content
- `/claim` — Claim the current ticket channel (moderators only)
- `/setup` — Force creation/refresh of support categories and moderator role

> If `/setup` does not appear immediately after inviting the bot, wait a few minutes or restart the bot.

## Project structure

```
PROJECT/
├── bot.py
├── config.py
├── server_setup.py
├── requirements.txt
├── .env.example
├── README.md
├── cogs/
│   ├── faq.py
│   └── support.py
├── data/
│   └── guild_settings.json
└── database/
    ├── db.py
    └── models.py
```

## Notes

- `server_setup.py` handles auto-creation of categories and the moderator role for each server.
- `database/db.py` initializes SQLite tables for tickets and FAQs.
- `data/guild_settings.json` stores per-guild setup IDs.

## Upcoming update

- Improved `/setup` feedback and faster slash command registration are planned in the next update.

## Ready to push

This repository is ready to commit and push to GitHub with the current server-friendly setup and documentation.
