import mysql.connector
import logging
import os
import json
from dotenv import load_dotenv
from datetime import datetime, timezone, timedelta
import asyncio

load_dotenv()
DATA_DIR = "data"
os.makedirs(DATA_DIR, exist_ok=True)


def _get_db_connection():
    try:
        return mysql.connector.connect(
            pool_name="tierbot_pool",
            pool_size=10,
            host=os.getenv("DB_HOST"),
            user=os.getenv("DB_USER"),
            password=os.getenv("DB_PASSWORD"),
            database=os.getenv("DB_NAME"),
            charset="utf8mb4",
            collation="utf8mb4_unicode_ci"
        )
    except mysql.connector.Error as err:
        logging.error(f"Database connection error: {err}")
        return None


def _db_write_sync(query, params=None):
    conn = _get_db_connection()
    if not conn:
        return False
    with conn.cursor() as cursor:
        try:
            cursor.execute(query, params)
            conn.commit()
            return True
        except mysql.connector.Error as e:
            logging.error(f"DB Write Error: {e}")
            conn.rollback()
            return False
        finally:
            if conn.is_connected():
                conn.close()


def _db_fetch_one_sync(query, params=None):
    conn = _get_db_connection()
    if not conn:
        return None
    with conn.cursor(dictionary=True) as cursor:
        try:
            cursor.execute(query, params)
            return cursor.fetchone()
        except mysql.connector.Error as e:
            logging.error(f"DB Fetch One Error: {e}")
            return None
        finally:
            if conn.is_connected():
                conn.close()


def _db_fetch_all_sync(query, params=None):
    conn = _get_db_connection()
    if not conn:
        return []
    with conn.cursor(dictionary=True) as cursor:
        try:
            cursor.execute(query, params)
            return cursor.fetchall()
        except mysql.connector.Error as e:
            logging.error(f"DB Fetch All Error: {e}")
            return []
        finally:
            if conn.is_connected():
                conn.close()


def _load_data_from_json_sync(filename: str, default_data=None):
    fp = os.path.join(DATA_DIR, filename)
    try:
        with open(fp, "r") as f:
            return json.load(f)
    except (FileNotFoundError, json.JSONDecodeError):
        return default_data if default_data is not None else {}


def _save_data_to_json_sync(filename: str, data):
    fp = os.path.join(DATA_DIR, filename)
    with open(fp, "w") as f:
        json.dump(data, f, indent=2)


async def db_write(query, params=None):
    return await asyncio.to_thread(_db_write_sync, query, params)


async def db_fetch_one(query, params=None):
    return await asyncio.to_thread(_db_fetch_one_sync, query, params)


async def db_fetch_all(query, params=None):
    return await asyncio.to_thread(_db_fetch_all_sync, query, params)


async def load_data_from_json(filename: str, default_data=None):
    return await asyncio.to_thread(_load_data_from_json_sync, filename, default_data)


async def save_data_to_json(filename: str, data):
    await asyncio.to_thread(_save_data_to_json_sync, filename, data)


async def get_player_data(identifier, by_uuid=False, by_ign=False):
    column = "p.uuid" if by_uuid else "p.minecraft_username" if by_ign else "p.discord_id"
    query = f"""
        SELECT p.discord_id, p.minecraft_username, p.uuid,
               t.tier, t.peak_tier, t.points, t.region, t.server,
               t.last_time_tested, t.is_retired
        FROM players p
        LEFT JOIN tiers t ON p.discord_id = t.discord_id
        WHERE {column} = %s
    """
    return await db_fetch_one(query, (identifier,))


async def get_master_player_record(identifier, by_uuid=False, by_ign=False):
    column = "uuid" if by_uuid else "minecraft_username" if by_ign else "discord_id"
    return await db_fetch_one(f"SELECT * FROM players WHERE `{column}` = %s", (identifier,))


async def is_user_verified(discord_id: int):
    return bool(await db_fetch_one("SELECT 1 FROM players WHERE discord_id = %s", (discord_id,)))


async def is_on_cooldown(user_id: int) -> tuple[bool, timedelta | None]:
    cooldown_data = await db_fetch_one(
        "SELECT expires_at FROM cooldowns WHERE discord_id = %s AND tier IS NULL",
        (user_id,)
    )
    if not cooldown_data or not cooldown_data.get("expires_at"):
        return False, None
    expires_at = cooldown_data["expires_at"].replace(tzinfo=timezone.utc)
    now = datetime.now(timezone.utc)
    if expires_at > now:
        return True, expires_at - now
    await db_write("DELETE FROM cooldowns WHERE discord_id = %s AND tier IS NULL", (user_id,))
    return False, None


async def get_ticket_data(channel_id: int):
    return await db_fetch_one("SELECT * FROM testing_tickets WHERE channel_id = %s", (channel_id,))


async def get_all_tickets():
    return await db_fetch_all("SELECT * FROM testing_tickets")


async def get_strike_record(guild_id: int, discord_id: int):
    return await db_fetch_one(
        "SELECT * FROM lt2_records WHERE guild_id = %s AND discord_id = %s",
        (guild_id, discord_id)
    )


