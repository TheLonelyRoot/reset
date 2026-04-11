# Instagram Reset Bot

A Telegram bot that triggers Instagram password reset emails for a given username or email address, with built-in access control and Instagram profile lookup.

## Features

- **Password Reset** – Sends Instagram password reset requests via three independent methods (Web Account Recovery API, Mobile API, Advanced Web API / FXCAL Flow) to maximise success rate.
- **Profile Lookup** – Fetches public Instagram profile info (bio, follower/following counts, post count, account type) and sends the profile picture back in Telegram.
- **Access Control** – Only pre-authorised Telegram user IDs can use the bot. Users can request access and admins can approve or deny requests.
- **Admin Tools** – Add/remove users, list authorised users, and broadcast messages to all users.

## Requirements

- Python 3.12
- A Telegram Bot token (from [@BotFather](https://t.me/BotFather))
- Your Telegram user ID (from [@userinfobot](https://t.me/userinfobot))

## Installation

```bash
git clone https://github.com/TheLonelyRoot/reset.git
cd reset
pip install -r requirements.txt
```

## Configuration

Copy the example below and save it as `.env` in the project root:

```env
BOT_TOKEN=<your_telegram_bot_token>
ADMIN_CHAT_ID=<your_telegram_user_id>
AUTHORIZED_USERS=<comma_separated_user_ids>
```

| Variable           | Description                                                  |
|--------------------|--------------------------------------------------------------|
| `BOT_TOKEN`        | Token provided by @BotFather                                 |
| `ADMIN_CHAT_ID`    | Your Telegram user ID – grants full admin privileges         |
| `AUTHORIZED_USERS` | Comma-separated list of user IDs allowed to use the bot      |

> **Never commit your `.env` file to version control.**

## Running the Bot

```bash
python instagram_reset_bot.py
```

The bot will print `Bot started successfully!` and send an online notification to the admin.

## Bot Commands

### User Commands

| Command    | Description                              |
|------------|------------------------------------------|
| `/start`   | Show the welcome message and main menu   |
| `/request` | Request access from the admin            |
| `/cancel`  | Cancel the current operation             |

### Admin Commands

| Command                    | Description                                   |
|----------------------------|-----------------------------------------------|
| `/approve <user_id>`       | Approve a user's access request               |
| `/deny <user_id>`          | Deny a user's access request                  |
| `/adduser <user_id>`       | Manually add an authorised user               |
| `/removeuser <user_id>`    | Remove an authorised user                     |
| `/listusers`               | List all currently authorised users           |
| `/accountinfo <username>`  | Fetch and display an Instagram profile        |
| `/broadcast <message>`     | Send a message to all authorised users        |

### Interactive Menu

After `/start`, authorised users see a **🔄 Reset** button. Pressing it prompts for an Instagram username or email and then fires all three reset methods, reporting which succeeded.

## Project Structure

```
reset/
├── instagram_reset_bot.py   # Main bot source
├── requirements.txt         # Python dependencies
├── runtime.txt              # Python version (3.12.0)
└── .env                     # Environment variables (not committed)
```

## Dependencies

| Package                | Version | Purpose                          |
|------------------------|---------|----------------------------------|
| `python-telegram-bot`  | 21.7    | Telegram Bot API wrapper         |
| `requests`             | 2.31.0  | HTTP requests to Instagram APIs  |
| `instaloader`          | 4.10.3  | Instagram profile scraping       |
| `python-dotenv`        | 1.0.0   | Loading `.env` configuration     |
