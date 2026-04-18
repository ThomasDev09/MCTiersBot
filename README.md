# TierTestingBot

A Discord bot for Minecraft PvP communities to manage skill-based tier testing. Includes a regional queue system, testing tickets, LT2 strikes, a staff points system, automatic ticket aging/expiry, monthly leaderboard rollover, and a Flask web dashboard.

---

## Prerequisites

- Python 3.10 or higher
- MySQL database (local or hosted)
- Discord bot token from the Discord Developer Portal

---

## Setup

**1. Clone the project and install dependencies**

```
pip install -r requirements.txt
```

**2. Create your `.env` file**

Copy `.env.example` to `.env` and fill in your values:

```
DISCORD_BOT_TOKEN="your_token_here"
DB_HOST=localhost
DB_USER=root
DB_PASSWORD=your_password
DB_NAME=tier_testing
DASHBOARD_SECRET=any_random_string
```

**3. Set up the database**

Run `schema.sql` against your MySQL instance to create all required tables:

```
mysql -u root -p < schema.sql
```

**4. Configure the bot**

Open `config.py` and fill in all your Discord server IDs — guild, channels, categories, and roles.

**5. Run the bot**

```
python main.py
```

**6. Run the dashboard (optional)**

```
python web/app.py
```

The dashboard will be available at `http://localhost:5000`.

---

## Project Structure

```
main.py                  Bot entry point
config.py                All Discord IDs and tier configuration
database.py              MySQL database layer (async)
schema.sql               Full database schema
requirements.txt

utils/
  constants.py           Tier names, points, colors, reward tiers
  embeds.py              All Discord embed builders
  helpers.py             Shared utilities (UUID lookup, ticket creation, etc.)
  ui.py                  Persistent Views, Buttons, and Modals

cogs/
  commands.py            Main slash commands (close, next, setrank, profiles, etc.)
  events.py              on_ready, waitlist panel setup, command logging
  tasks.py               Background tasks (ticket expiry, queue updates, leaderboards, monthly rollover)
  strikes.py             /strike and /setupstrikes commands
  points.py              /addpoints, /removepoints, /mypoints, /pointslog, /staffleaderboard
  staff.py               /promote, /demote, /promotionlog

web/
  app.py                 Flask dashboard
  templates/
    base.html
    index.html
    dashboard.html
    permissions.html
    strikes.html
    points.html
```

---

## Commands

**Member commands**

- `/profile user` / `/profile username` — View a player's tier and stats
- `/leave` — Leave the waitlist or queue
- `/help` — Interactive guide

**Tester commands**

- `/start` — Go active as a tester (opens queue)
- `/stop` — Go inactive
- `/next` — Pull next player from queue and open a ticket
- `/close` — Finalize a test and assign a rank
- `/skip` — Close a ticket as discontinued
- `/add` / `/remove` / `/addspec` — Manage ticket access
- `/lock` — Toggle send permissions for the testee
- `/rename` — Rename a ticket channel
- `/exempt` / `/unexempt` — Control auto-close exemption
- `/stats` — View your tester statistics

**Staff commands**

- `/setrank user` / `/setrank username` — Update a player's rank
- `/setpeaktier user` / `/setpeaktier username` — Update peak tier
- `/promote` / `/demote` — Role-swapping promotion/demotion with logging
- `/promotionlog` — View recent promotions and demotions
- `/tierwipe` — Reset a player to Unranked
- `/tiertransfer` — Transfer tier data between accounts
- `/forcetest` — Force create a ticket for any user
- `/addtester` / `/removetester` / `/stoptester` — Manage testers
- `/cooldownreset` / `/cooldownset` — Manage testing cooldowns
- `/updatename` — Update a player's Minecraft username
- `/forceauth set` / `/forceauth unlink` — Manually link or unlink accounts
- `/strike` / `/setupstrikes` — LT2 strike tracking
- `/addpoints` / `/removepoints` / `/mypoints` / `/pointslog` / `/staffleaderboard` — Staff points system
- `/config quota` — Set the monthly tester quota

---

## Dashboard

The Flask dashboard at `http://localhost:5000` lets you:

- Configure all channels, categories, roles, and cooldowns per server
- View and manage command permissions per role
- Monitor LT2 strike records and logs
- View the staff points leaderboard and log
- Browse recent promotions/demotions and the audit log

---

## Credits

Original bot structure by **Poppyly** — licensed under CC BY-NC 4.0. Non-commercial use only. You must give credit to the original author. Do not remove credits from `main.py`.
