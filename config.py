import os
from dotenv import load_dotenv

load_dotenv()

# Bot Token
DISCORD_TOKEN = os.getenv("DISCORD_TOKEN")

# Server Config
GUILD_ID = int(os.getenv("GUILD_ID", 0))
SUPPORT_CATEGORY_ID = int(os.getenv("SUPPORT_CATEGORY_ID", 0))
ARCHIVE_CATEGORY_ID = int(os.getenv("ARCHIVE_CATEGORY_ID", 0))
MODERATOR_ROLE_ID = int(os.getenv("MODERATOR_ROLE_ID", 0))

# Features
TICKET_COOLDOWN = 60
