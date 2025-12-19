# Discord.py 2.3+
# Объединённый бот:
# - Временные голосовые каналы "Рации"
# - Embed Editor с кнопками и webhook

import discord
from discord.ext import commands
from discord import app_commands
import asyncio
import re
import aiohttp
import os

# ===== НАСТРОЙКИ =====
TOKEN = "MTQxMzIwNjUyNDgzODQxNjU0MA.GStU6T.X096WuWuNDPLNBpebuR_T51eBEdbHpVCeWZy6o"  # лучше через переменные окружения

GUILD_ID = 607194286135443487

# Рации
ACTIVATOR_VOICE_CHANNEL_ID = 1451291756074238014
RADIO_CATEGORY_ID = 1451296357003563222

# Embed editor
EMBED_EDITOR_ROLE_ID = 1449447473171927231
# =====================

# ===== INTENTS =====
intents = discord.Intents.default()
intents.guilds = True
intents.voice_states = True
intents.members = True

bot = commands.Bot(command_prefix="!", intents=intents)

# ======================================================
# ===================== READY ==========================
# ======================================================
@bot.event
async def on_ready():
    await bot.tree.sync(guild=discord.Object(id=GUILD_ID))
    print(f"✅ Бот запущен как {bot.user}")

# ======================================================
# ===================== РАЦИИ ==========================
# ======================================================
def is_radio_duplicate(guild: discord.Guild, number: str) -> bool:
    for channel in guild.voice_channels:
        if (
            channel.category
            and channel.category.id == RADIO_CATEGORY_ID
            and channel.name.lower() == f"рация {number}".lower()
        ):
            return True
    return False


@bot.tree.command(
    name="рация",
    description="Создать временную рацию",
    guild=discord.Object(id=GUILD_ID)
)
@app_commands.describe(номер="Номер рации (пример: 228.1)")
async def radio(interaction: discord.Interaction, номер: str):
    member = interaction.user
    guild = interaction.guild

    if not member.voice or member.voice.channel.id != ACTIVATOR_VOICE_CHANNEL_ID:
        await interaction.response.send_message(
            "❌ Вы должны находиться в канале активации рации.",
            ephemeral=True
        )
        return

    if not re.fullmatch(r"\d+(\.\d+)?", номер):
        await interaction.response.send_message(
            "❌ Можно использовать ТОЛЬКО цифры. Пример: 228 или 228.1",
            ephemeral=True
        )
        return

    if is_radio_duplicate(guild, номер):
        await interaction.response.send_message(
            f"❌ Рация **{номер}** уже существует.",
            ephemeral=True
        )
        return

    category = guild.get_channel(RADIO_CATEGORY_ID)

    overwrites = {
        guild.default_role: discord.PermissionOverwrite(
            view_channel=False,
            connect=False
        )
    }

    channel = await guild.create_voice_channel(
        name=f"Рация {номер}",
        category=category,
        overwrites=overwrites
    )

    await member.move_to(channel)

    await interaction.response.send_message(
        f"📻 Рация **{номер}** создана!",
        ephemeral=True
    )


@bot.event
async def on_voice_state_update(member, before, after):
    channel = before.channel

    if not channel:
        return

    if not channel.category or channel.category.id != RADIO_CATEGORY_ID:
        return

    await asyncio.sleep(0.5)

    if len(channel.members) == 0:
        try:
            await channel.delete()
        except discord.NotFound:
            pass

# ======================================================
# ================= EMBED EDITOR =======================
# ======================================================
class EditFieldModal(discord.ui.Modal):
    def __init__(self, title, field, view):
        super().__init__(title=title)
        self.field = field
        self.view = view

        self.input = discord.ui.TextInput(
            label="Введите значение",
            style=discord.TextStyle.paragraph,
            required=False
        )
        self.add_item(self.input)

    async def on_submit(self, interaction: discord.Interaction):
        value = self.input.value

        if self.field == "title":
            self.view.embed.title = value
        elif self.field == "description":
            self.view.embed.description = value
        elif self.field == "color":
            try:
                self.view.embed.color = discord.Color(int(value.replace("#", ""), 16))
            except:
                pass
        elif self.field == "image":
            self.view.embed.set_image(url=value)
        elif self.field == "author":
            self.view.embed.set_author(name=value)
        elif self.field == "webhook_name":
            self.view.webhook_name = value
        elif self.field == "webhook_avatar":
            self.view.webhook_avatar = value

        await interaction.response.edit_message(
            embed=self.view.embed,
            view=self.view
        )


