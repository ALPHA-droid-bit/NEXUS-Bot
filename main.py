from flask import Flask
from threading import Thread
import os
import discord
from discord.ext import commands
from dotenv import load_dotenv

# --- 24/7 Keep Alive for Render ---
app = Flask('')
@app.route('/')
def home():
    return "NEXUS is online!"

def run():
    app.run(host='0.0.0.0', port=8080)

Thread(target=run).start()
# ----------------------------------

load_dotenv() # loads .env locally, on Render it uses Environment Variables

# --- CONFIG ---
TOKEN = os.getenv("DISCORD_TOKEN")
WELCOME_CHANNEL_ID = int(os.getenv("WELCOME_CHANNEL_ID", "0"))
AUTO_ROLE_ID = int(os.getenv("AUTO_ROLE_ID", "0"))

# --- INTENTS ---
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
    # Auto Role
    if AUTO_ROLE_ID != 0:
        role = member.guild.get_role(AUTO_ROLE_ID)
        if role:
            try:
                await member.add_roles(role)
            except:
                pass
    
    # Welcome Message
    if WELCOME_CHANNEL_ID != 0:
        channel = bot.get_channel(WELCOME_CHANNEL_ID)
        if channel:
            embed = discord.Embed(
                title="Welcome to NEXUS!",
                description=f"Welcome {member.mention} to **{member.guild.name}**! 🚀",
                color=0xff6b35
            )
            await channel.send(embed=embed)

# --- BASIC COMMANDS ---
@bot.command()
async def ping(ctx):
    await ctx.send(f"Pong! {round(bot.latency * 1000)}ms")

# --- MODERATION COMMANDS ---
@bot.command(name="kick")
@commands.has_permissions(kick_members=True)
async def kick(ctx, member: discord.Member, *, reason="No reason provided"):
    if member.top_role >= ctx.author.top_role and ctx.author.id != ctx.guild.owner_id:
        return await ctx.send("❌ You can't kick someone with higher/equal role than you.")
    if member.id == ctx.guild.owner_id:
        return await ctx.send("❌ Can't kick the server owner.")
    
    try:
        await member.kick(reason=f"Kicked by {ctx.author}: {reason}")
        embed = discord.Embed(title="👢 Member Kicked", color=0xff6b35)
        embed.add_field(name="User", value=f"{member} ({member.id})")
        embed.add_field(name="By", value=ctx.author.mention)
        embed.add_field(name="Reason", value=reason, inline=False)
        await ctx.send(embed=embed)
    except Exception as e:
        await ctx.send(f"Failed to kick: {e}")

@bot.command(name="ban")
@commands.has_permissions(ban_members=True)
async def ban(ctx, member: discord.Member, *, reason="No reason provided"):
    if member.top_role >= ctx.author.top_role and ctx.author.id != ctx.guild.owner_id:
        return await ctx.send("❌ You can't ban someone with higher/equal role than you.")
    
    try:
        await member.ban(reason=f"Banned by {ctx.author}: {reason}")
        embed = discord.Embed(title="🔨 Member Banned", color=0xff0000)
        embed.add_field(name="User", value=f"{member} ({member.id})")
        embed.add_field(name="By", value=ctx.author.mention)
        embed.add_field(name="Reason", value=reason, inline=False)
        await ctx.send(embed=embed)
    except Exception as e:
        await ctx.send(f"Failed to ban: {e}")

@bot.command(name="unban")
@commands.has_permissions(ban_members=True)
async def unban(ctx, *, user_id: str):
    try:
        # Allows both ID and Name#1234
        if user_id.isdigit():
            user = await bot.fetch_user(int(user_id))
        else:
            # if they did !unban username, try to parse
            user = await bot.fetch_user(int(user_id.strip("<@!>")))

        await ctx.guild.unban(user)
        await ctx.send(f"✅ Unbanned **{user}**")
    except Exception as e:
        await ctx.send(f"Failed to unban. Make sure you use the ID: `!unban 123456789` \nError: {e}")

@kick.error
@ban.error
@unban.error
async def mod_error(ctx, error):
    if isinstance(error, commands.MissingPermissions):
        await ctx.send("❌ You don't have permission.")
    elif isinstance(error, commands.MemberNotFound):
        await ctx.send("❌ Member not found. Use `@mention`")
    elif isinstance(error, commands.MissingRequiredArgument):
        await ctx.send(f"Usage: `{ctx.prefix}{ctx.command.name} @user [reason]`")
    else:
        print(error)

bot.run(TOKEN)
