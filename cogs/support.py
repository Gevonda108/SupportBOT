import discord
from discord.ext import commands
from discord import app_commands
from datetime import datetime, timedelta
import traceback
from database.models import create_ticket, update_ticket, load_tickets
from cogs.faq import add_faq_entry
import config
from server_setup import ensure_guild_setup, get_effective_setup_ids, load_guild_settings

ticket_counter = 0
user_cooldowns = {}


class TicketActionView(discord.ui.View):
    def __init__(self, bot, ticket_num):
        super().__init__(timeout=None)
        self.bot = bot
        self.ticket_num = ticket_num

    def is_mod(self, interaction: discord.Interaction):
        guild_settings = load_guild_settings()
        role_id = get_effective_setup_ids(guild_settings, interaction.guild.id, {
            "support_category_id": config.SUPPORT_CATEGORY_ID,
            "archive_category_id": config.ARCHIVE_CATEGORY_ID,
            "moderator_role_id": config.MODERATOR_ROLE_ID,
        }).get("moderator_role_id", 0)
        mod_role = interaction.guild.get_role(role_id)
        return mod_role and mod_role in interaction.user.roles

    @discord.ui.button(label="Close Ticket", style=discord.ButtonStyle.gray, custom_id="close_ticket")
    async def close_button(self, interaction: discord.Interaction, button: discord.ui.Button):
        tickets = load_tickets()
        ticket = tickets.get(self.ticket_num)
        if not ticket:
            await interaction.response.send_message("Ticket not found", ephemeral=True)
            return

        is_creator = interaction.user.id == ticket["creator_id"]
        if not (is_creator or self.is_mod(interaction)):
            await interaction.response.send_message("You don't have permission", ephemeral=True)
            return

        await interaction.response.send_message(
            "Do you want to delete this channel?",
            view=DeleteConfirmView(self.bot, self.ticket_num),
            ephemeral=True
        )

    @discord.ui.button(label="Archive Ticket", style=discord.ButtonStyle.red, custom_id="archive_ticket")
    async def archive_button(self, interaction: discord.Interaction, button: discord.ui.Button):
        tickets = load_tickets()
        ticket = tickets.get(self.ticket_num)
        if not ticket:
            await interaction.response.send_message("Ticket not found", ephemeral=True)
            return

        is_creator = interaction.user.id == ticket["creator_id"]
        if not (is_creator or self.is_mod(interaction)):
            await interaction.response.send_message("You don't have permission", ephemeral=True)
            return

        await interaction.response.send_message(
            "Do you want to move this ticket to archived and keep the channel?",
            view=ArchiveConfirmView(self.bot, self.ticket_num),
            ephemeral=True
        )

    @discord.ui.button(label="Add to FAQ", style=discord.ButtonStyle.green, custom_id="add_faq")
    async def faq_button(self, interaction: discord.Interaction, button: discord.ui.Button):
        if not self.is_mod(interaction):
            await interaction.response.send_message("Only mods can add FAQ entries", ephemeral=True)
            return
        await interaction.response.send_modal(AddFAQModal(self.ticket_num))

    @discord.ui.button(label="Update Severity", style=discord.ButtonStyle.blurple, custom_id="update_severity")
    async def severity_button(self, interaction: discord.Interaction, button: discord.ui.Button):
        if not self.is_mod(interaction):
            await interaction.response.send_message("Only mods can update severity", ephemeral=True)
            return
        await interaction.response.send_modal(SeverityModal(self.ticket_num))


class DeleteConfirmView(discord.ui.View):
    def __init__(self, bot, ticket_num):
        super().__init__(timeout=300)
        self.bot = bot
        self.ticket_num = ticket_num

    @discord.ui.button(label="Delete Channel", style=discord.ButtonStyle.danger)
    async def delete_channel(self, interaction: discord.Interaction, button: discord.ui.Button):
        ticket = load_tickets().get(self.ticket_num)
        if not ticket:
            await interaction.response.send_message("Ticket not found", ephemeral=True)
            return

        update_ticket(self.ticket_num, status="deleted")
        await interaction.response.send_message("Deleting the ticket channel now...", ephemeral=True)
        await interaction.channel.delete()

    @discord.ui.button(label="Keep Channel", style=discord.ButtonStyle.secondary)
    async def keep_channel(self, interaction: discord.Interaction, button: discord.ui.Button):
        await interaction.response.send_message("Channel kept.", ephemeral=True)


