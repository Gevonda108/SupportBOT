import discord
from discord.ext import commands
from discord import app_commands
from database import models

faqs = {}


def load_faqs():
    """Load FAQ entries from SQLite."""
    global faqs
    faqs = models.load_faqs()


def add_faq_entry(category: str, question: str, answer: str):
    """Add a FAQ entry from a ticket or moderator action."""
    return models.add_faq_entry(category, question, answer)


class FAQCog(commands.Cog):
    def __init__(self, bot):
        self.bot = bot
        load_faqs()
    
    @app_commands.command(name="faq", description="See frequently asked questions")
    async def show_faq(self, interaction: discord.Interaction):
        """Show FAQ"""
        load_faqs()
        if not faqs:
            await interaction.response.send_message("No FAQs yet", ephemeral=True)
            return

        embed = discord.Embed(title="❓ FAQ", description="Pick a category or search", color=discord.Color.green())

        view = discord.ui.View()
        for cat in faqs.keys():
            button = discord.ui.Button(label=cat, style=discord.ButtonStyle.primary)
            button.callback = lambda i, c=cat: show_category(i, c)
            view.add_item(button)

        search_button = discord.ui.Button(label="Search FAQs", style=discord.ButtonStyle.secondary)
        search_button.callback = lambda i: search_faqs_prompt(i)
        view.add_item(search_button)

        await interaction.response.send_message(embed=embed, view=view, ephemeral=True)


async def show_category(interaction: discord.Interaction, category: str):
    """Show FAQ category."""
    load_faqs()
    if category not in faqs:
        await interaction.response.send_message("Category not found", ephemeral=True)
        return

    questions = faqs[category]
    embed = discord.Embed(title=f"❓ {category}", description="Pick a question", color=discord.Color.blue())

    view = discord.ui.View()
    for q in questions:
        button = discord.ui.Button(label=q["question"][:80], style=discord.ButtonStyle.secondary)
        button.callback = lambda i, question=q["question"], answer=q["answer"]: show_answer(i, question, answer)
        view.add_item(button)

    await interaction.response.send_message(embed=embed, view=view, ephemeral=True)


async def show_answer(interaction: discord.Interaction, question: str, answer: str):
    """Show a single answer."""
    embed = discord.Embed(title=question, description=answer, color=discord.Color.gold())
    await interaction.response.send_message(embed=embed, ephemeral=True)


async def search_faqs_prompt(interaction: discord.Interaction):
    """Prompt the user for a search query."""
    await interaction.response.send_modal(FAQSearchModal())


class FAQSearchModal(discord.ui.Modal, title="Search FAQs"):
    query = discord.ui.TextInput(label="Search", placeholder="Type a keyword", required=True)

    async def on_submit(self, interaction: discord.Interaction):
        results = models.search_faqs(self.query.value.strip())
        if not results:
            await interaction.response.send_message("No matching FAQ entries found.", ephemeral=True)
            return

        embed = discord.Embed(title="🔎 FAQ Search Results", description="Matches found", color=discord.Color.purple())
        for item in results[:5]:
            embed.add_field(name=item["question"], value=item["answer"][:100], inline=False)
        await interaction.response.send_message(embed=embed, ephemeral=True)


async def setup(bot):
    await bot.add_cog(FAQCog(bot))
