import json
import os
from typing import Optional

import discord

BASE_DIR = os.path.dirname(os.path.realpath(__file__))
DATA_DIR = os.path.join(BASE_DIR, "data")
SETTINGS_PATH = os.path.join(DATA_DIR, "guild_settings.json")

DEFAULT_SUPPORT_CATEGORY_NAME = "Support Tickets"
DEFAULT_ARCHIVE_CATEGORY_NAME = "Archived Tickets"
DEFAULT_MODERATOR_ROLE_NAME = "Support Moderator"


def _ensure_data_dir():
    os.makedirs(DATA_DIR, exist_ok=True)


def load_guild_settings(settings_path: Optional[str] = None):
    """Load saved guild setup settings from disk."""
    _ensure_data_dir()
    path = settings_path or SETTINGS_PATH
    if not os.path.exists(path):
        return {}

    with open(path, "r", encoding="utf-8") as handle:
        try:
            return json.load(handle)
        except json.JSONDecodeError:
            return {}


def save_guild_settings(settings, settings_path: Optional[str] = None):
    """Persist guild setup settings to disk."""
    _ensure_data_dir()
    path = settings_path or SETTINGS_PATH
    with open(path, "w", encoding="utf-8") as handle:
        json.dump(settings, handle, indent=2)
    return path


def get_effective_setup_ids(guild_settings, guild_id, env_values=None):
    """Resolve effective category/role ids from saved settings or environment values."""
    env_values = env_values or {}
    guild_entry = guild_settings.get(str(guild_id), {}) if isinstance(guild_settings, dict) else {}

    def resolve_value(key):
        for value in [guild_entry.get(key), env_values.get(key)]:
            if value not in (None, "", 0, "0"):
                try:
                    return int(value)
                except (TypeError, ValueError):
                    return 0
        return 0

    return {
        "support_category_id": resolve_value("support_category_id"),
        "archive_category_id": resolve_value("archive_category_id"),
        "moderator_role_id": resolve_value("moderator_role_id"),
    }


async def ensure_guild_setup(guild: discord.Guild, config_module=None):
    """Ensure a guild has support/archive categories and a moderator role."""
    if config_module is None:
        import config

        config_module = config

    settings = load_guild_settings()
    guild_entry = settings.setdefault(str(guild.id), {})

    env_values = {
        "support_category_id": getattr(config_module, "SUPPORT_CATEGORY_ID", 0),
        "archive_category_id": getattr(config_module, "ARCHIVE_CATEGORY_ID", 0),
        "moderator_role_id": getattr(config_module, "MODERATOR_ROLE_ID", 0),
    }
    effective_ids = get_effective_setup_ids(settings, guild.id, env_values)

    support_category = None
    if effective_ids["support_category_id"]:
        support_category = guild.get_channel(effective_ids["support_category_id"])
    if not support_category:
        support_category = discord.utils.get(guild.categories, name=DEFAULT_SUPPORT_CATEGORY_NAME)
    if not support_category:
        support_category = await guild.create_category(
            DEFAULT_SUPPORT_CATEGORY_NAME,
            overwrites={guild.default_role: discord.PermissionOverwrite(view_channel=False)},
            reason="Create support ticket category",
        )

    archive_category = None
    if effective_ids["archive_category_id"]:
        archive_category = guild.get_channel(effective_ids["archive_category_id"])
    if not archive_category:
        archive_category = discord.utils.get(guild.categories, name=DEFAULT_ARCHIVE_CATEGORY_NAME)
    if not archive_category:
        archive_category = await guild.create_category(
            DEFAULT_ARCHIVE_CATEGORY_NAME,
            overwrites={guild.default_role: discord.PermissionOverwrite(view_channel=False)},
            reason="Create archive category",
        )

    mod_role = None
    if effective_ids["moderator_role_id"]:
        mod_role = guild.get_role(effective_ids["moderator_role_id"])
    if not mod_role:
        mod_role = discord.utils.get(guild.roles, name=DEFAULT_MODERATOR_ROLE_NAME)
    if not mod_role:
        mod_role = await guild.create_role(name=DEFAULT_MODERATOR_ROLE_NAME, mentionable=True)

    guild_entry["support_category_id"] = support_category.id
    guild_entry["archive_category_id"] = archive_category.id
    guild_entry["moderator_role_id"] = mod_role.id
    save_guild_settings(settings)

    return {
        "support_category": support_category,
        "archive_category": archive_category,
        "mod_role": mod_role,
    }
