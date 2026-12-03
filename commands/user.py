import discord
import database
from discord import app_commands
from discord.ext import commands

print(database.__file__)
print(dir(database))

#1: regular, 2: super, 3: mega
COSTS = {1: 15, 2: 20, 3: 45} 


class User(commands.Cog):

    def __init__(self, bot):
        self.bot = bot
  

    @app_commands.command(name="user_gift", description="Gift coins to another person")
    @app_commands.guild_only()
    async def gift_coins(self, interaction: discord.Interaction, member: discord.Member, amount: int):
        if amount < 1:
            await interaction.response.send_message("Cannot gift less than 1", ephemeral=True)
            return
        if await database.gift_coins(interaction.user.id, member.id, amount):
            await interaction.response.send_message(f"**{interaction.user.display_name}** gifted **{amount}** coins to **{member.mention}**!")
        else:
            await interaction.response.send_message("Too few coins to gift", ephemeral=True)


    @app_commands.command(name="user_info", description="Check your inventory and balance")
    @app_commands.guild_only()
    async def user_info(self, interaction: discord.Interaction):

        user_id = await database.get_or_create_user(interaction.user.id, interaction.user.name)

        #Embed will list inventory, balance, and xp
        inventory = await database.get_inventory(user_id)
        coins = await database.get_coins(interaction.user.id)
        xp = await database.get_xp(interaction.user.id)

        embed = discord.Embed(title=f"**{interaction.user.display_name}'s Inventory:**")

        for item_name, quantity, hunger_value in inventory:
            embed.add_field(
                name=item_name,
                value=f"Quantity: **{quantity}**",
                inline=True,
            )
        embed.add_field(
            name = "",
            value = (
                f"**Balance** = {coins} coins\n"
                f"**Total XP** = {xp} XP"
            ),
            inline = False
        )

        await interaction.response.send_message(embed=embed, ephemeral=False)



async def setup(bot):
    await bot.add_cog(User(bot))