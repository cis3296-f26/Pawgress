# Manual tests

The pytest suite (116 passed, 2 expected failures) covers the logic by mocking Discord, so it can't show whether the commands actually appear and behave in a real server. Run through these in a test server after any big change.

## Setup

- Use a **test server**, because the hunger alerts ping `@everyone`.
- Pets are created when the bot joins a server, not by a command. To start from zero, stop the bot, delete `data/database.db`, **kick the bot and re-invite it**, then start it again. If you skip the re-invite, pet commands reply "Pet not found."
- The store restocks as soon as the bot starts, so purchases work straight away.
- Prices: Regular Food 5 coins (+10 hunger), Super Food 15 (+20), Mega Food 40 (+50), Golden Treat 70 (+100). You earn 1 coin per 2 minutes studied, paid when a focus period ends or you run `/study_stop`.

## Tests

| # | Steps | Expected |
|---|-------|----------|
| 1 | Start the bot with `py main.py` | Console prints "Logged in as ..." with no errors |
| 2 | Re-invite the bot to the server | Welcome message from Pawgress the Dog with a pet card, and a note that alerts will be posted in that channel |
| 3 | Type `/` in the server | All Pawgress commands show up: help, pet_*, study_*, store_*, user_* |
| 4 | `/help` | Embed with General, Pet, Study, Store and User sections listing every command |
| 5 | `/pet_display` | Pet card image showing "Pawgress The Dog", a hunger value and a hunger bar |
| 6 | `/pet_rename` with a new name | "Your pet is now named **name**!" |
| 7 | `/pet_change` and pick Cat | "You now have a **Cat**!" |
| 8 | `/pet_display` again | Card shows the new name, the Cat type and a cat image |
| 9 | `/pet_channel` and pick a different channel | "Pet messages will now be sent to #channel." |
| 10 | `/user_info` on a new account | Embed with Balance 0 coins and Total XP 0, no items. Everyone in the channel can see it |
| 11 | `/store_catalog` | Regular, Super, Mega and Golden Treat with hunger, cost and stock, cheapest first |
| 12 | `/store_buy` Regular Food with 0 coins | "You don't have enough coins for **Regular Food** (5 coins).", only you can see it |
| 13 | `/study_info` | Embed describing Pomodoro, 90-minute block and Freeflow, only you can see it |
| 14 | `/study_start` Freeflow, wait 4 minutes, `/study_stop` | "Started Flowtime Study Method!", then "Timer stopped. Studied for 4 minutes." |
| 15 | `/user_info` | Balance is 2 coins |
| 16 | `/study_stop` with nothing running | "No timer to be stopped." |
| 17 | `/study_start` Pomodoro and leave it for 25 minutes | Bot pings you in the channel for a 5 minute break, and your balance goes up by 12 coins |
| 18 | `/store_buy` Regular Food once you have 5+ coins | "... bought **Regular Food** for 5 coins!" with the new balance and stock left. Balance goes down by 5 |
| 19 | `/user_info` | Shows Regular Food with the right quantity |
| 20 | `/pet_feed` and start typing "Reg" | Autocomplete lists "Regular Food (+10 hunger)" |
| 21 | Pick Regular Food and send it | Embed with the pet card, "**You** fed Pawgress **Regular Food**!" and a reaction line. Hunger goes up by 10 |
| 22 | `/user_info` | Total XP went up by 10 and Regular Food is gone from the inventory |
| 23 | `/pet_feed` again with no Regular Food left | "You don't have any **Regular Food**!", only you can see it |
| 24 | `/user_leaderboard` | Embed with you ranked first with your XP |
| 25 | Have a second person buy and feed enough to pass your XP | Bot announces "<@them> has taken first place from <@you> in the leaderboard!" |
| 26 | `/user_gift` with amount 0 | "Cannot gift less than 1", only you can see it |
| 27 | `/user_gift` more coins than you have | "Too few coins to gift", only you can see it |
| 28 | `/user_gift` a valid amount to another member | "**You** gifted **n** coins to **member**!" and both balances update in `/user_info` |
| 29 | Wait for a hunger alert (the pet starts at 50 hunger) | `@everyone` message from the pet, for example "I'm getting a bit hungry..." |
| 30 | Try `/pet_display` or `/store_buy` in a DM with the bot | Discord won't offer them, since they're server-only (`/help` and `/study_info` still appear) |
| 31 | Have a second person run `/user_info` | Their coins, XP and items are separate from yours |