class EmbedEditorView(discord.ui.View):
    def __init__(self):
        super().__init__(timeout=None)
        self.embed = discord.Embed(title="Новый Embed")
        self.selected_channel = None
        self.webhook_name = "Bot"
        self.webhook_avatar = None

        self.select = discord.ui.ChannelSelect(
            placeholder="Выбери канал",
            channel_types=[discord.ChannelType.text]
        )
        self.select.callback = self.select_callback
        self.add_item(self.select)

    async def select_callback(self, interaction: discord.Interaction):
        self.selected_channel = self.select.values[0]
        await interaction.response.edit_message(view=self)

    @discord.ui.button(label="Заголовок", style=discord.ButtonStyle.primary)
    async def title_btn(self, interaction, _):
        await interaction.response.send_modal(EditFieldModal("Заголовок", "title", self))

    @discord.ui.button(label="Текст", style=discord.ButtonStyle.primary)
    async def desc_btn(self, interaction, _):
        await interaction.response.send_modal(EditFieldModal("Текст", "description", self))

    @discord.ui.button(label="Цвет", style=discord.ButtonStyle.secondary)
    async def color_btn(self, interaction, _):
        await interaction.response.send_modal(EditFieldModal("HEX цвет", "color", self))

    @discord.ui.button(label="Картинка", style=discord.ButtonStyle.secondary)
    async def image_btn(self, interaction, _):
        await interaction.response.send_modal(EditFieldModal("URL картинки", "image", self))

    @discord.ui.button(label="Автор", style=discord.ButtonStyle.secondary)
    async def author_btn(self, interaction, _):
        await interaction.response.send_modal(EditFieldModal("Автор", "author", self))

    @discord.ui.button(label="Имя бота", style=discord.ButtonStyle.secondary)
    async def name_btn(self, interaction, _):
        await interaction.response.send_modal(EditFieldModal("Имя webhook", "webhook_name", self))

    @discord.ui.button(label="Аватар", style=discord.ButtonStyle.secondary)
    async def avatar_btn(self, interaction, _):
        await interaction.response.send_modal(EditFieldModal("URL аватара", "webhook_avatar", self))

    @discord.ui.button(label="Опубликовать", style=discord.ButtonStyle.success)
    async def publish(self, interaction, _):
        await interaction.response.defer()

        if not self.selected_channel:
            return

        channel = interaction.guild.get_channel(self.selected_channel.id)

        webhooks = await channel.webhooks()
        webhook = next((w for w in webhooks if w.name == "EmbedEditor"), None)

        if webhook is None:
            webhook = await channel.create_webhook(name="EmbedEditor")

        async with aiohttp.ClientSession() as session:
            wh = discord.Webhook.from_url(webhook.url, session=session)
            await wh.send(
                embed=self.embed,
                username=self.webhook_name,
                avatar_url=self.webhook_avatar
            )

        await interaction.message.delete()


@bot.tree.command(
    name="embed-editor",
    description="Редактор embed",
    guild=discord.Object(id=GUILD_ID)
)
async def embed_editor(interaction: discord.Interaction):
    role = interaction.guild.get_role(EMBED_EDITOR_ROLE_ID)

    if role not in interaction.user.roles:
        await interaction.response.send_message("❌ Нет доступа", ephemeral=True)
        return

    await interaction.response.send_message(
        "🛠 Embed редактор",
        embed=discord.Embed(title="Новый Embed"),
        view=EmbedEditorView(),
        ephemeral=True
    )

bot.run(TOKEN)
