from flask import Flask
from threading import Thread
import os
import discord
from discord.ext import commands
from dotenv import load_dotenv

app = Flask('')
@app.route('/')
def home():
    return "NEXUS is online!"
def run():
    app.run(host='0.0.0.0', port=8080)
Thread(target=run).start()

load_dotenv()

TOKEN = os.getenv("DISCORD_TOKEN")
WELCOME_CHANNEL_ID = int(os.getenv("WELCOME_CHANNEL_ID", "0"))
AUTO_ROLE_ID = int(os.getenv("AUTO_ROLE_ID", "0"))

intents = discord.Intents.default()
intents.members = True
intents.message_content = True
bot = commands.Bot(command_prefix="!", intents=intents)

@bot.event
async def on_ready():
    print(f"Logged in as {bot.user} | NEXUS is online!")
    await bot.change_presence(activity=discord.Game(name="NEXUS MC | !help"))

@bot.event
async def on_member_join(member):
    if AUTO_ROLE_ID != 0:
        role = member.guild.get_role(AUTO_ROLE_ID)
        if role:
            try: await member.add_roles(role)
            except: pass
    if WELCOME_CHANNEL_ID != 0:
        channel = bot.get_channel(WELCOME_CHANNEL_ID)
        if channel:
            embed = discord.Embed(title="Welcome to NEXUS!", description=f"Welcome {member.mention} to **{member.guild.name}**! 🚀", color=0xff6b35)
            await channel.send(embed=embed)

@bot.command()
async def ping(ctx):
    await ctx.send(f"Pong! {round(bot.latency * 1000)}ms")

# --- NEW: CLEAR MESSAGES ---
@bot.command(name="clear", aliases=["purge"])
@commands.has_permissions(manage_messages=True)
async def clear(ctx, amount: int = 10):
    if amount < 1 or amount > 100:
        return await ctx.send("❌ Give a number between 1 and 100")
    try:
        deleted = await ctx.channel.purge(limit=amount + 1) # +1 to also delete the !clear command
        await ctx.send(f"✅ Deleted {len(deleted)-1} messages", delete_after=3)
    except discord.Forbidden:
        await ctx.send("❌ I don't have Manage Messages permission")
    except Exception as e:
        await ctx.send(f"Failed: {e}")

# --- NEW: LOCKDOWN ---
@bot.command(name="lockdown")
@commands.has_permissions(manage_channels=True)
async def lockdown(ctx):
    # Locks current channel
    try:
        await ctx.channel.set_permissions(ctx.guild.default_role, send_messages=False)
        embed = discord.Embed(title="🔒 Channel Locked", description=f"{ctx.channel.mention} has been locked by {ctx.author.mention}", color=0xff0000)
        await ctx.send(embed=embed)
    except Exception as e:
        await ctx.send(f"Failed to lock: {e}")

@bot.command(name="unlock")
@commands.has_permissions(manage_channels=True)
async def unlock(ctx):
    # Unlocks current channel
    try:
        await ctx.channel.set_permissions(ctx.guild.default_role, send_messages=None)
        embed = discord.Embed(title="🔓 Channel Unlocked", description=f"{ctx.channel.mention} has been unlocked by {ctx.author.mention}", color=0x00ff00)
        await ctx.send(embed=embed)
    except Exception as e:
        await ctx.send(f"Failed to unlock: {e}")

@bot.command(name="lockdownall")
@commands.has_permissions(administrator=True)
async def lockdownall(ctx):
    # Locks entire server - emergency
    await ctx.send("🔒 Locking down entire server...")
    for channel in ctx.guild.channels:
        try:
            if isinstance(channel, discord.TextChannel):
                await channel.set_permissions(ctx.guild.default_role, send_messages=False)
        except:
            pass
    await ctx.send("✅ Server locked down. Use `!unlockall` to unlock.")

@bot.command(name="unlockall")
@commands.has_permissions(administrator=True)
async def unlockall(ctx):
    await ctx.send("🔓 Unlocking entire server...")
    for channel in ctx.guild.channels:
        try:
            if isinstance(channel, discord.TextChannel):
                await channel.set_permissions(ctx.guild.default_role, send_messages=None)
        except:
            pass
    await ctx.send("✅ Server unlocked.")

# --- MODERATION (kick/ban) ---
@bot.command(name="kick")
@commands.has_permissions(kick_members=True)
async def kick(ctx, member: discord.Member, *, reason="No reason provided"):
    if member.top_role >= ctx.author.top_role and ctx.author.id != ctx.guild.owner_id:
        return await ctx.send("❌ You can't kick higher/equal role.")
    try:
        await member.kick(reason=f"Kicked by {ctx.author}: {reason}")
        embed = discord.Embed(title="👢 Kicked", color=0xff6b35)
        embed.add_field(name="User", value=f"{member}", inline=False)
        embed.add_field(name="Reason", value=reason, inline=False)
        await ctx.send(embed=embed)
    except Exception as e:
        await ctx.send(f"Failed: {e}")

@bot.command(name="ban")
@commands.has_permissions(ban_members=True)
async def ban(ctx, member: discord.Member, *, reason="No reason provided"):
    if member.top_role >= ctx.author.top_role and ctx.author.id != ctx.guild.owner_id:
        return await ctx.send("❌ You can't ban higher/equal role.")
    try:
        await member.ban(reason=f"Banned by {ctx.author}: {reason}")
        embed = discord.Embed(title="🔨 Banned", color=0xff0000)
        embed.add_field(name="User", value=f"{member}", inline=False)
        embed.add_field(name="Reason", value=reason, inline=False)
        await ctx.send(embed=embed)
    except Exception as e:
        await ctx.send(f"Failed: {e}")

@bot.command(name="unban")
@commands.has_permissions(ban_members=True)
async def unban(ctx, *, user_id: int):
    try:
        user = await bot.fetch_user(user_id)
        await ctx.guild.unban(user)
        await ctx.send(f"✅ Unbanned **{user}**")
    except Exception as e:
        await ctx.send(f"Failed: {e}")

bot.run(TOKEN)
