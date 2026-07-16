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

# --- LEVEL SYSTEM ---
@bot.event
async def on_message(message):
    if message.author.bot:
        await bot.process_commands(message)
        return

    # XP System
    data = load_levels()
    user_id = str(message.author.id)
    if user_id not in data:
        data[user_id] = {"xp": 0, "level": 0}

    # cooldown 60 sec to prevent spam
    # add random XP 5-15
    data[user_id]["xp"] += random.randint(5, 15)
    xp = data[user_id]["xp"]
    level = int((xp // 100)) # 100 XP per level

    if level > data[user_id]["level"]:
        data[user_id]["level"] = level
        embed = discord.Embed(title="🎉 Level Up!", description=f"{message.author.mention} reached **Level {level}**!", color=0x00ff00)
        await message.channel.send(embed=embed)

    save_levels(data)
    await bot.process_commands(message)

@bot.command(name="rank")
async def rank(ctx, member: discord.Member = None):
    member = member or ctx.author
    data = load_levels()
    user_id = str(member.id)
    if user_id not in data:
        return await ctx.send("No XP yet. Start chatting!")
    xp = data[user_id]["xp"]
    level = data[user_id]["level"]
    next_level_xp = (level + 1) * 100
    embed = discord.Embed(title=f"{member.name}'s Rank", color=0xff6b35)
    embed.add_field(name="Level", value=level, inline=True)
    embed.add_field(name="XP", value=f"{xp}/{next_level_xp}", inline=True)
    embed.set_thumbnail(url=member.display_avatar.url)
    await ctx.send(embed=embed)

@bot.command(name="leaderboard", aliases=["lb"])
async def leaderboard(ctx):
    data = load_levels()
    sorted_users = sorted(data.items(), key=lambda x: x[1]["xp"], reverse=True)[:10]
    embed = discord.Embed(title="🏆 NEXUS Leaderboard", color=0xffd700)
    desc = ""
    for i, (uid, info) in enumerate(sorted_users, 1):
        try:
            user = await bot.fetch_user(int(uid))
            desc += f"**{i}. {user.name}** - Level {info['level']} ({info['xp']} XP)\n"
        except:
            pass
    embed.description = desc or "No data yet"
    await ctx.send(embed=embed)

# --- GIVEAWAY SYSTEM ---
@bot.command(name="gstart", aliases=["giveaway"])
@commands.has_permissions(manage_messages=True)
async def gstart(ctx, time: str, winners: int, *, prize: str):
    seconds = parse_seconds(time)
    if not seconds or seconds < 60 or seconds > 86400*7:
        return await ctx.send("❌ Time must be like `10m` `1h` `24h` (min 1m, max 7d)")

    embed = discord.Embed(title="🎉 GIVEAWAY 🎉", description=f"**Prize: {prize}**\nReact with 🎉 to enter!\nWinners: {winners}\nEnds in: {time}\nHosted by: {ctx.author.mention}", color=0xff6b35)
    embed.set_footer(text=f"Ends in {time}")
    msg = await ctx.send(embed=embed)
    await msg.add_reaction("🎉")

    await asyncio.sleep(seconds)

    # Fetch again to get new reactions
    msg = await ctx.channel.fetch_message(msg.id)
    reaction = discord.utils.get(msg.reactions, emoji="🎉")
    if not reaction:
        return await ctx.send("No one entered the giveaway.")

    users = [user async for user in reaction.users() if not user.bot]
    if len(users) == 0:
        return await ctx.send("No valid entries.")

    winners_list = random.sample(users, min(winners, len(users)))
    winners_mentions = ", ".join([w.mention for w in winners_list])

    embed2 = discord.Embed(title="🎉 Giveaway Ended!", description=f"**Prize: {prize}**\nWinners: {winners_mentions}", color=0x00ff00)
    await ctx.send(embed=embed2)
    await ctx.send(f"Congratulations {winners_mentions}! You won **{prize}**!")

# --- HELP COMMAND ---
@bot.command(name="help")
async def help_cmd(ctx):
    embed = discord.Embed(title="🤖 NEXUS MC - Commands", description="Prefix: `!`", color=0xff6b35)
    embed.add_field(name="⚡ General", value="`!ping` - Bot latency\n`!help` - This list\n`!rank [@user]` - Check level\n`!leaderboard` - Top 10", inline=False)
    embed.add_field(name="🎉 Giveaways", value="`!gstart 10m 1w Nitro` - Start giveaway (time, winners, prize)\nExample: `!gstart 1h 1w Free VIP`", inline=False)
    embed.add_field(name="🔇 Moderation", value="`!clear 10` - Clear messages\n`!mute @user 10m reason` (1m to 24h)\n`!unmute @user`\n`!kick @user reason`\n`!ban @user reason`\n`!unban ID`", inline=False)
    embed.add_field(name="🔒 Lockdown", value="`!lockdown` - Lock channel\n`!unlock` - Unlock channel", inline=False)
    embed.set_footer(text="NEXUS MC - 24/7 Online")
    await ctx.send(embed=embed)

# --- OLD MOD COMMANDS (kept) ---
@bot.command(name="ping")
async def ping(ctx):
    await ctx.send(f"Pong! {round(bot.latency * 1000)}ms")

@bot.command(name="clear", aliases=["purge"])
@commands.has_permissions(manage_messages=True)
async def clear(ctx, amount: int = 10):
    deleted = await ctx.channel.purge(limit=amount + 1)
    await ctx.send(f"✅ Deleted {len(deleted)-1}", delete_after=3)

@bot.command(name="mute")
@commands.has_permissions(moderate_members=True)
async def mute(ctx, member: discord.Member, time: str = "10m", *, reason="No reason"):
    duration = parse_time(time)
    if not duration or duration > timedelta(hours=24): return await ctx.send("❌ Use 1m to 24h")
    await member.timeout(duration, reason=reason)
    await ctx.send(f"🔇 Muted {member.mention} for {time}")

@bot.command(name="unmute")
@commands.has_permissions(moderate_members=True)
async def unmute(ctx, member: discord.Member):
    await member.timeout(None)
    await ctx.send(f"✅ Unmuted {member.mention}")

@bot.command(name="lockdown")
@commands.has_permissions(manage_channels=True)
async def lockdown(ctx):
    await ctx.channel.set_permissions(ctx.guild.default_role, send_messages=False)
    await ctx.send("🔒 Locked")

@bot.command(name="unlock")
@commands.has_permissions(manage_channels=True)
async def unlock(ctx):
    await ctx.channel.set_permissions(ctx.guild.default_role, send_messages=None)
    await ctx.send("🔓 Unlocked")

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
            await channel.send(embed=discord.Embed(title="Welcome!", description=f"Welcome {member.mention}!", color=0xff6b35))

bot.run(TOKEN)