class ArchiveConfirmView(discord.ui.View):
    def __init__(self, bot, ticket_num):
        super().__init__(timeout=300)
        self.bot = bot
        self.ticket_num = ticket_num

    @discord.ui.button(label="Move to Archived", style=discord.ButtonStyle.success)
    async def move_archive(self, interaction: discord.Interaction, button: discord.ui.Button):
        ticket = load_tickets().get(self.ticket_num)
        if not ticket:
            await interaction.response.send_message("Ticket not found", ephemeral=True)
            return

        guild_settings = load_guild_settings()
        archive_id = get_effective_setup_ids(guild_settings, interaction.guild.id, {
            "support_category_id": config.SUPPORT_CATEGORY_ID,
            "archive_category_id": config.ARCHIVE_CATEGORY_ID,
            "moderator_role_id": config.MODERATOR_ROLE_ID,
        }).get("archive_category_id", 0)
        archive_category = discord.utils.get(interaction.guild.categories, id=archive_id)
        if archive_category:
            await interaction.channel.edit(category=archive_category, name=f"archived-{interaction.channel.name}")
        else:
            await interaction.response.send_message("Archive category not found. I can recreate it if you re-invite the bot or restart it.", ephemeral=True)
            return

        update_ticket(self.ticket_num, status="archived")
        await interaction.response.send_message("✅ Ticket moved to archived.", ephemeral=True)

    @discord.ui.button(label="Cancel", style=discord.ButtonStyle.secondary)
    async def cancel(self, interaction: discord.Interaction, button: discord.ui.Button):
        await interaction.response.send_message("Archive cancelled.", ephemeral=True)


class SeverityModal(discord.ui.Modal, title="Update Ticket Severity"):
    severity = discord.ui.TextInput(
        label="Severity",
        placeholder="low / medium / high / critical",
        required=True,
        max_length=20
    )

    def __init__(self, ticket_num: str):
        super().__init__()
        self.ticket_num = ticket_num

    async def on_submit(self, interaction: discord.Interaction):
        valid_severities = {"low", "medium", "high", "critical"}
        severity_value = self.severity.value.strip().lower()
        if severity_value not in valid_severities:
            await interaction.response.send_message(
                "Invalid severity. Use low, medium, high, or critical.",
                ephemeral=True
            )
            return

        ticket = update_ticket(self.ticket_num, severity=severity_value)
        if not ticket:
            await interaction.response.send_message("Ticket not found", ephemeral=True)
            return

        # Update embed if present
        async for message in interaction.channel.history(limit=50):
            if message.embeds:
                embed = message.embeds[0]
                if embed.title and self.ticket_num in embed.title:
                    fields = [field for field in embed.fields]
                    for field in fields:
                        if field.name.lower() == "severity":
                            field.value = severity_value.capitalize()
                    new_embed = discord.Embed.from_dict(embed.to_dict())
                    for index, field in enumerate(new_embed.fields):
                        if field.name.lower() == "severity":
                            new_embed.set_field_at(index, name=field.name, value=severity_value.capitalize(), inline=field.inline)
                    await message.edit(embed=new_embed)
                    break

        await interaction.response.send_message(
            f"✅ Severity updated to {severity_value.capitalize()}",
            ephemeral=True
        )


class AddFAQModal(discord.ui.Modal, title="Add FAQ Entry"):
    category = discord.ui.TextInput(label="FAQ Category", placeholder="e.g. Getting Started", required=True)
    question = discord.ui.TextInput(label="Question", placeholder="Enter the FAQ question", required=True)
    answer = discord.ui.TextInput(
        label="Answer",
        style=discord.TextStyle.long,
        placeholder="Enter the answer for this FAQ",
        required=True,
        max_length=1000
    )

    def __init__(self, ticket_num: str):
        super().__init__()
        self.ticket_num = ticket_num

    async def on_submit(self, interaction: discord.Interaction):
        add_faq_entry(self.category.value.strip(), self.question.value.strip(), self.answer.value.strip())
        await interaction.response.send_message("✅ FAQ entry added", ephemeral=True)


