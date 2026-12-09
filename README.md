# Pawgress
A helpful study bot for discord that acts as a pet for you and your study group! The bot will track your time studying and will reward you for doing so. You may then use your rewards to keep your group pet alive and happy.

## Installation
To install the bot to your server, use the link: https://discord.com/oauth2/authorize?client_id=1562131394514255912&permissions=8&integration_type=0&scope=bot<br>
The bot should already be running on a server. <br>

If you would like to use your own key and run a local verion follow these steps:<br?>
To install, and run it locally all you need is the code in this repo and python, python dotenv, discord, and the aiosqulite library, Pillow.<br>

You can use the following commands in terminal:<br>
py -m pip install discord.py<br>
py -m pip install python-dotenv<br>
py -m pip install aiosqlite<br>
py -m pip install Pillow<br>

## Build
No build of the application is needed in order to run the Discord Bot as Pawgress runs on directly the Python Interpreter and the code is uploaded onto a server that is hosting it.

## Run
If you want to run the bot for yourself on your local machine, run the python file locally (main.py). Normally you should be able to access the hosted bot by downloading it into your discord server.

### Run commands:
# help command
/help - bot will list commands

# Pet Commands
/pet_rename - rename your group's pet<br>
/pet_chage - Change your pet type<br>
/pet_display - Display your pet<br>
/pet_feed - Feed your pet<br>
/pet_channel - Modify where pet messages are sent<br>

# Study Commands
/study_info - display descriptions of each study method<br>
/study_start - select a study method and start a study session<br>
/study_stop - end your study session<br>

# Store Commands
/store_catalog - display food items and their prices<br>
/store_buy - select and buy food for your pet<br>

# User Commands
/user_gift - Gift coins to another person<br>
/user_info - View inventory, balance, and xp<br>
/user_leaderboard - View the leaderboard<br>

## Testing
Install the test dependencies and run pytest from the project folder:

py -m pip install -r requirements-dev.txt<br>
py -m pytest<br>

The tests use a temporary database so they won't touch your real one, and they don't need a Discord token. There's also a checklist for testing the bot in a real server in tests/MANUAL_TESTS.md.
