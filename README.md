# DiscordChatImporter

(vibecoded)

Import message history exported from [DiscordChatExporter](https://github.com/Tyrrrz/DiscordChatExporter) (JSON format) into a Discord channel, using webhooks to preserve authors, avatars, attachments, replies, reactions and embeds.

This is a fork of the original project by **[Ilirski](https://github.com/Ilirski/DiscordChatImporter)**. See the [Credits](#credits) section.

## What this fork changes

- **Environment-based configuration.** Discord token, guild ID, role ID and owner IDs are loaded from a `.env` file instead of being hardcoded.
- **Dynamic channels list.** The `/import` command reads the available channels from `settings.json` and offers them via autocomplete — no restart needed when you add a new one.
- **Auto-created `settings.json`.** On first launch the bot creates `settings.json` with an empty `channels` array and prints a hint on how to configure it.
- **Original timestamp shown as a muted line.** Each imported message is prefixed with `-# [dd/mm/yy - HH:MM]` (local time of the host machine). The line is only shown when the timestamp differs from the previous message, to keep long log imports readable.
- **Faster imports.** History is flushed to disk every 50 messages instead of after every message, eliminating the quadratic I/O slowdown that made long imports progressively slower.
- **Bug fixes.** Duplicate slash command decorator, duplicate imports, wrong `message_handler` reference.

## Requirements

- Python **3.8+**
- [uv](https://docs.astral.sh/uv/) (handles installs automatically via `uv run`)
- A Discord bot application with the **Message Content** and **Server Members** privileged intents enabled in the [Developer Portal](https://discord.com/developers/applications)

## Setup

### 1. Clone and install

```bash
git clone https://github.com/ReshiramZekrom1/DiscordChatImporter.git
cd DiscordChatImporter
```

Dependencies are managed with uv. You don't need to install anything manually: `uv run` will sync the environment on first launch. If you prefer to sync explicitly:

```bash
uv sync
```

### 2. Create the bot and invite it

1. Create an application in the [Discord Developer Portal](https://discord.com/developers/applications)
2. Under **Bot → Privileged Gateway Intents**, enable **Server Members Intent** and **Message Content Intent**
3. Generate a token and copy it
4. Invite the bot to the target server with these permissions:
   - View Channel
   - Send Messages
   - Embed Links
   - Attach Files
   - Read Message History
   - Manage Webhooks
   - Manage Messages (for pinning)
   - *Administrator also works*

### 3. Configure `.env`

Copy the template and fill in the values:

```bash
cp .env.example .env
```

```env
DISCORD_TOKEN=your-bot-token
GUILD_ID=123456789012345678
ROLE_ID=123456789012345678
OWNER_IDS=111111111111111111,222222222222222222
```

| Variable | Description |
|---|---|
| `DISCORD_BOT_TOKEN` | Bot token from the Developer Portal |
| `GUILD_ID` | ID of the server the bot runs in (Developer Mode → right-click server → Copy Server ID) |
| `ROLE_ID` | ID of a role whose members are added to the bot's owners |
| `OWNER_IDS` | Comma-separated user IDs added to the bot's owners |

### 4. Export your messages

Use [DiscordChatExporter](https://github.com/Tyrrrz/DiscordChatExporter) and export the channel(s) you want to import in **JSON** format. Save each export as:

```
archived_channels/<channel-name>.json
```

The `<channel-name>` is whatever you want; it's the name you'll pick in the `/import` command. For example, `archived_channels/old-server-chat.json`.

> **Important:** Discord webhook attachment links expire. Export and import the same day, otherwise attachments will be missing.

### 5. Configure `settings.json`

On first run the bot creates `settings.json` with an empty channels list. Edit it and add the names of the files you exported (without the `.json` extension):

```json
{
    "upload_files": true,
    "choose_random_message": false,
    "channels": ["old-server-chat"]
}
```

| Key | Description |
|---|---|
| `upload_files` | If `true`, attachments are downloaded and re-uploaded (slower, but preserves files). If `false`, attachments are shown as embeds with their name and original link. |
| `choose_random_message` | If `true`, starts from a random message instead of the first. Useful for testing. |
| `channels` | Names of the JSON exports available in `/import`. The autocomplete reads this file on every invocation, so no restart is needed after edits. |

### 6. Run

```bash
uv run python main.py
```

Expected output:

```
Setting up bot...
Loaded cog: cogs.admin.py
Loaded cog: cogs.importer.py
Cogs loaded
Running bot...
Admins: ['your-username', 'your-bot-name']
We have logged in as your-bot-name#1234
```

## Usage

### `/import`

Import messages from a JSON export.

| Parameter | Required | Description |
|---|---|---|
| `channel` | yes | Name from the `channels` array in `settings.json` (autocomplete) |
| `start_number` | no | Message index to start from. Useful to resume an interrupted import (e.g. `300` starts at message 301) |

Only members with the **Kick Members** permission can see and use this command.

### Other commands

- `/show-hooks` — list the webhooks in the current channel
- `/delete-hooks` — delete all webhooks in the current channel
- `/test-import` — import `archived_channels/test.json` (for debugging)

## Behavior notes

### Authors and app badge

Messages are posted through webhooks, so the author name and avatar are preserved, but Discord shows the **APP** badge next to them. This is a Discord limitation, not a bot bug.

### Replies

Replies are converted to a button showing the referenced author and a preview of the referenced message. The mapping between original and imported message IDs is stored in `message_history.json` so later replies point to the right imported message.

### Attachments

- With `upload_files: true`, each attachment is downloaded (from the path in the JSON) and re-uploaded to the webhook. Files larger than the server limit trigger an interactive prompt in the terminal — do **not** run the bot with `nohup` if your exports contain big files.
- With `upload_files: false`, attachments are shown as embeds with the file name and the original link (which may have expired).

## Running on a Raspberry Pi / headless Linux

The bot works on ARM. Installation is identical:

```bash
git clone https://github.com/ReshiramZekrom1/DiscordChatImporter.git
cd DiscordChatImporter
uv run python main.py
```

If you want to detach from SSH without killing the import, use `tmux`:

```bash
sudo apt install tmux
tmux new -s bot
cd ~/DiscordChatImporter
uv run python -u main.py
# Ctrl+B then D to detach; "tmux attach -t bot" to come back
```

Notes for headless use:

- Set the timezone so timestamps display correctly: `sudo timedatectl set-timezone Europe/Rome`
- Make sure the attachment paths in the JSON exports are valid on Linux (relative paths, or copy the attachments folder together with the JSON)
- The bot can use up to ~1 GB of RAM on large exports; check with `htop`

## Troubleshooting

| Error | Cause | Fix |
|---|---|---|
| `Guild not found` | `GUILD_ID` in `.env` is wrong, or the bot isn't in the server | Check the ID with Developer Mode; re-invite the bot |
| `Role not found` | `ROLE_ID` in `.env` is wrong | Copy the correct role ID from Server Settings → Roles |
| `40060 Interaction has already been acknowledged` | Duplicate response in the code, or two bot instances running | Kill all `python main.py` processes, start only one |
| `10062 Unknown interaction` | Interaction expired before acknowledgment, usually because two instances are competing | `pkill -f "DiscordChatImporter.*main.py"` and restart one instance |
| Command `/import` not visible | Missing **Kick Members** permission, or slash commands not yet synced | Check your role permissions; wait a few minutes after restart |
| `No channels are configured` | `settings.json` has an empty `channels` array | Add the file names (without `.json`) to `channels` — no restart needed |
| Import very slow | `wait=True` on every send + large attachments | Set `upload_files: false` for a quick test; expect ~1–2 seconds per message |

## Credits

Original project by **[Ilirski](https://github.com/Ilirski/DiscordChatImporter)** — this fork keeps the same core architecture (webhook-based import, message history mapping, reaction buttons, reply preview) and adds the configuration, timestamp and performance changes listed above.

## License

See the [original repository](https://github.com/Ilirski/DiscordChatImporter) for license information.
