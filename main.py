from flask import Flask
from threading import Thread
import os, discord, random, json, asyncio, re
from discord.ext import commands
from dotenv import load_dotenv
from datetime import timedelta

app = Flask('')
@app.route('/')
def home(): return "NEXUS is online!"
def run(): app.run(host='0.0.0.0', port=8080)
Thread(target=run).start()

load_dotenv()
TOKEN = os.getenv("DISCORD_TOKEN")
WELCOME_CHANNEL_ID = int(os.getenv("WELCOME_CHANNEL_ID", "0"))
AUTO_ROLE_ID = int(os.getenv("AUTO_ROLE_ID", "0"))
MOD_ROLE_ID = int(os.getenv("MOD_ROLE_ID", "0"))

intents = discord.Intents.default()
intents.members = True
intents.message_content = True
bot = commands.Bot(command_prefix="!", intents=intents, help_command=None)

# --- DATA FILES ---
if not os.path.exists("levels.json"):
    with open("levels.json", "w") as f: json.dump({}, f)
if not os.path.exists("giveaways.json"):
    with open("giveaways.json", "w") as f: json.dump({}, f)

def load_levels():
    with open("levels.json", "r") as f: return json.load(f)
def save_levels(data):
    with open("levels.json", "w") as f: json.dump(data, f)

def parse_time(time_str):
    pattern = r"(\d+)([mhd])"
    match = re.match(pattern, time_str.lower())
    if not match: return None
    num, unit = match.groups()
    num = int(num)
    if unit == 'm': return timedelta(minutes=num)
    if unit == 'h': return timedelta(hours=num)
    if unit == 'd': return timedelta(days=num)
    return None

def parse_seconds(time_str):
    td = parse_time(time_str)
    if not td: return None
    return int(td.total_seconds())

def get_mod_role(guild: discord.Guild):
    if MOD_ROLE_ID!= 0:
        r = guild.get_role(MOD_ROLE_ID)
        if r: return r
    for name in ["Moderator", "Mod", "Staff", "Admin", "Administrator"]:
        for role in guild.roles:
            if name.lower() in role.name.lower():
                if role.name!= "@everyone":
                    return role
    return None

# ==================== TICKET / APPLICATION SYSTEM ====================

class ModApplicationModal(discord.ui.Modal, title="Moderator Application"):
    def __init__(self):
        super().__init__(timeout=None)
        self.age_tz = discord.ui.TextInput(label="Age & Timezone?", placeholder="e.g. 16, EST", max_length=100, required=True)
        self.experience = discord.ui.TextInput(label="Past mod experience?", style=discord.TextStyle.paragraph, placeholder="Where have you modded before?", max_length=500, required=True)
        self.why = discord.ui.TextInput(label="Why do you want to be mod here?", style=discord.TextStyle.paragraph, max_length=500, required=True)
        self.scenario = discord.ui.TextInput(label="How would you handle spam / toxicity?", style=discord.TextStyle.paragraph, placeholder="Explain your steps...", max_length=500, required=True)
        self.activity = discord.ui.TextInput(label="Hours per week active?", placeholder="e.g. 10h/week", max_length=100, required=True)
        self.add_item(self.age_tz)
        self.add_item(self.experience)
        self.add_item(self.why)
        self.add_item(self.scenario)
        self.add_item(self.activity)

    async def on_submit(self, interaction: discord.Interaction):
        await interaction.response.defer(ephemeral=True)
        guild = interaction.guild
        mod_role = get_mod_role(guild)

        category = None
        for cat in guild.categories:
            if "APPLICATION" in cat.name.upper() or "TICKET" in cat.name.upper():
                category = cat
                break
        if not category:
            try:
                category = await guild.create_category("MOD APPLICATIONS")
            except:
                category = None

        overwrites = {
            guild.default_role: discord.PermissionOverwrite(view_channel=False),
            interaction.user: discord.PermissionOverwrite(view_channel=True, send_messages=True, read_message_history=True, attach_files=True),
            guild.me: discord.PermissionOverwrite(view_channel=True, send_messages=True, manage_channels=True, embed_links=True)
        }
        if mod_role:
            overwrites[mod_role] = discord.PermissionOverwrite(view_channel=True, send_messages=True, read_message_history=True)

        channel_name = f"app-{interaction.user.name.lower().replace(' ', '-')[:20]}-{random.randint(100,999)}"
        try:
            app_channel = await guild.create_text_channel(name=channel_name, category=category, overwrites=overwrites, reason=f"Mod app from {interaction.user}", topic=f"Application from {interaction.user.id}")
        except Exception as e:
            return await interaction.followup.send(f"❌ Could not create ticket channel: {e}", ephemeral=True)

        embed = discord.Embed(title=f"New Mod Application - {interaction.user}", color=0xFFD700, timestamp=discord.utils.utcnow())
        embed.set_thumbnail(url=interaction.user.display_avatar.url if interaction.user.display_avatar else None)
        embed.add_field(name="Applicant", value=f"{interaction.user.mention} `{interaction.user.id}`", inline=False)
        embed.add_field(name="Age &
