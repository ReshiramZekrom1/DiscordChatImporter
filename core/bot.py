from __future__ import annotations

import json
import os

from disnake import Activity, ActivityType, Intents
from disnake.ext.commands import InteractionBot
from dotenv import load_dotenv

load_dotenv()


def _parse_owner_ids() -> set[int]:
    raw = os.getenv("OWNER_IDS", "")
    return {int(x.strip()) for x in raw.split(",") if x.strip()}


class ImportBot(InteractionBot):
    """A bot that imports messages from a JSON file."""

    def __init__(self, upload_files: bool = False, choose_random_message: bool = False):
        super().__init__(
            intents=Intents.all(),
            owner_ids=_parse_owner_ids(),
            activity=Activity(type=ActivityType.playing, name="around with disnake"),
        )
        self.COGS: list[str] = []

        self.guild_id = int(os.getenv("GUILD_ID", "0"))
        self.role_id = int(os.getenv("ROLE_ID", "0"))

        self.channels_list: list[str] = []
        if os.path.isfile("settings.json"):
            with open("settings.json", encoding="utf-8") as f:
                settings = json.load(f)
            self.upload_files = settings.get("upload_files", upload_files)
            self.choose_random_message = settings.get(
                "choose_random_message", choose_random_message
            )
            self.channels_list = settings.get("channels", [])
        else:
            self.upload_files = upload_files
            self.choose_random_message = choose_random_message

        for file in os.listdir("./cogs"):
            if not file.startswith("_"):
                self.COGS.append(f"cogs.{file}")

    def save_settings(self):
        existing: dict = {}
        if os.path.isfile("settings.json"):
            with open("settings.json", encoding="utf-8") as f:
                existing = json.load(f)

        existing["upload_files"] = self.upload_files
        existing["choose_random_message"] = self.choose_random_message
        existing.setdefault("channels", [])

        with open("settings.json", "w", encoding="utf-8") as f:
            json.dump(existing, f, indent=4)

    async def on_ready(self) -> None:
        guild = self.get_guild(self.guild_id)
        if not guild:
            raise Exception(f"Guild not found (GUILD_ID={self.guild_id})")

        role = guild.get_role(self.role_id)
        if not role:
            raise Exception(f"Role not found (ROLE_ID={self.role_id})")

        for admin in role.members:
            self.owner_ids.add(admin.id)

        admins = []
        for admin_id in self.owner_ids:
            user = self.get_user(admin_id)
            admins.append(user.name if user else f"<unknown:{admin_id}>")
        print(f"Admins: {admins}")
        print(f"We have logged in as {self.user}")

    def setup(self) -> None:
        for file in self.COGS:
            if file.endswith(".py"):
                self.load_extension(f"{file[:-3]}")
                print(f"Loaded cog: {file}")
            else:
                self.load_extension(file)
        print("Cogs loaded")

    def run(self, token: str) -> None:
        print("Setting up bot...")
        self.setup()
        print("Running bot...")
        self.save_settings()
        if not self.channels_list:
            print(
                "[!] No channels configured in settings.json.\n"
                "    Add one or more channel names to the 'channels' array\n"
                '    (e.g. "channels": ["old-server-chat"]) and restart the bot.\n'
                "    Each name must match a file in archived_channels/<name>.json."
            )
        super().run(token)