import discord
from discord import app_commands
from discord.ext import commands

import config
from database import db_write, get_player_data, log_promotion, get_promotions, audit_log
from utils.helpers import check_permission
from utils.embeds import tier_embed, set_footer
from utils.constants import rank_full_names, tier_ranking, TIER_COLORS


class StaffCog(commands.Cog):
    def __init__(self, bot: commands.Bot):
        self.bot = bot

    def _get_tier_role_id(self, tier: str) -> int | None:
        return config.rank_roles_dict.get(tier)

    @app_commands.command(name="promote", description="Promote a user to a new tier and update their roles.")
    @app_commands.describe(user="User to promote", new_tier="Tier to promote to")
    @app_commands.choices(new_tier=[app_commands.Choice(name=t, value=t) for t in tier_ranking if t != "Unranked"])
    @app_commands.guilds(config.GUILD_ID)
    async def promote(self, interaction: discord.Interaction, user: discord.Member, new_tier: str):
        if not await check_permission(interaction, config.REGULATOR_ROLE_ID, config.MANAGER_ROLE_ID):
            return
        await interaction.response.defer()
        player_data = await get_player_data(user.id) or {}
        old_tier = player_data.get("tier", "Unranked")
        old_role_id = self._get_tier_role_id(old_tier)
        new_role_id = self._get_tier_role_id(new_tier)
        if old_role_id:
            old_role = interaction.guild.get_role(old_role_id)
            if old_role and old_role in user.roles:
                try:
                    await user.remove_roles(old_role)
                except Exception:
                    pass
        if new_role_id:
            new_role = interaction.guild.get_role(new_role_id)
            if new_role:
                try:
                    await user.add_roles(new_role)
                except Exception:
                    pass
        new_points = config.tier_points.get(new_tier, 0)
        current_peak = player_data.get("peak_tier", "Unranked")
        new_peak = current_peak
        if new_tier != "Unranked" and (current_peak == "Unranked" or tier_ranking.index(new_tier) < tier_ranking.index(current_peak)):
            new_peak = new_tier
        await db_write(
            "UPDATE tiers SET tier=%s, peak_tier=%s, points=%s WHERE discord_id=%s",
            (new_tier, new_peak, new_points, user.id)
        )
        await log_promotion(interaction.guild_id, user.id, user.display_name, old_tier, new_tier, interaction.user.id)
        await audit_log(interaction.guild_id, "promotion", interaction.user.id, user.id, f"{old_tier} -> {new_tier}")
        embed = discord.Embed(title="🎉 Promotion", description=f"{user.mention} has been promoted!", color=discord.Color.gold())
        embed.add_field(name="Previous Rank", value=rank_full_names.get(old_tier, old_tier), inline=True)
        embed.add_field(name="New Rank", value=rank_full_names.get(new_tier, new_tier), inline=True)
        embed.add_field(name="Promoted by", value=interaction.user.mention, inline=True)
        set_footer(embed)
        await interaction.followup.send(embed=embed)

    @app_commands.command(name="demote", description="Demote a user to a lower tier and update their roles.")
    @app_commands.describe(user="User to demote", new_tier="Tier to demote to", reason="Reason for demotion")
    @app_commands.choices(new_tier=[app_commands.Choice(name=t, value=t) for t in tier_ranking if t != "Unranked"])
    @app_commands.guilds(config.GUILD_ID)
    async def demote(self, interaction: discord.Interaction, user: discord.Member, new_tier: str, reason: str = "No reason provided"):
        if not await check_permission(interaction, config.REGULATOR_ROLE_ID, config.MANAGER_ROLE_ID):
            return
        await interaction.response.defer()
        player_data = await get_player_data(user.id) or {}
        old_tier = player_data.get("tier", "Unranked")
        old_role_id = self._get_tier_role_id(old_tier)
        new_role_id = self._get_tier_role_id(new_tier)
        if old_role_id:
            old_role = interaction.guild.get_role(old_role_id)
            if old_role and old_role in user.roles:
                try:
                    await user.remove_roles(old_role)
                except Exception:
                    pass
        if new_role_id:
            new_role = interaction.guild.get_role(new_role_id)
            if new_role:
                try:
                    await user.add_roles(new_role)
                except Exception:
                    pass
        new_points = config.tier_points.get(new_tier, 0)
        await db_write("UPDATE tiers SET tier=%s, points=%s WHERE discord_id=%s", (new_tier, new_points, user.id))
        await log_promotion(interaction.guild_id, user.id, user.display_name, old_tier, new_tier, interaction.user.id)
        await audit_log(interaction.guild_id, "demotion", interaction.user.id, user.id, f"{old_tier} -> {new_tier}: {reason}")
        embed = discord.Embed(title="📉 Demotion", description=f"{user.mention} has been demoted.", color=discord.Color.red())
        embed.add_field(name="Previous Rank", value=rank_full_names.get(old_tier, old_tier), inline=True)
        embed.add_field(name="New Rank", value=rank_full_names.get(new_tier, new_tier), inline=True)
        embed.add_field(name="Demoted by", value=interaction.user.mention, inline=True)
        embed.add_field(name="Reason", value=reason, inline=False)
        set_footer(embed)
        await interaction.followup.send(embed=embed)

    @app_commands.command(name="promotionlog", description="View recent promotions and demotions.")
    @app_commands.guilds(config.GUILD_ID)
    async def promotionlog(self, interaction: discord.Interaction):
        promos = await get_promotions(interaction.guild_id, 15)
        if not promos:
            return await interaction.response.send_message("No promotions logged yet.", ephemeral=True)
        lines = []
        for p in promos:
            old = p.get("old_tier") or "Unranked"
            new = p.get("new_tier") or "Unranked"
            arrow = "⬆️" if (tier_ranking.index(new) if new in tier_ranking else 99) < (tier_ranking.index(old) if old in tier_ranking else 99) else "⬇️"
            lines.append(f"{arrow} <@{p['discord_id']}> | {old} → {new} | {str(p['promoted_at'])[:10]}")
        embed = tier_embed("📋 Promotion/Demotion Log", "\n".join(lines), color=discord.Color.blurple())
        await interaction.response.send_message(embed=embed)


async def setup(bot: commands.Bot):
    await bot.add_cog(StaffCog(bot))
