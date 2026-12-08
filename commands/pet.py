from os import name
import discord
from discord import app_commands
from discord.ext import commands
from pet import Pet
from PIL import Image
import DisplayPet
import database

print(database.__file__)
print(dir(database))

FOOD_REACTIONS = {
    1: [
        "A regular food!?!?!? I am still so starving!!!! Time to lock in!!!!",
        "I am still so hungry!!! You need to get to studying!!!",
        "Ah, ol' reliable",
        "What would I do without you :)"
    ],
    2: [
        "One meal can only do so much, you need to hit the books more often",
        "Ah, a Super Food, very very good",
        "Man what a luxury! Thanks for this Super Food",
        "I am so so full, I couldn't eat another morsel",
    ],
    3: [
        "Oh sweet ambrosia, your studying efforts have helped me out tremendously!",
        "Not only have your efforts afforded me this wonderful Mega Food,"
        " imagine what this'll do for your grades!",
        "Wonderful incredible amazing Mega Food my dear, I will "
        "be by your side till the end of the earth!",
        "My humble liege, while my appreciation to your offering holds no bounds, I am full beyond belief. "
        "I can only nibble on this feast for kings"
    ],

    4:
    [
        "I am utmost grateful! Words cannot express how happy I am to have this golden treat!!",
        "Food granted by the gods. Pets and kings spend years searching for a treat just like this.",
        "Your brain power must be unmatched to afford this!"
        " I will follow thy greatness till the end of the earth!",
        "Thank you my liege! This feast has fed me for a thousand years!"
    ]
}


def hunger_level(hunger: int):
    if hunger < 25:
        return 0
    elif hunger < 50:
        return 1
    elif hunger < 75:
        return 2
    else:
        return 3

def hunger_reaction(food_value: int, hunger: int):
    return FOOD_REACTIONS[food_value][hunger_level(hunger)]
class Pets(commands.Cog):

    disp = DisplayPet.DisplayPet()
    def __init__(self, bot):
        self.bot = bot


    #RENAME PET
    @app_commands.command(name="pet_rename", description="Rename your server's pet")
    @app_commands.guild_only()
    async def rename_pet(self, interaction: discord.Interaction, name: str):
        if not await database.get_pet(interaction.guild_id):
            await interaction.response.send_message("Pet not found.")
            return

        await database.rename_pet(interaction.guild_id, name)
        await interaction.response.send_message(f"Your pet is now named **{name}**!")


    #SELECT PET
    PET_TYPES = ["Dog", "Cat", "Capybara", "Ferret", "Raccoon"]

    @app_commands.command(name="pet_change", description="Change what type of pet you have")
    @app_commands.choices(pet_type=[app_commands.Choice(name=t, value=t) for t in PET_TYPES])
    @app_commands.guild_only()
    async def change_pet(self, interaction: discord.Interaction, pet_type: app_commands.Choice[str]):
        if not await database.get_pet(interaction.guild_id):
            await interaction.response.send_message("Pet not found.")
            return

        await database.set_pet_type(interaction.guild_id, pet_type.value)
        await interaction.response.send_message(f"You now have a **{pet_type.value}**!")
    
    #FEED PET
    @app_commands.command(name="pet_feed", description="Feed your pet")
    @app_commands.describe(food="Choose what type of food to feed your pet")
    @app_commands.guild_only()
    async def pet_feed(self, interaction: discord.Interaction, food: int):

        pet = await database.get_pet(interaction.guild_id)
        if not pet:
            await interaction.response.send_message("Pet not found.", ephemeral=True)
            return

        item = await database.get_item(food)
        if item is None:
            await interaction.response.send_message("That item doesn't exist.", ephemeral=True)
            return
        item_name, hunger_restored, _cost, _stock = item

        hunger_before = await database.get_hunger(interaction.guild_id)
        if hunger_before >= database.HUNGER_MAX:
            await interaction.response.send_message(f"{pet[1]} is already full!", ephemeral=True)
            return

        # Everything that can fail is done; now consume the item
        user_id = await database.get_or_create_user(interaction.user.id, interaction.user.name)
        if not await database.remove_item(user_id, food):
            await interaction.response.send_message(
                f"You don't have any **{item_name}**!", ephemeral=True
            )
            return

        reaction = hunger_reaction(food, hunger_before)
        new_hunger = await database.add_hunger(interaction.guild_id,hunger_restored)

        # Notify users that leaderboard has changed (if one surpasses another)
        previous_list = await database.get_xp_ranking()
        previous_leader = previous_list[0]
        await database.add_xp(interaction.user.id, interaction.user.name, hunger_restored)
        current_list = await database.get_xp_ranking()
        current_leader = current_list[0]

        #Display pet card and then message at the buttom
        hunger = await database.get_hunger(interaction.guild_id)
        image_path = self.disp.display(hunger, pet[2])
        
        pet_card = self.disp.display_pet_card(
            image_path,
            pet[1],
            pet[2],
            hunger
        )

        file = discord.File(pet_card, filename="pet_card.png")

        embed = discord.Embed(
            color=discord.Color.from_rgb(97, 191, 174)
        )
        embed.set_image(url="attachment://pet_card.png")

        embed.set_footer(text="Pawgress • Study and feed your pet!")

        embed.add_field(
            name=f"**{interaction.user.display_name}** fed {pet[1]} **{item_name}**!",
            value=(
                f"__{reaction}__"
            ),
            inline=False,
        )

        await interaction.response.send_message(embed=embed, file=file)

        if previous_list != None and current_list != None:
        
            if previous_leader[0] != current_leader[0]:
                await self.announce_leaderboard(
                    interaction,
                    previous_leader,
                    current_leader
                )

    @pet_feed.autocomplete("food")
    async def pet_feed_autocomplete(self, interaction: discord.Interaction, current: str):
        items = await database.get_store_items()
        return [
            app_commands.Choice(name=f"{name} (+{hunger} hunger)", value=item_id)
            for item_id, name, hunger, _cost, _stock in items
            if current.lower() in name.lower()
        ][:25]
    
    #PET DISPLAY
    @app_commands.command(name="pet_display", description="Display the state of your pet")
    @app_commands.guild_only()
    async def pet_display(self, interaction: discord.Interaction):

        pet = await database.get_pet(interaction.guild_id)
        hunger = await database.get_hunger(interaction.guild_id)
        if pet is None:
            await interaction.response.send_message("Pet not found.")
            return
        image_path = self.disp.display(hunger, pet[2])
        
        
        pet_card = self.disp.display_pet_card(
            image_path,
            pet[1],
            pet[2],
            hunger
        )

        file = discord.File(pet_card, filename="pet_card.png")

        embed = discord.Embed(
            color=discord.Color.from_rgb(97, 191, 174)
        )

        embed.set_image(url="attachment://pet_card.png")

        embed.set_footer(text="Pawgress • Study and feed your pet!")

        await interaction.response.send_message(embed=embed, file=file)

    @app_commands.command(name="pet_channel", description="Modify where pet messages are sent")
    @app_commands.guild_only()
    async def pet_channel(self, interaction: discord.Interaction, channel: discord.TextChannel):

        await database.set_alert_channel(interaction.guild_id, channel.id)

        await interaction.response.send_message(f"Pet messages will now be sent to {channel.mention}.")

    #When a user surpasses another in first place
    async def announce_leaderboard(self, interaction, previous_leader, current_leader):
        await interaction.followup.send(
            f"<@{current_leader[0]}> has taken first place "
            f"from <@{previous_leader[0]}> in the leaderboard!"
        )

async def setup(bot):
    await bot.add_cog(Pets(bot))