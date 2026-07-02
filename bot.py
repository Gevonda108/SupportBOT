import discord
from discord.ext import commands
import os
from dotenv import load_dotenv
import config
from server_setup import ensure_guild_setup

load_dotenv()

BASE_DIR = os.path.dirname(os.path.realpath(__file__))
COGS_DIR = os.path.join(BASE_DIR, "cogs")

# Create bot
intents = discord.Intents.default()
intents.message_content = True
intents.guilds = True

bot = commands.Bot(command_prefix="!", intents=intents)


@bot.event
async def on_ready():
    print(f"Bot online: {bot.user}")
    try:
        if bot.guilds:
            for guild in bot.guilds:
                try:
                    synced = await bot.tree.sync(guild=guild)
                    print(f"Synced {len(synced)} commands for {guild.name}")
                except Exception as sync_error:
                    print(f"Failed to sync commands for {guild.name}: {sync_error}")
        else:
            synced = await bot.tree.sync()
            print(f"Synced {len(synced)} global commands")

        print("Registered tree commands:", [c.name for c in bot.tree.walk_commands()])

        for guild in bot.guilds:
            try:
                await ensure_guild_setup(guild, config)
                print(f"Ensured setup for {guild.name}")
            except Exception as setup_error:
                print(f"Setup error for {guild.name}: {setup_error}")
    except Exception as e:
        print(f"Error syncing: {e}")


@bot.event
async def on_guild_join(guild: discord.Guild):
    try:
        await ensure_guild_setup(guild, config)
        try:
            synced = await bot.tree.sync(guild=guild)
            print(f"Synced {len(synced)} commands for new guild {guild.name}")
        except Exception as sync_error:
            print(f"Failed to sync commands for joined guild {guild.name}: {sync_error}")
        print(f"Joined and configured server: {guild.name}")
    except Exception as error:
        print(f"Failed to configure joined server {guild.name}: {error}")





@bot.event
async def on_app_command_error(interaction: discord.Interaction, error: Exception):
    print(f"App command error for {interaction.command}: {error}")
    try:
        await interaction.response.send_message("An error occurred while processing this command.", ephemeral=True)
    except Exception:
        pass


async def main():
    for filename in os.listdir(COGS_DIR):
        if filename.endswith(".py") and filename != "__init__.py":
            try:
                await bot.load_extension(f"cogs.{filename[:-3]}")
                print(f"Loaded {filename[:-3]}")
            except Exception as e:
                print(f"Error loading {filename}: {e}")
    
    await bot.start(config.DISCORD_TOKEN)


if __name__ == "__main__":
    import asyncio
    asyncio.run(main())
