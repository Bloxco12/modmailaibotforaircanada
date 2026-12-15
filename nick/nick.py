import discord
from discord.ext import commands


class Nick(commands.Cog):
    """Allow users to change their own nickname and admins to change others'."""

    def __init__(self, bot: commands.Bot):
        self.bot = bot

    async def _apply_nickname(
        self,
        ctx: commands.Context,
        member: discord.Member,
        nickname: str | None,
    ) -> None:
        if ctx.guild is None:
            await ctx.send("This command can only be used inside a server.")
            return

        bot_member = ctx.guild.me
        if bot_member is None or not bot_member.guild_permissions.manage_nicknames:
            await ctx.send("I need the **Manage Nicknames** permission to change nicknames.")
            return

        if member.id == ctx.guild.owner_id:
            await ctx.send("I cannot change the nickname of the server owner.")
            return

        if bot_member.top_role <= member.top_role:
            await ctx.send(
                "I cannot change that member's nickname because their highest role is "
                "equal to or higher than my highest role."
            )
            return

        if nickname is not None and len(nickname) > 32:
            await ctx.send("Nicknames must be **32 characters or fewer**.")
            return

        reason = f"Changed by {ctx.author} ({ctx.author.id})"

        try:
            await member.edit(nick=nickname, reason=reason)
        except discord.Forbidden:
            await ctx.send("Discord denied permission to update that nickname.")
            return
        except discord.HTTPException as exc:
            await ctx.send(f"Failed to update nickname: {exc}")
            return

        if nickname is None:
            await ctx.send(f"Reset nickname for **{member}** (`{member.id}`).")
        else:
            await ctx.send(f"Updated nickname for **{member}** (`{member.id}`) to **{nickname}**.")

    @commands.command(name="nick")
    @commands.guild_only()
    async def nick(self, ctx: commands.Context, *, nickname: str | None = None) -> None:
        """Change your own nickname in the server."""
        if not isinstance(ctx.author, discord.Member):
            await ctx.send("Could not resolve your server member profile.")
            return

        cleaned_nick = nickname.strip() if nickname is not None else None
        if cleaned_nick == "":
            cleaned_nick = None

        await self._apply_nickname(ctx, ctx.author, cleaned_nick)

    @commands.command(name="changenick")
    @commands.guild_only()
    @commands.has_permissions(administrator=True)
    async def changenick(
        self,
        ctx: commands.Context,
        user_id: int,
        *,
        nickname: str | None = None,
    ) -> None:
        """Change another member's nickname by user ID (Administrator only)."""
        assert ctx.guild is not None

        member = ctx.guild.get_member(user_id)
        if member is None:
            try:
                member = await ctx.guild.fetch_member(user_id)
            except discord.NotFound:
                await ctx.send(f"No member with ID `{user_id}` was found in this server.")
                return
            except discord.HTTPException as exc:
                await ctx.send(f"Error looking up member `{user_id}`: {exc}")
                return

        cleaned_nick = nickname.strip() if nickname is not None else None
        if cleaned_nick == "":
            cleaned_nick = None

        await self._apply_nickname(ctx, member, cleaned_nick)

    @changenick.error
    async def changenick_error(
        self, ctx: commands.Context, error: commands.CommandError
    ) -> None:
        if isinstance(error, commands.MissingPermissions):
            await ctx.send("You need the **Administrator** permission to use this command.")
        elif isinstance(error, commands.MissingRequiredArgument):
            await ctx.send(
                f"Usage: `{ctx.prefix}changenick <user id> [nickname]`"
            )
        elif isinstance(error, commands.BadArgument):
            await ctx.send(
                f"Invalid user ID. Usage: `{ctx.prefix}changenick <user id> [nickname]`"
            )
        else:
            raise error


async def setup(bot: commands.Bot) -> None:
    await bot.add_cog(Nick(bot))
