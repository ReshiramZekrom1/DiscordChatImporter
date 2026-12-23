import json
from pathlib import Path

import disnake
from disnake import Permissions
from disnake.ext import commands

from core.bot import ImportBot
from core.messages import MessageHandler

import disnake
from disnake.ext import commands

CHANNELS_DIR = Path(__file__).parents[1] / "archived_channels"
SETTINGS_FILE = Path(__file__).parents[1] / "settings.json"

def _load_channels() -> list[str]:
    """Read the 'channels' array from settings.json on every call."""
    if SETTINGS_FILE.exists():
        with open(SETTINGS_FILE, encoding="utf-8") as f:
            return json.load(f).get("channels", [])
    return []


async def channel_autocomplete(
    inter: disnake.ApplicationCommandInteraction, current: str
) -> list[str]:
    return [c for c in _load_channels() if current.lower() in c.lower()]


class Importer(commands.Cog):
    def __init__(self, bot: ImportBot):
        self.bot = bot
        self.message_handler = MessageHandler(bot.upload_files, bot.choose_random_message)

    @commands.slash_command(
        name="test-import",
        description="Test importing messages",
        default_member_permissions=Permissions(kick_members=True),
    )
    async def test_import_messages(self, inter: disnake.ApplicationCommandInteraction):
        with open(
            Path(__file__).parents[1].joinpath("archived_channels/test.json"),
        ) as f:
            data = json.load(f)
        print("Channel: test")
        await inter.response.send_message(
            content="Processing messages in test...", ephemeral=True, delete_after=5
        )
        await self.message_handler.process_messages(inter, 0, data)

    @commands.slash_command(
        name="import",
        description="Import messages from a json file",
        default_member_permissions=Permissions(kick_members=True),
    )
    @commands.slash_command(name="import")
    async def import_messages(
        self,
        inter: disnake.ApplicationCommandInteraction,
        channel: str = commands.Param(autocomplete=channel_autocomplete),
        start_number: int = commands.Param(default=0),
    ):
        await inter.response.defer(ephemeral=True)

        available = _load_channels()
        if not available:
            await inter.followup.send(
                "No channels are configured. Add one or more channel names to the "
                "`channels` array in `settings.json` (each must match a file in "
                "`archived_channels/<name>.json`) and try again. "
                "No restart is needed.",
                ephemeral=True,
            )
            return

        if channel not in available:
            await inter.followup.send(
                f"Channel `{channel}` is not listed in `settings.json`. "
                f"Available: {', '.join(f'`{c}`' for c in available)}",
                ephemeral=True,
            )
            return

        with open(CHANNELS_DIR / f"{channel}.json", encoding="utf-8") as f:
            data = json.load(f)

        print(f"Channel: {channel}")
        await inter.followup.send(
            content=f"Processing messages in `{channel}`...",
            ephemeral=True,
            delete_after=15,
        )
        await self.bot.message_handler.process_messages(inter, start_number, data)

    @commands.slash_command(name="show-hooks")
    async def show_hooks(self, inter: disnake.ApplicationCommandInteraction):
        webhooks = await inter.channel.webhooks()  # type: ignore
        # Format webhooks
        webhooks = [f"{webhook.name} - {webhook.url}" for webhook in webhooks]
        await inter.channel.send(webhooks)  # type: ignore

    @commands.slash_command(name="delete-hooks")
    async def delete_hooks(self, inter: disnake.ApplicationCommandInteraction):
        webhooks = await inter.channel.webhooks()  # type: ignore
        if len(webhooks) == 0:
            await inter.channel.send("No webhooks to delete.")
            return

        for webhook in webhooks:
            await disnake.Webhook.delete(webhook)

        await inter.channel.send("Deleted all webhooks.")


def setup(bot):
    bot.add_cog(Importer(bot))
