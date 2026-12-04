import discord
from discord.ext import commands
import os
from dotenv import load_dotenv
from pathlib import Path
import createTables
import database
import DisplayPet

env_path = Path(__file__).parent / ".env"
print("Looking for:", env_path, "| exists:", env_path.exists())
print("Loaded:", load_dotenv(env_path, override=True))

token = os.getenv("DISCORD_TOKEN")

if not token:
    raise ValueError("DISCORD_TOKEN not found. Check your .env file.")

intents = discord.Intents.default()

intents.guilds = True
intents.message_content = True

DEFAULT_PET_NAME = "Pawgress"
DEFAULT_PET_TYPE = "Dog"

class PawgressBot(commands.Bot):
    def __init__(self):
        super().__init__(command_prefix="/", intents=intents)
        self.disp = DisplayPet.DisplayPet()

    async def setup_hook(self):
        #Create tables first
        await createTables.init_db()   

        #Load command files
        await self.load_extension("commands.help")
        await self.load_extension("commands.pet")
        await self.load_extension("commands.study")
        await self.load_extension("commands.store")
        await self.load_extension("commands.user")
        await self.load_extension("HungerMonitor")

        #Tells discord which commands are available for the bot to use
        await self.tree.sync()   

    async def on_ready(self):
        print(f"Logged in as {self.user}")


    #PET CREATE: This event is triggered when the bot joins a new guild (server)
    async def on_guild_join(self, guild):
        #Create a default pet for the guild if it doesn't exist (skip if server already had one like they re-added it)
        if not await database.get_pet(guild.id):
            await database.create_pet(guild.id, DEFAULT_PET_NAME, DEFAULT_PET_TYPE)

        #Find a channel the bot can send messages in (certain permissions may be required?)
        channel = guild.system_channel
        if channel is None or not channel.permissions_for(guild.me).send_messages:
            channel = next(
                (channel for channel in guild.text_channels
                if channel.permissions_for(guild.me).send_messages),
                None
            )

        if channel is not None:
            await database.set_alert_channel(guild.id, channel.id)

            pet = await database.get_pet(guild.id)
            hunger = await database.get_hunger(guild.id)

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

            await channel.send(
                f"Hello! I'm **{DEFAULT_PET_NAME}** the **{DEFAULT_PET_TYPE}**, your new study companion! 🐾\n"
                f"Use `/pet_rename` and `/pet_change` to make me your own, or `/help` to see everything I can do.\n"
                f"-# I'll post alerts here. Use `/pet_channel` to pick a different channel.", embed=embed, file=file
            )


bot = PawgressBot()
bot.run(token)