import pytest
from PIL import Image, ImageFont
import DisplayPet as dp


@pytest.fixture
def disp():
    return dp.DisplayPet()


@pytest.fixture(autouse=True)
def fake_font(monkeypatch):
    # arial.ttf is Windows-only; substitute Pillow's built-in scalable font
    fonts = {n: ImageFont.load_default(n) for n in range(12, 41)}   # built before patching
    monkeypatch.setattr(ImageFont, "truetype", lambda name, size: fonts[size])


def test_hunger_increase_decrease_clamped(disp):
    for _ in range(10):
        disp.hunger_increase()
    assert disp.hunger == 3
    for _ in range(10):
        disp.hunger_decrease()
    assert disp.hunger == 0


@pytest.mark.parametrize("hunger,idx", [(0, 0), (1, 0), (25, 0), (26, 1), (50, 1), (51, 2), (76, 3), (100, 3)])
def test_display_picks_image_by_hunger(disp, hunger, idx):
    assert disp.display(hunger, "Dog") == dp.DisplayPet.image_array[2][idx]


@pytest.mark.parametrize("pet,row", [("Capybara", 0), ("Cat", 1), ("Dog", 2), ("Ferret", 3), ("Raccoon", 4)])
def test_display_picks_row_by_pet_type(disp, pet, row):
    assert disp.display(60, pet) in dp.DisplayPet.image_array[row]


def test_display_unknown_type_raises(disp):
    with pytest.raises(ValueError):
        disp.display(50, "Dragon")


@pytest.mark.parametrize("hunger,bar", [(0, "░" * 10), (50, "█" * 5 + "░" * 5), (100, "█" * 10)])
def test_hunger_bar(disp, hunger, bar):
    assert disp.hunger_bar(hunger) == bar


@pytest.mark.parametrize("name", ["Rex", "A very very very long pet name that needs shrinking to fit"])
def test_display_pet_card_returns_600x220_png(disp, tmp_path, name):
    p = tmp_path / "pet.png"
    Image.new("RGBA", (300, 300), (255, 0, 0, 255)).save(p)
    out = disp.display_pet_card(str(p), name, "Dog", 42)
    img = Image.open(out)
    assert img.format == "PNG" and img.size == (600, 220)