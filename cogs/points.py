import discord
from discord import app_commands
from discord.ext import commands

import config
from database import add_staff_points, get_staff_points, get_points_leaderboard, get_points_log, audit_log
from utils.helpers import check_permission, get_reward_tier
from utils.embeds import tier_embed, set_footer


class PointsCog(commands.Cog):
    def __init__(self, bot: commands.Bot):
        self.bot = bot

    async def log_points_to_channel(self, guild_id: int, discord_id: int, points: float, reason: str):
        log_channel = self.bot.get_channel(config.LOGGING_CHANNEL_ID)
        if not log_channel:
            return
        embed = tier_embed(
            "📊 Points Awarded",
            f"<@{discord_id}> received **+{points} pts** for: `{reason}`",
            color=discord.Color.gold()
        )
        data = await get_staff_points(guild_id, discord_id)
        if data:
            embed.add_field(name="Total Points", value=f"{data['points']:.1f} pts", inline=True)
            tier_num, rewards = get_reward_tier(data["points"])
            if tier_num:
                embed.add_field(name=f"Reward Tier {tier_num}", value="\n".join(rewards), inline=True)
        await log_channel.send(embed=embed)

    @app_commands.command(name="addpoints", description="Manually add staff points to a user.")
    @app_commands.describe(user="User", points="Points to add", reason="Reason")
    @app_commands.guilds(config.GUILD_ID)
    async def addpoints(self, interaction: discord.Interaction, user: discord.Member, points: float, reason: str):
        if not await check_permission(interaction, config.MANAGER_ROLE_ID, config.REGULATOR_ROLE_ID):
            return
        await add_staff_points(interaction.guild_id, user.id, user.display_name, points, reason)
        data = await get_staff_points(interaction.guild_id, user.id)
        total = data["points"] if data else points
        embed = tier_embed(
            "✅ Points Added",
            f"{user.mention} received **+{points} pts**\n**Reason:** {reason}\n**Total:** {total:.1f} pts",
            color=discord.Color.gold()
        )
        await interaction.response.send_message(embed=embed)
        await self.log_points_to_channel(interaction.guild_id, user.id, points, reason)
        await audit_log(interaction.guild_id, "add_points", interaction.user.id, user.id, f"+{points}: {reason}")

    @app_commands.command(name="removepoints", description="Remove staff points from a user.")
    @app_commands.describe(user="User", points="Points to remove", reason="Reason")
    @app_commands.guilds(config.GUILD_ID)
    async def removepoints(self, interaction: discord.Interaction, user: discord.Member, points: float, reason: str):
        if not await check_permission(interaction, config.MANAGER_ROLE_ID, config.REGULATOR_ROLE_ID):
            return
        await add_staff_points(interaction.guild_id, user.id, user.display_name, -points, f"Removed: {reason}")
        data = await get_staff_points(interaction.guild_id, user.id)
        total = data["points"] if data else 0
        embed = tier_embed(
            "✅ Points Removed",
            f"{user.mention} had **-{points} pts** removed\n**Reason:** {reason}\n**Total:** {total:.1f} pts",
            color=discord.Color.red()
        )
        await interaction.response.send_message(embed=embed)
        await audit_log(interaction.guild_id, "remove_points", interaction.user.id, user.id, f"-{points}: {reason}")

    @app_commands.command(name="mypoints", description="Check your own staff points.")
    @app_commands.guilds(config.GUILD_ID)
    async def mypoints(self, interaction: discord.Interaction):
        data = await get_staff_points(interaction.guild_id, interaction.user.id)
        pts = data["points"] if data else 0.0
        tier_num, rewards = get_reward_tier(pts)
        embed = tier_embed(
            f"📊 {interaction.user.display_name}'s Points",
            f"**Total:** {pts:.1f} pts",
            color=discord.Color.gold()
        )
        if tier_num:
            embed.add_field(name=f"🏆 Reward Tier {tier_num}", value="\n".join(rewards), inline=False)
        log = await get_points_log(interaction.guild_id, interaction.user.id)
        if log:
            recent = "\n".join(
                f"{'+'if r['points']>0 else ''}{r['points']} — {r['reason']} ({str(r['logged_at'])[:10]})"
                for r in log[:5]
            )
            embed.add_field(name="Recent Activity", value=recent, inline=False)
        await interaction.response.send_message(embed=embed, ephemeral=True)

    @app_commands.command(name="pointslog", description="View the points log for a user.")
    @app_commands.describe(user="User to view")
    @app_commands.guilds(config.GUILD_ID)
    async def pointslog(self, interaction: discord.Interaction, user: discord.Member):
        if not await check_permission(interaction, config.MANAGER_ROLE_ID, config.REGULATOR_ROLE_ID):
            return
        log = await get_points_log(interaction.guild_id, user.id)
        if not log:
            return await interaction.response.send_message(f"No points log for {user.mention}.", ephemeral=True)
        lines = [
            f"{'+'if r['points']>0 else ''}{r['points']} — {r['reason']} ({str(r['logged_at'])[:10]})"
            for r in log[:20]
        ]
        embed = tier_embed(f"📋 Points Log — {user.display_name}", "\n".join(lines), color=discord.Color.gold())
        await interaction.response.send_message(embed=embed, ephemeral=True)

    @app_commands.command(name="staffleaderboard", description="Show the top staff points leaderboard.")
    @app_commands.guilds(config.GUILD_ID)
    async def staffleaderboard(self, interaction: discord.Interaction):
        top = await get_points_leaderboard(interaction.guild_id, 10)
        embed = tier_embed("🏆 Staff Points Leaderboard", color=discord.Color.gold())
        medals = ["🥇", "🥈", "🥉"]
        if not top:
            embed.description = "No data yet."
        else:
            lines = [
                f"{medals[i] if i < 3 else f'`#{i+1}`'} <@{row['discord_id']}> — **{row['points']:.1f} pts**"
                for i, row in enumerate(top)
            ]
            embed.description = "\n".join(lines)
        await interaction.response.send_message(embed=embed)


async def setup(bot: commands.Bot):
    await bot.add_cog(PointsCog(bot))
