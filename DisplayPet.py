from PIL import Image, ImageDraw, ImageFont
from io import BytesIO

class DisplayPet:

    #pet will have 4 levels of hunger; start as 0, goes to 3 when starved
    hunger = 0
    #this will eventually become an array of actual images to send.
    pets = ["Capybara", "Cat", "Dog", "Ferret", "Raccoon"]
    image_array = [
                   ["images/cap/cap3.jpg", "images/cap/cap2.jpg", "images/cap/cap1.jpg", "images/cap/cap0.jpg"],
                   ["images/cat/cat3.webp", "images/cat/cat2.webp", "images/cat/cat1.webp", "images/cat/cat0.webp"],
                   ["images/dog/dog3.webp", "images/dog/dog2.webp", "images/dog/dog1.webp", "images/dog/dog0.webp"],
                   ["images/fer/fer3.webp", "images/fer/fer2.webp", "images/fer/fer1.webp", "images/fer/fer0.webp"],
                   ["images/rac/rac3.webp", "images/rac/rac2.webp", "images/rac/rac1.webp", "images/rac/rac0.webp"]]

    def __init__(self):
        pass

    #increase or decrease hunger from function calls
    def hunger_increase(self):
        self.hunger = min(3, self.hunger + 1)
        return

    def hunger_decrease(self):
        self.hunger = max(0, self.hunger - 1)
        return

    # need function that sends image dependent on hunger
    # need function to swap image array on pet type change

    def display(self, hunger, type):
        t = self.pets.index(type)
        return self.image_array[t][max(0, hunger - 1) // 25]

    def hunger_bar(self, hunger):
        total_boxes = 10

        filled = round(hunger / 100 * total_boxes)
        empty = total_boxes - filled

        return "█" * filled + "░" * empty



    #This is what the user sees when they wanna display pet
    def display_pet_card(self, image_path, pet_name, pet_type, hunger):

        width, height = 600, 220

        img = Image.new("RGB", (width, height), (45, 49, 55))
        draw = ImageDraw.Draw(img)

        draw.rounded_rectangle(
            (0, 0, width - 1, height - 1),
            radius=20,
            fill=(45, 49, 55)
        )

        # Load pet image
        pet = Image.open(image_path).convert("RGBA")
        pet.thumbnail((170, 170), Image.Resampling.NEAREST)

        pet_x = 25
        pet_y = (height - pet.height) // 2

        img.paste(pet, (pet_x, pet_y), pet)

        # Pet name
        name = f"{pet_name} The {pet_type}"
        max_width = 345
        font_size = 40

        while font_size > 12:
            title_font = ImageFont.truetype(
                "arial.ttf",
                font_size
            )
            text_width = draw.textbbox(
                (0, 0),
                name,
                font=title_font
            )[2]

            if text_width <= max_width:
                break

            font_size -= 1

        draw.text(
            (225, 45),
            name,
            font=title_font,
            fill=(255, 255, 255)
        )
            
        # Hunger
        hunger_font = ImageFont.truetype("arial.ttf", 30)

        draw.text(
            (225, 105),
            f"Hunger: {hunger}/100",
            font=hunger_font,
            fill=(200, 200, 200)
        )
        draw.text(
            (225, 150),
            self.hunger_bar(hunger),
            font=hunger_font,
            fill=(97, 191, 174)
        )

        # Return image
        output = BytesIO()
        img.save(output, format="PNG")
        output.seek(0)

        return output
