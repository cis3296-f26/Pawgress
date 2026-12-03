import discord
import database
from discord import app_commands
from discord.ext import commands, tasks
import datetime

print(database.__file__)
print(dir(database))

POST_TIME = datetime.time(hour=23, minute=0, tzinfo=datetime.timezone.utc)

MEDALS = {1: "🥇", 2: "🥈", 3: "🥉"}
async def get_guild_leaderboard(guild: discord.Guild, limit: int = 10):
    """Top users leaderboards"""
    ranking = await database.get_xp_ranking()
    board = []
    for discord_id, username, xp in ranking:
        member = guild.get_member(discord_id)
        if member is None:
            try:
                member = await guild.fetch_member(discord_id)
            except (discord.NotFound, discord.HTTPException):
                continue  # not in this server
        board.append((len(board) + 1, discord_id, member.display_name, xp))
        if len(board) >= limit:
            break
    return board

def build_embed(board, pet_name: str | None = None) -> discord.Embed:
    lines = [
        f"{MEDALS.get(rank, f'`#{rank}`')} **{name}**: {xp} XP"
        for rank, _, name, xp in board
    ]
    embed = discord.Embed(
        title="🏆 Leaderboard",
        description="\n".join(lines),
        color=discord.Color.gold(),
    )
    if pet_name:
        embed.set_footer(text=f"{pet_name} is watching... study and feed them to climb!")
    return embed

#1: regular, 2: super, 3: mega
COSTS = {1: 15, 2: 20, 3: 45} 
class User(commands.Cog):

    def __init__(self, bot):
        self.bot = bot
    async def cog_load(self):
        self.daily_leaderboard.start()

    async def cog_unload(self):
        self.daily_leaderboard.cancel()

class User(commands.Cog):

    def __init__(self, bot):
        self.bot = bot

    @app_commands.command(name="user_balance", description="Check how many coins you have")
    @app_commands.guild_only()
    async def check_balance(self, interaction: discord.Interaction):
        coins = await database.get_coins(interaction.user.id)
        await interaction.response.send_message(
            f"You have **{coins}** coins", ephemeral=True
        )

    
    @app_commands.guild_only()
    async def store_buy(self, interaction: discord.Interaction, food: app_commands.Choice[int]):

        cost = COSTS[food.value]

        new_balance = await database.purchase_item(
            interaction.user.id,interaction.user.name,food.value,cost
        )

        if new_balance is None:
            await interaction.response.send_message(
                f"You don't have enough coins for {food.name}", ephemeral=True
            )
            return

        await interaction.response.send_message(
            f"{interaction.user.display_name} bought **{food.name}** for {cost} coins!"
        )


    #CHECK INVENTORY
    @app_commands.command(name="user_inventory", description="Check your inventory")
    @app_commands.guild_only()
    async def check_inventory(self, interaction: discord.Interaction):

        user_id = await database.get_or_create_user(interaction.user.id, interaction.user.name)
        inventory = await database.get_inventory(user_id)

        if not inventory:
            await interaction.response.send_message(
                f"{interaction.user.display_name} has no items in their inventory.", ephemeral=True
            )
            return

        embed = discord.Embed(title=f"{interaction.user.display_name}'s Inventory:")

        for item_name, quantity, hunger_value in inventory:
            embed.add_field(
                name=item_name,
                value=f"Quantity: **{quantity}**",
                inline=True,
            )

        await interaction.response.send_message(embed=embed, ephemeral=False)

    @app_commands.command(name="user_gift", description="Gift coins")
    @app_commands.guild_only()
    async def gift_coins(self, interaction: discord.Interaction, member: discord.Member, amount: int):
        if amount < 1:
            await interaction.response.send_message("Cannot gift less than 1", ephemeral=True)
            return
        if await database.gift_coins(interaction.user.id, member.id, amount):
            await interaction.response.send_message(f"**{interaction.user.display_name}** gifted **{amount}** coins to **{member.mention}**!")
        else:
            await interaction.response.send_message("Too few coins to gift", ephemeral=True)


    @app_commands.command(name="user_xp", description="Check your XP")
    @app_commands.guild_only()
    async def check_xp(self, interaction: discord.Interaction):
        xp = await database.get_xp(interaction.user.id)
        await interaction.response.send_message(
            f"You have **{xp}** XP.", ephemeral=True
        )

    @app_commands.command(name="user_leaderboard", description="Check the leaderboard")
    @app_commands.guild_only()
    async def leaderboard(self, interaction: discord.Interaction):
        await interaction.response.defer()
        board = await get_guild_leaderboard(interaction.guild)
        if not board:
            await interaction.followup.send("Nobody has any XP yet. Go study and feed the pet!")
            return
        pet = await database.get_pet(interaction.guild_id)
        await interaction.followup.send(embed=build_embed(board, pet[1] if pet else None))

    @tasks.loop(time=POST_TIME)
    async def daily_leaderboard(self):
        for guild_id, pet_name, _last_alert, channel_id in await database.get_all_pets():
            if channel_id is None:
                continue
            guild = self.bot.get_guild(int(guild_id))
            channel = self.bot.get_channel(int(channel_id))
            if guild is None or channel is None:
                continue

            board = await get_guild_leaderboard(guild)
            if not board:
                continue
            try:
                await channel.send(embed=build_embed(board, pet_name))
            except discord.Forbidden:
                pass
    @daily_leaderboard.before_loop
    async def before_daily_leaderboard(self):
        await self.bot.wait_until_ready()

async def setup(bot):
    await bot.add_cog(User(bot))