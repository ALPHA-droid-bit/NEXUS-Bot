from flask import Flask
from threading import Thread

app = Flask('')
@app.route('/')
def home():
    return "NEXUS is online!"

def run():
    app.run(host='0.0.0.0', port=8080)

Thread(target=run).start()
import discord
from discord.ext import tasks, commands
from mcstatus import JavaServer
import os
from dotenv import load_dotenv
import asyncio

load_dotenv()
TOKEN = os.getenv("DISCORD_TOKEN")
MC_IP = "theforgeserver2.feathermc.gg"
WELCOME_ID = int(os.getenv("WELCOME_CHANNEL_ID", "0"))
AUTO_ROLE_ID = int(os.getenv("AUTO_ROLE_ID", "0")) # <- put your role id in .env

# BAD WORDS FOR AUTOMOD
BAD_WORDS = ["nigger", "nigga", "faggot", "retard"] # add more
SPAM = {}

intents = discord.Intents.default()
intents.members = True
intents.message_content = True

bot = commands.Bot(command_prefix="!", intents=intents)

@bot.event
async def on_ready():
    print(f"✅ Logged in as {bot.user}")
    check_mc.start()

# --- AUTO ROLE + WELCOME ---
@bot.event
async def on_member_join(member):
    # 1. Auto Role
    if AUTO_ROLE_ID != 0:
        role = member.guild.get_role(AUTO_ROLE_ID)
        if role:
            try:
                await member.add_roles(role, reason="AutoRole")
                print(f"Gave {role.name} to {member.name}")
            except:
                print("Can't give role - move NEXUS role higher!")

    # 2. Welcome
    channel = bot.get_channel(WELCOME_ID)
    if channel:
        embed = discord.Embed(
            title=f"WELCOME TO THE FORGE, {member.name}!",
            description=f"You are member #{member.guild.member_count}\nMC IP: `{MC_IP}`",
            color=0x9d4eff
        )
        await channel.send(f"{member.mention}", embed=embed)

# --- SIMPLE AUTOMOD ---
@bot.event
async def on_message(message):
    if message.author.bot:
        return

    # Anti bad words
    if any(w in message.content.lower() for w in BAD_WORDS):
        await message.delete()
        await message.channel.send(f"{message.author.mention} watch your language! ⚠️", delete_after=5)
        return

    # Anti links (for non-mods)
    if "http://" in message.content or "https://" in message.content or "discord.gg" in message.content:
        if not message.author.guild_permissions.manage_messages:
            await message.delete()
            await message.channel.send(f"{message.author.mention} no links! 🔗", delete_after=5)
            return

    # Anti spam (4 messages in 5 sec = mute)
    user_id = message.author.id
    now = asyncio.get_event_loop().time()
    if user_id not in SPAM:
        SPAM[user_id] = []
    SPAM[user_id] = [t for t in SPAM[user_id] if now - t < 5]
    SPAM[user_id].append(now)
    if len(SPAM[user_id]) > 4:
        await message.channel.send(f"{message.author.mention} stop spamming! 🤫", delete_after=5)
        # you can add timeout here

    await bot.process_commands(message)

@tasks.loop(seconds=60)
async def check_mc():
    try:
        server = JavaServer.lookup(MC_IP)
        status = server.status()
        activity = discord.Activity(type=discord.ActivityType.watching, name=f"🟢 {status.players.online}/{status.players.max} ONLINE")
        await bot.change_presence(activity=activity)
    except:
        activity = discord.Activity(type=discord.ActivityType.watching, name="🔴 MC OFFLINE")
        await bot.change_presence(activity=activity)

bot.run(TOKEN)