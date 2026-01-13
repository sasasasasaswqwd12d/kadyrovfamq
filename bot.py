import discord
from discord import app_commands
from discord.ext import commands, tasks
import datetime
import random
import os
from dotenv import load_dotenv

# === ЗАГРУЗКА ТОКЕНА ===
load_dotenv()
TOKEN = os.getenv("DISCORD_TOKEN")

if not TOKEN:
    raise ValueError("❌ Токен не найден! Убедитесь, что файл .env существует и содержит DISCORD_TOKEN.")

# === ID КАНАЛА ДЛЯ ЛОГОВ ===
LOG_CHANNEL_ID = 1450181312769167500

# === РОЛИ ᴋᴀᴅʏʀᴏᴠ ꜰᴀᴍǫ ===
FAMILY_ROLE_ID = 1460692962139836487        # ᴋᴀᴅʏʀᴏᴠ ꜰᴀᴍǫ (общая роль)
MAIN_STAFF_ID = 1460692954812387472         # 1. main staff
RECRUIT_ID = 1460692951494688967            # 2. recruit
HIGH_STAFF_ID = 1460692948458143848         # 3. high staff
DEP_LEADER_ID = 1220118511549026364         # 4. dep leader
LEADER_ID = 605829120974258203              # 5. leader

# Роль для доступа к /набор
RECRUITMENT_ACCESS_ROLE_ID = 1460688847267565744

# Списки ролей для проверки прав
RANK_ROLES = [
    LEADER_ID,
    DEP_LEADER_ID,
    HIGH_STAFF_ID,
    RECRUIT_ID,
    MAIN_STAFF_ID
]

# Для /состав_фамы — доступ у Leader, Dep Leader, High Staff
COMPOSITION_ACCESS_ROLES = [
    LEADER_ID,
    DEP_LEADER_ID,
    HIGH_STAFF_ID
]

# === НАСТРОЙКА БОТА ===
intents = discord.Intents.default()
intents.members = True
intents.message_content = True
intents.presences = True

bot = commands.Bot(command_prefix="!", intents=intents)

def has_role(member, role_id):
    return any(role.id == role_id for role in member.roles)

def has_any_role(member, role_ids):
    return any(role.id in role_ids for role in member.roles)

async def log_action(embed: discord.Embed):
    log_ch = bot.get_channel(LOG_CHANNEL_ID)
    if log_ch:
        await log_ch.send(embed=embed)

# === ДИНАМИЧЕСКИЙ СТАТУС ===
STATUSES = [
    "на Majestic RolePlay",
    "кадровый аудит",
    "на Кадырова",
    "в ᴋᴀᴅʏʀᴏᴠ ꜰᴀᴍǫ"
]

@tasks.loop(seconds=30)
async def change_status():
    await bot.change_presence(activity=discord.Game(random.choice(STATUSES)))

@bot.event
async def on_ready():
    print(f"✅ {bot.user} запущен!")
    await bot.tree.sync()
    change_status.start()

# === /набор ===
class ApplicationModal(discord.ui.Modal, title="Заявка в ᴋᴀᴅʏʀᴏᴠ ꜰᴀᴍǫ"):
    def __init__(self, target_channel: discord.TextChannel):
        super().__init__()
        self.target_channel = target_channel

    q1 = discord.ui.TextInput(label="Ваш ник | Static ID | Имя IRL", required=True, max_length=100)
    q2 = discord.ui.TextInput(label="Возраст IRL", required=True, max_length=3)
    q3 = discord.ui.TextInput(label="В каких семьях были на Majestic? (Фама | Сервер)", required=True, style=discord.TextStyle.paragraph, max_length=300)
    q4 = discord.ui.TextInput(label="Откат стрельбы (Сайга/Тяга)", required=True, style=discord.TextStyle.paragraph, max_length=200)

    async def on_submit(self, interaction: discord.Interaction):
        now = datetime.datetime.now().strftime("%d.%m.%Y %H:%M")
        embed = discord.Embed(title="📄 Новая заявка", color=discord.Color.orange())
        embed.add_field(name="Дата и время", value=now, inline=False)
        embed.add_field(name="Discord ID", value=interaction.user.id, inline=True)
        embed.add_field(name="Пинг", value=interaction.user.mention, inline=True)
        embed.add_field(name="Ник | Static ID | Имя IRL", value=self.q1.value, inline=False)
        embed.add_field(name="Возраст IRL", value=self.q2.value, inline=False)
        embed.add_field(name="Семьи на Majestic", value=self.q3.value, inline=False)
        embed.add_field(name="Откат стрельбы", value=self.q4.value, inline=False)

        class AppButtons(discord.ui.View):
            def __init__(self, applicant: discord.Member):
                super().__init__(timeout=None)
                self.applicant = applicant

            @discord.ui.button(label="🟢 Принять", style=discord.ButtonStyle.green)
            async def accept(self, interaction2: discord.Interaction, button: discord.ui.Button):
                if not has_any_role(interaction2.user, RANK_ROLES):
                    await interaction2.response.send_message("❌ У вас нет прав на принятие заявок.", ephemeral=True)
                    return
                try:
                    await self.applicant.add_roles(discord.Object(id=FAMILY_ROLE_ID))
                except Exception as e:
                    print(f"Ошибка выдачи роли: {e}")
                embed.color = discord.Color.green()
                embed.set_footer(text=f"✅ Принято: {interaction2.user} • {interaction2.user.id}")
                for child in self.children:
                    child.disabled = True
                await interaction2.response.edit_message(embed=embed, view=self)
                await log_action(embed)

            @discord.ui.button(label="🔴 Отказать", style=discord.ButtonStyle.red)
            async def reject(self, interaction2: discord.Interaction, button: discord.ui.Button):
                if not has_any_role(interaction2.user, RANK_ROLES):
                    await interaction2.response.send_message("❌ У вас нет прав на отказ заявок.", ephemeral=True)
                    return
                embed.color = discord.Color.red()
                embed.set_footer(text=f"❌ Отказано: {interaction2.user} • {interaction2.user.id}")
                for child in self.children:
                    child.disabled = True
                await interaction2.response.edit_message(embed=embed, view=self)
                await log_action(embed)

        try:
            await self.target_channel.send(embed=embed, view=AppButtons(interaction.user))
            await interaction.response.send_message("✅ Заявка отправлена!", ephemeral=True)
        except discord.Forbidden:
            await interaction.response.send_message("❌ Бот не имеет доступа к указанному каналу.", ephemeral=True)