async def upsert_strike_record(guild_id: int, discord_id: int, strikes_delta=0, defences_delta=0):
    record = await get_strike_record(guild_id, discord_id)
    if record:
        new_strikes = max(0, record["strikes"] + strikes_delta)
        new_defences = min(2, record["defences"] + defences_delta)
        can_retier = 1 if new_defences >= 2 else 0
        await db_write(
            "UPDATE lt2_records SET strikes=%s, defences=%s, can_retier=%s, last_updated=NOW() WHERE guild_id=%s AND discord_id=%s",
            (new_strikes, new_defences, can_retier, guild_id, discord_id)
        )
    else:
        new_strikes = max(0, strikes_delta)
        new_defences = max(0, defences_delta)
        can_retier = 1 if new_defences >= 2 else 0
        await db_write(
            "INSERT INTO lt2_records (guild_id, discord_id, strikes, defences, can_retier) VALUES (%s,%s,%s,%s,%s)",
            (guild_id, discord_id, new_strikes, new_defences, can_retier)
        )
    return await get_strike_record(guild_id, discord_id)


async def get_staff_points(guild_id: int, discord_id: int):
    return await db_fetch_one(
        "SELECT * FROM staff_points WHERE guild_id = %s AND discord_id = %s",
        (guild_id, discord_id)
    )


async def add_staff_points(guild_id: int, discord_id: int, username: str, points: float, reason: str):
    existing = await get_staff_points(guild_id, discord_id)
    if existing:
        await db_write(
            "UPDATE staff_points SET points = points + %s, username = %s, last_updated = NOW() WHERE guild_id = %s AND discord_id = %s",
            (points, username, guild_id, discord_id)
        )
    else:
        await db_write(
            "INSERT INTO staff_points (guild_id, discord_id, username, points) VALUES (%s,%s,%s,%s)",
            (guild_id, discord_id, username, points)
        )
    await db_write(
        "INSERT INTO points_log (guild_id, discord_id, points, reason) VALUES (%s,%s,%s,%s)",
        (guild_id, discord_id, points, reason)
    )


async def get_points_leaderboard(guild_id: int, limit: int = 10):
    return await db_fetch_all(
        "SELECT * FROM staff_points WHERE guild_id = %s ORDER BY points DESC LIMIT %s",
        (guild_id, limit)
    )


async def get_points_log(guild_id: int, discord_id: int):
    return await db_fetch_all(
        "SELECT * FROM points_log WHERE guild_id = %s AND discord_id = %s ORDER BY logged_at DESC",
        (guild_id, discord_id)
    )


async def get_verification(guild_id: int, discord_id: int = None, mc_uuid: str = None):
    if discord_id:
        return await db_fetch_one(
            "SELECT * FROM verifications WHERE guild_id = %s AND discord_id = %s",
            (guild_id, discord_id)
        )
    elif mc_uuid:
        return await db_fetch_one(
            "SELECT * FROM verifications WHERE guild_id = %s AND mc_uuid = %s",
            (guild_id, mc_uuid)
        )
    return None


async def set_verification(guild_id: int, discord_id: int, mc_uuid: str, mc_username: str):
    await db_write(
        "INSERT INTO verifications (guild_id, discord_id, mc_uuid, mc_username) VALUES (%s,%s,%s,%s) "
        "ON DUPLICATE KEY UPDATE mc_uuid=VALUES(mc_uuid), mc_username=VALUES(mc_username)",
        (guild_id, discord_id, mc_uuid, mc_username)
    )


async def get_command_permissions(guild_id: int, command_name: str):
    rows = await db_fetch_all(
        "SELECT role_id FROM command_permissions WHERE guild_id = %s AND command_name = %s",
        (guild_id, command_name)
    )
    return [r["role_id"] for r in rows]


async def set_command_permission(guild_id: int, command_name: str, role_id: int):
    await db_write(
        "INSERT IGNORE INTO command_permissions (guild_id, command_name, role_id) VALUES (%s,%s,%s)",
        (guild_id, command_name, role_id)
    )


async def remove_command_permission(guild_id: int, command_name: str, role_id: int):
    await db_write(
        "DELETE FROM command_permissions WHERE guild_id=%s AND command_name=%s AND role_id=%s",
        (guild_id, command_name, role_id)
    )


async def audit_log(guild_id: int, action: str, actor_id: int, target_id: int = None, details: str = None):
    await db_write(
        "INSERT INTO audit_log (guild_id, action, actor_id, target_id, details) VALUES (%s,%s,%s,%s,%s)",
        (guild_id, action, actor_id, target_id, details)
    )


async def log_promotion(guild_id: int, discord_id: int, username: str, old_tier: str, new_tier: str, promoted_by: int):
    await db_write(
        "INSERT INTO promotions (guild_id, discord_id, username, old_tier, new_tier, promoted_by) VALUES (%s,%s,%s,%s,%s,%s)",
        (guild_id, discord_id, username, old_tier, new_tier, promoted_by)
    )


async def get_promotions(guild_id: int, limit: int = 20):
    return await db_fetch_all(
        "SELECT * FROM promotions WHERE guild_id = %s ORDER BY promoted_at DESC LIMIT %s",
        (guild_id, limit)
    )


async def get_guild_config(guild_id: int):
    return await db_fetch_one("SELECT * FROM guild_config WHERE guild_id = %s", (guild_id,)) or {}


async def set_guild_config(guild_id: int, **kwargs):
    existing = await db_fetch_one("SELECT guild_id FROM guild_config WHERE guild_id = %s", (guild_id,))
    if existing:
        sets = ", ".join(f"`{k}` = %s" for k in kwargs)
        await db_write(f"UPDATE guild_config SET {sets} WHERE guild_id = %s", (*kwargs.values(), guild_id))
    else:
        kwargs["guild_id"] = guild_id
        cols = ", ".join(f"`{k}`" for k in kwargs)
        placeholders = ", ".join("%s" for _ in kwargs)
        await db_write(f"INSERT INTO guild_config ({cols}) VALUES ({placeholders})", tuple(kwargs.values()))
