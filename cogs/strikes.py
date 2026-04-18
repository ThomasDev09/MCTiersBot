import discord
from discord import app_commands
from discord.ext import commands

import config
from database import (
    db_write, db_fetch_one, db_fetch_all,
    upsert_strike_record, get_strike_record, add_staff_points, audit_log
)
from utils.helpers import check_permission
from utils.embeds import tier_embed, set_footer


class StrikesCog(commands.Cog):
    def __init__(self, bot: commands.Bot):
        self.bot = bot

    @app_commands.command(name="setupstrikes", description="Create a strike thread for a player in the strikes forum.")
    @app_commands.describe(user="User to create a strike thread for")
    @app_commands.guilds(config.GUILD_ID)
    async def setupstrikes(self, interaction: discord.Interaction, user: discord.Member):
        if not await check_permission(interaction, config.MODERATOR_ROLE_ID, config.SENIOR_TESTER_ROLE_ID):
            return
        from database import get_verification
        await interaction.response.defer(ephemeral=True)
        forum_id = config.STRIKES_FORUM_CHANNEL_ID if hasattr(config, "STRIKES_FORUM_CHANNEL_ID") else None
        if not forum_id:
            return await interaction.followup.send("❌ Strikes forum channel is not configured in config.py.", ephemeral=True)
        forum = self.bot.get_channel(forum_id)
        if not isinstance(forum, discord.ForumChannel):
            return await interaction.followup.send("❌ The configured strikes channel must be a Forum channel.", ephemeral=True)
        ver = await get_verification(interaction.guild_id, discord_id=user.id)
        mc_uuid = ver["mc_uuid"] if ver else None
        mc_name = ver["mc_username"] if ver else user.display_name
        embed = discord.Embed(
            title="Personal Strike Log",
            description=f"{user.mention}",
            color=discord.Color.orange()
        )
        if mc_uuid:
            embed.add_field(name="UUID", value=f"`{mc_uuid}`", inline=False)
            skin_url = f"https://crafatar.com/renders/body/{mc_uuid.replace('-','')}?overlay"
            embed.set_thumbnail(url=skin_url)
        thread_with_msg = await forum.create_thread(name=mc_name, content=f"{user.mention}", embed=embed)
        thread = thread_with_msg.thread
        await db_write(
            "INSERT INTO strikes_log (guild_id, discord_id, username, tier, opponent_id, opponent_name, result, score, thread_id) VALUES (%s,%s,%s,%s,%s,%s,%s,%s,%s)",
            (interaction.guild_id, user.id, user.display_name, "setup", 0, "setup", "setup", "0/0", thread.id)
        )
        await interaction.followup.send(f"✅ Strike thread created: {thread.mention}", ephemeral=True)

    @app_commands.command(name="strike", description="Record an LT2+ strike or defence result.")
    @app_commands.describe(
        user="Player who fought",
        opponent="Their opponent",
        score="Score (e.g. 2-4)",
        tier="Tier the fight was for"
    )
    @app_commands.choices(tier=[
        app_commands.Choice(name="LT2", value="LT2"),
        app_commands.Choice(name="HT2", value="HT2"),
        app_commands.Choice(name="LT1", value="LT1"),
        app_commands.Choice(name="HT3", value="HT3"),
    ])
    @app_commands.guilds(config.GUILD_ID)
    async def strike(self, interaction: discord.Interaction, user: discord.Member, opponent: discord.Member, score: str, tier: str):
        if not await check_permission(interaction, config.SENIOR_TESTER_ROLE_ID, config.MODERATOR_ROLE_ID):
            return
        await interaction.response.defer()
        try:
            parts = score.split("-")
            user_score = int(parts[0])
            opp_score = int(parts[1])
        except Exception:
            return await interaction.followup.send("❌ Invalid score format. Use e.g. `2-4`.", ephemeral=True)
        is_strike = (user_score < opp_score) and (user_score in [1, 2]) and (opp_score == 4)
        is_defence = (user_score > opp_score) and (opp_score in [1, 2]) and (user_score == 4)
        result = "Loss" if is_strike else ("Win" if is_defence else "Other")
        record = await upsert_strike_record(
            interaction.guild_id, user.id,
            strikes_delta=1 if is_strike else 0,
            defences_delta=1 if is_defence else 0
        )
        strike_count = record["strikes"] if record else 0
        defence_count = record["defences"] if record else 0
        can_retier = record["can_retier"] if record else 0
        thread_row = await db_fetch_one(
            "SELECT thread_id FROM strikes_log WHERE guild_id=%s AND discord_id=%s AND thread_id IS NOT NULL ORDER BY id DESC LIMIT 1",
            (interaction.guild_id, user.id)
        )
        thread_id = thread_row["thread_id"] if thread_row else None
        await db_write(
            "INSERT INTO strikes_log (guild_id, discord_id, username, tier, opponent_id, opponent_name, result, score, strike_count, defence_count, thread_id) VALUES (%s,%s,%s,%s,%s,%s,%s,%s,%s,%s,%s)",
            (interaction.guild_id, user.id, user.display_name, tier, opponent.id, opponent.display_name, result, score, strike_count, defence_count, thread_id)
        )
        if thread_id:
            thread = self.bot.get_channel(thread_id)
            if thread:
                ts = discord.utils.utcnow().strftime("%A, %B %d, %Y %I:%M %p")
                win_loss = "Won" if is_defence else "Lost"
                embed = discord.Embed(
                    title="Strike Update",
                    color=discord.Color.red() if is_strike else discord.Color.green()
                )
                embed.description = (
                    f"<@{user.id}> {win_loss} {score} vs. <@{opponent.id}> ({strike_count}/3)\n"
                    f"Time: {ts}"
                )
                embed.add_field(name="Tier", value=tier, inline=True)
                embed.add_field(name="Opponent", value=opponent.mention, inline=True)
                set_footer(embed)
                await thread.send(embed=embed)
        if strike_count >= 3:
            lt2_role = interaction.guild.get_role(config.LT2_ROLE_ID) if hasattr(config, "LT2_ROLE_ID") else None
            ht3_role = interaction.guild.get_role(config.HT3_ROLE_ID)
            if lt2_role and lt2_role in user.roles:
                try:
                    await user.remove_roles(lt2_role)
                except Exception:
                    pass
            if ht3_role:
                try:
                    await user.add_roles(ht3_role)
                except Exception:
                    pass
            staff_updates_channel = interaction.guild.get_channel(config.LOGGING_CHANNEL_ID)
            if staff_updates_channel:
                demote_embed = tier_embed(
                    "⚠️ Auto-Demotion",
                    f"{user.mention} received **3 strikes** in {tier} and has been automatically demoted to HT3.",
                    color=discord.Color.red()
                )
                await staff_updates_channel.send(embed=demote_embed)
            await upsert_strike_record(interaction.guild_id, user.id, strikes_delta=-3)
            await audit_log(interaction.guild_id, "auto_demotion", interaction.user.id, user.id, f"3 strikes in {tier}")
        if can_retier:
            staff_updates_channel = interaction.guild.get_channel(config.LOGGING_CHANNEL_ID)
            if staff_updates_channel:
                retier_embed = tier_embed(
                    "🛡️ Retier Unlocked",
                    f"{user.mention} earned **2 defences** in {tier} and can now retier.",
                    color=discord.Color.gold()
                )
                await staff_updates_channel.send(embed=retier_embed)
        await add_staff_points(interaction.guild_id, interaction.user.id, interaction.user.display_name, 2.0, "LT2 Strikes")
        embed = tier_embed(
            f"{'⚡ Strike' if is_strike else '🛡️ Defence'} Recorded",
            f"**Player:** {user.mention}\n"
            f"**Opponent:** {opponent.mention}\n"
            f"**Score:** {score}\n"
            f"**Tier:** {tier}\n"
            f"**Strikes:** {strike_count}/3  |  **Defences:** {defence_count}/2"
            + (f"\n\n⚠️ **3 strikes reached — demoted to HT3!**" if strike_count >= 3 else "")
            + (f"\n\n✅ **2 defences reached — can retier!**" if can_retier else ""),
            color=discord.Color.red() if is_strike else discord.Color.green()
        )
        await interaction.followup.send(embed=embed)


async def setup(bot: commands.Bot):
    await bot.add_cog(StrikesCog(bot))