@bot.tree.command(name="набор", description="Отправить форму набора в указанный канал")
@app_commands.describe(channel_id="ID текстового канала для заявок")
async def recruitment(interaction: discord.Interaction, channel_id: str):
    if not has_role(interaction.user, RECRUITMENT_ACCESS_ROLE_ID):
        await interaction.response.send_message("❌ У вас нет роли для использования этой команды.", ephemeral=True)
        return

    try:
        ch_id = int(channel_id)
        target_ch = bot.get_channel(ch_id)
        if not isinstance(target_ch, discord.TextChannel):
            await interaction.response.send_message("❌ Канал не найден или не является текстовым.", ephemeral=True)
            return
    except ValueError:
        await interaction.response.send_message("❌ ID канала должен быть числом.", ephemeral=True)
        return

    embed = discord.Embed(
        title="🔥 ДОБРО ПОЖАЛОВАТЬ В ᴋᴀᴅʏʀᴏᴠ ꜰᴀᴍǫ!",
        description="💀 Ты вошёл в элиту, где честь — выше всего.",
        color=discord.Color.red()
    )
    embed.add_field(name="📜 Наши принципы:", value=(
        "✅ Возраст от 13 лет\n"
        "✅ Адекватность и уважение\n"
        "✅ Пунктуальность и ответственность\n"
        "✅ Верность семье — мы едины."
    ), inline=False)
    embed.set_footer(text="🔥 Готов служить? Подавай заявку!")

    class ApplyView(discord.ui.View):
        @discord.ui.button(label="Подать заявку", style=discord.ButtonStyle.green)
        async def apply(self, interaction2: discord.Interaction, button: discord.ui.Button):
            await interaction2.response.send_modal(ApplicationModal(target_ch))

    await interaction.response.send_message(embed=embed, view=ApplyView())

# === /состав_фамы ===
@bot.tree.command(name="состав_фамы", description="Показать состав семьи")
async def family_roster(interaction: discord.Interaction):
    if not has_any_role(interaction.user, COMPOSITION_ACCESS_ROLES):
        await interaction.response.send_message(
            "❌ Только Leader, Dep Leader и High Staff могут просматривать состав.",
            ephemeral=True
        )
        return

    guild = interaction.guild
    if not guild:
        return

    hierarchy = [
        (LEADER_ID, "Leader"),
        (DEP_LEADER_ID, "Dep Leader"),
        (HIGH_STAFF_ID, "High Staff"),
        (RECRUIT_ID, "Recruit"),
        (MAIN_STAFF_ID, "Main Staff"),
    ]

    embed = discord.Embed(title="👥 Состав ᴋᴀᴅʏʀᴏᴠ ꜰᴀᴍǫ", color=discord.Color.dark_red())
    total = 0

    for role_id, title in hierarchy:
        role = guild.get_role(role_id)
        if not role:
            continue
        members = [m for m in role.members if not m.bot]
        total += len(members)
        if members:
            members.sort(key=lambda m: (m.status == discord.Status.offline, m.display_name))
            lines = []
            for i, m in enumerate(members[:15], 1):
                status_emoji = "🟢" if m.status != discord.Status.offline else "⚫"
                lines.append(f"{i}. {m.mention} {status_emoji}")
            embed.add_field(name=f"{title} ({len(members)})", value="\n".join(lines), inline=False)
        else:
            embed.add_field(name=f"{title} (0)", value="—", inline=False)

    embed.set_footer(text=f"Общее количество: {total} участников")
    await interaction.response.send_message(embed=embed)

# === ЗАПУСК ===
if __name__ == "__main__":
    bot.run(TOKEN)
