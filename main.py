from flask import Flask
from threading import Thread
import os
import discord
from discord.ext import commands
from dotenv import load_dotenv
from datetime import timedelta
import re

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

def parse_time(time_str):
    # Converts 1m, 10m, 1h, 24h to seconds
    pattern = r"(\d+)([mhd])"
    match = re.match(pattern, time_str.lower())
    if not match:
        return None
    num, unit = match.groups()
    num = int(num)
    if unit == 'm': return timedelta(minutes=num)
    if unit == 'h': return timedelta(hours=num)
    if unit == 'd': return timedelta(days=num)
    return None

@bot.event
async def on_ready():
    print(f"Logged in as {bot.user} | NEXUS is online!")
    await bot.change_presence(activity=discord.Game(name="NEXUS MC |!help"))

@bot.event
async def on_member_join(member):
    if AUTO_ROLE_ID!= 0:
        role = member.guild.get_role(AUTO_ROLE_ID)
        if role:
            try: await member.add_roles(role)
            except: pass
    if WELCOME_CHANNEL_ID!= 0:
        channel = bot.get_channel(WELCOME_CHANNEL_ID)
        if channel:
            embed = discord.Embed(title="Welcome to NEXUS!", description=f"Welcome {member.mention}!", color=0xff6b35)
            await channel.send(embed=embed)

@bot.command()
async def ping(ctx):
    await ctx.send(f"Pong! {round(bot.latency * 1000)}ms")

# --- MUTE SYSTEM (1m to 24h) ---
@bot.command(name="mute")
@commands.has_permissions(moderate_members=True)
async def mute(ctx, member: discord.Member, time: str = "10m", *, reason="No reason provided"):
    # Check role hierarchy
    if member.top_role >= ctx.author.top_role and ctx.author.id!= ctx.guild.owner_id:
        return await ctx.send("❌ Can't mute higher/equal role than you.")

    duration = parse_time(time)
    if not duration:
        return await ctx.send("❌ Use time like: `1m` `10m` `1h` `24h` \nExample: `!mute @user 1h spam`")

    # Limit to 24 hours max
    if duration > timedelta(hours=24):
        return await ctx.send("❌ Max mute is 24h")

    if duration < timedelta(minutes=1):
        return await ctx.send("❌ Min mute is 1m")

    try:
        await member.timeout(duration, reason=f"Muted by {ctx.author}: {reason}")
        embed = discord.Embed(title="🔇 Member Muted", color=0xffaa00)
        embed.add_field(name="User", value=f"{member.mention}", inline=False)
        embed.add_field(name="Duration", value=time, inline=True)
        embed.add_field(name="Reason", value=reason, inline=False)
        embed.set_footer(text=f"By {ctx.author}")
        await ctx.send(embed=embed)
    except discord.Forbidden:
        await ctx.send("❌ I don't have Moderate Members permission. Give NEXUS that perm in Roles!")
    except Exception as e:
        await ctx.send(f"Failed: {e}")

@bot.command(name="unmute")
@commands.has_permissions(moderate_members=True)
async def unmute(ctx, member: discord.Member):
    try:
        await member.timeout(None, reason=f"Unmuted by {ctx.author}")
        await ctx.send(f"✅ Unmuted {member.mention}")
    except Exception as e:
        await ctx.send(f"Failed: {e}")

# --- CLEAR & LOCKDOWN ---
@bot.command(name="clear", aliases=["purge"])
@commands.has_permissions(manage_messages=True)
async def clear(ctx, amount: int = 10):
    if amount < 1 or amount > 100:
        return await ctx.send("❌ Use 1-100")
    deleted = await ctx.channel.purge(limit=amount + 1)
    await ctx.send(f"✅ Deleted {len(deleted)-1} messages", delete_after=3)

@bot.command(name="lockdown")
@commands.has_permissions(manage_channels=True)
async def lockdown(ctx):
    await ctx.channel.set_permissions(ctx.guild.default_role, send_messages=False)
    await ctx.send(embed=discord.Embed(title="🔒 Locked", description=f"{ctx.channel.mention} locked", color=0xff0000))

@bot.command(name="unlock")
@commands.has_permissions(manage_channels=True)
async def unlock(ctx):
    await ctx.channel.set_permissions(ctx.guild.default_role, send_messages=None)
    await ctx.send(embed=discord.Embed(title="🔓 Unlocked", description=f"{ctx.channel.mention} unlocked", color=0x00ff00))

# --- KICK/BAN ---
@bot.command(name="kick")
@commands.has_permissions(kick_members=True)
async def kick(ctx, member: discord.Member, *, reason="No reason"):
    await member.kick(reason=reason)
    await ctx.send(f"👢 Kicked {member}")

@bot.command(name="ban")
@commands.has_permissions(ban_members=True)
async def ban(ctx, member: discord.Member, *, reason="No reason"):
    await member.ban(reason=reason)
    await ctx.send(f"🔨 Banned {member}")

@bot.command(name="unban")
@commands.has_permissions(ban_members=True)
async def unban(ctx, *, user_id: int):
    user = await bot.fetch_user(user_id)
    await ctx.guild.unban(user)
    await ctx.send(f"✅ Unbanned {user}")

bot.run(TOKEN)