class SupportCog(commands.Cog):
    def __init__(self, bot):
        self.bot = bot
    
    @app_commands.command(name="support", description="Create a support ticket")
    @app_commands.describe(
        title="What's your issue?",
        description="Tell us more details",
        severity="How urgent is this issue?"
    )
    @app_commands.choices(
        severity=[
            app_commands.Choice(name="Low", value="low"),
            app_commands.Choice(name="Medium", value="medium"),
            app_commands.Choice(name="High", value="high"),
            app_commands.Choice(name="Critical", value="critical")
        ]
    )
    async def create_support_ticket(
        self,
        interaction: discord.Interaction,
        title: str,
        description: str,
        severity: app_commands.Choice[str]
    ):
        """Create a ticket"""
        global ticket_counter
        
        print(f"[support] invoked by {interaction.user.id} in guild {interaction.guild_id}")
        user_id = interaction.user.id
        tickets = load_tickets()
        print(f"[support] loaded tickets: {len(tickets)}")
        existing = [t for t in tickets.values() if t["creator_id"] == user_id and t["status"] in ("open", "claimed")]
        if existing:
            ticket_link = existing[0]["channel_id"]
            await interaction.response.send_message(
                "You already have an open ticket. Please use that ticket first.",
                ephemeral=True
            )
            return
        
        # Check cooldown
        if user_id in user_cooldowns:
            remaining = user_cooldowns[user_id] - datetime.now()
            if remaining.total_seconds() > 0:
                await interaction.response.send_message(
                    f"Wait {remaining.total_seconds():.0f}s before making another ticket",
                    ephemeral=True
                )
                return
        
        await interaction.response.defer(thinking=True, ephemeral=True)
        try:
            guild = interaction.guild
            setup = await ensure_guild_setup(guild, config)
            category = setup["support_category"]
            mod_role = setup["mod_role"]
            print(f"[support] category={category} mod_role={mod_role}")
            
            if not category:
                await interaction.followup.send("Category not set up", ephemeral=True)
                return
            
            ticket_num = f"ticket-{len(tickets) + 1}"
            while ticket_num in tickets:
                current_number = int(ticket_num.split("-")[1])
                ticket_num = f"ticket-{current_number + 1}"
            
            # Set up permissions
            overwrites = {
                guild.default_role: discord.PermissionOverwrite(view_channel=False),
                interaction.user: discord.PermissionOverwrite(view_channel=True, send_messages=True),
                guild.me: discord.PermissionOverwrite(view_channel=True, send_messages=True)
            }
            
            if mod_role:
                overwrites[mod_role] = discord.PermissionOverwrite(view_channel=True, send_messages=True)
            
            channel = await category.create_text_channel(ticket_num, overwrites=overwrites)
            
            # Save ticket
            create_ticket(ticket_num, user_id, channel.id, title, description, severity.value)
            
            # Send message with ticket action buttons
            embed = discord.Embed(title=f"📋 {ticket_num}", description=title, color=discord.Color.blue())
            embed.add_field(name="From", value=interaction.user.mention, inline=False)
            embed.add_field(name="Details", value=description[:500], inline=False)
            embed.add_field(name="Severity", value=severity.name, inline=True)
            embed.add_field(name="Status", value="Open", inline=True)
            
            view = TicketActionView(self.bot, ticket_num)
            await channel.send(embed=embed, view=view)
            
            # Reply to user
            await interaction.followup.send(f"✅ Ticket created: {channel.mention}", ephemeral=True)
            
            # Cooldown
            user_cooldowns[user_id] = datetime.now() + timedelta(seconds=config.TICKET_COOLDOWN)
            
        except Exception as e:
            print(f"[support] exception: {e}")
            traceback.print_exc()
            try:
                await interaction.followup.send(f"Error: {str(e)}", ephemeral=True)
            except Exception as exc:
                print(f"[support] followup fail: {exc}")
                traceback.print_exc()

    @app_commands.command(name="setup", description="Create or refresh support categories and mod role")
    @app_commands.checks.has_permissions(manage_guild=True)
    async def setup(self, interaction: discord.Interaction):
        """Create support/archive categories and moderator role if needed."""
        await interaction.response.defer(thinking=True, ephemeral=True)
        try:
            setup_info = await ensure_guild_setup(interaction.guild, config)
            support_category = setup_info["support_category"]
            archive_category = setup_info["archive_category"]
            mod_role = setup_info["mod_role"]

            await interaction.followup.send(
                f"✅ Setup complete.\n"
                f"Support category: {support_category.name} ({support_category.id})\n"
                f"Archive category: {archive_category.name} ({archive_category.id})\n"
                f"Moderator role: {mod_role.name} ({mod_role.id})",
                ephemeral=True
            )
        except app_commands.MissingPermissions:
            await interaction.followup.send("You need Manage Server permission to run this command.", ephemeral=True)
        except Exception as e:
            await interaction.followup.send(
                f"Setup failed: {e}. Check bot permissions for managing channels and roles.",
                ephemeral=True
            )

    @app_commands.command(name="claim", description="Claim a ticket")
    async def claim(self, interaction: discord.Interaction):
        """Claim a ticket"""
        guild_settings = load_guild_settings()
        role_id = get_effective_setup_ids(guild_settings, interaction.guild.id, {
            "support_category_id": config.SUPPORT_CATEGORY_ID,
            "archive_category_id": config.ARCHIVE_CATEGORY_ID,
            "moderator_role_id": config.MODERATOR_ROLE_ID,
        }).get("moderator_role_id", 0)
        mod_role = interaction.guild.get_role(role_id)
        if not mod_role or mod_role not in interaction.user.roles:
            await interaction.response.send_message("Only mods can claim tickets", ephemeral=True)
            return

        # Find ticket in current channel
        tickets = load_tickets()
        ticket = None
        for t_num, t_data in tickets.items():
            if t_data["channel_id"] == interaction.channel.id:
                ticket = (t_num, t_data)
                break

        if not ticket:
            await interaction.response.send_message("Not a ticket channel", ephemeral=True)
            return

        update_ticket(ticket[0], claimed_by=interaction.user.id, status="claimed")
        await interaction.response.send_message(f"✅ Claimed by {interaction.user.mention}")


async def setup(bot):
    await bot.add_cog(SupportCog(bot))
