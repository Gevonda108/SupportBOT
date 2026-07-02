import os
import asyncio
import discord
from dotenv import load_dotenv
from discord.ext import commands
import config

load_dotenv()

intents = discord.Intents.default()
intents.message_content = True
intents.guilds = True
bot = commands.Bot(command_prefix='!', intents=intents)

async def main():
    for filename in os.listdir('cogs'):
        if filename.endswith('.py') and filename != '__init__.py':
            await bot.load_extension(f'cogs.{filename[:-3]}')
    print('loaded extensions')
    print('commands:', [c.name for c in bot.tree.walk_commands()])

asyncio.run(main())
