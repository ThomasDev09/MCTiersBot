from flask import Flask, render_template, request, redirect, url_for, flash
import sys, os, requests
sys.path.insert(0, os.path.dirname(os.path.dirname(__file__)))
from dotenv import load_dotenv

load_dotenv(os.path.join(os.path.dirname(os.path.dirname(__file__)), ".env"))

app = Flask(__name__, template_folder="templates")
app.secret_key = os.getenv("DASHBOARD_SECRET", "tiertestingbot_dashboard_2026")

BOT_TOKEN = os.getenv("DISCORD_BOT_TOKEN")
HEADERS = {"Authorization": f"Bot {BOT_TOKEN}"}
DISCORD_API = "https://discord.com/api/v10"

DB_HOST = os.getenv("DB_HOST")
DB_USER = os.getenv("DB_USER")
DB_PASSWORD = os.getenv("DB_PASSWORD")
DB_NAME = os.getenv("DB_NAME")


def get_db():
    import mysql.connector
    return mysql.connector.connect(
        host=DB_HOST, user=DB_USER, password=DB_PASSWORD,
        database=DB_NAME, charset="utf8mb4", collation="utf8mb4_unicode_ci"
    )


def db_query(query, params=None, fetchall=True):
    conn = get_db()
    with conn.cursor(dictionary=True) as cur:
        cur.execute(query, params or ())
        result = cur.fetchall() if fetchall else cur.fetchone()
    conn.close()
    return result


def db_exec(query, params=None):
    conn = get_db()
    with conn.cursor() as cur:
        cur.execute(query, params or ())
        conn.commit()
    conn.close()


def discord_get(endpoint):
    try:
        r = requests.get(f"{DISCORD_API}{endpoint}", headers=HEADERS, timeout=5)
        if r.status_code == 200:
            return r.json()
    except Exception:
        pass
    return None


def get_bot_guilds():
    return discord_get("/users/@me/guilds") or []


def get_guild_channels(guild_id):
    channels = discord_get(f"/guilds/{guild_id}/channels") or []
    text_channels = sorted([c for c in channels if c["type"] in [0, 5, 15]], key=lambda c: c["name"])
    categories = sorted([c for c in channels if c["type"] == 4], key=lambda c: c["name"])
    return text_channels, categories


def get_guild_roles(guild_id):
    roles = discord_get(f"/guilds/{guild_id}/roles") or []
    return sorted([r for r in roles if r["name"] != "@everyone"], key=lambda r: r["position"], reverse=True)


def get_guild_info(guild_id):
    return discord_get(f"/guilds/{guild_id}") or {}


def get_configured_guilds():
    rows = db_query("SELECT DISTINCT guild_id FROM guild_config")
    return [r["guild_id"] for r in rows]


@app.route("/")
def index():
    db_guilds = get_configured_guilds()
    bot_guilds = get_bot_guilds()
    guilds = []
    for g in bot_guilds:
        guilds.append({
            "id": int(g["id"]),
            "name": g["name"],
            "icon": f"https://cdn.discordapp.com/icons/{g['id']}/{g['icon']}.png" if g.get("icon") else None,
            "in_db": int(g["id"]) in db_guilds
        })
    bot_ids = [int(g["id"]) for g in bot_guilds]
    for gid in db_guilds:
        if gid not in bot_ids:
            guilds.append({"id": gid, "name": str(gid), "icon": None, "in_db": True})
    return render_template("index.html", guilds=guilds)


@app.route("/guild/<int:guild_id>")
def dashboard(guild_id):
    cfg = db_query("SELECT * FROM guild_config WHERE guild_id = %s", (guild_id,), fetchall=False) or {}
    tierlist = db_query("SELECT * FROM tiers ORDER BY tier ASC") or []
    promotions = db_query("SELECT * FROM promotions WHERE guild_id = %s ORDER BY promoted_at DESC LIMIT 20", (guild_id,)) or []
    leaderboard = db_query("SELECT * FROM staff_points WHERE guild_id = %s ORDER BY points DESC LIMIT 20", (guild_id,)) or []
    audit = db_query("SELECT * FROM audit_log WHERE guild_id = %s ORDER BY logged_at DESC LIMIT 50", (guild_id,)) or []
    strikes = db_query("SELECT * FROM lt2_records WHERE guild_id = %s ORDER BY strikes DESC", (guild_id,)) or []
    guild_info = get_guild_info(guild_id)
    text_channels, categories = get_guild_channels(guild_id)
    roles = get_guild_roles(guild_id)
    return render_template(
        "dashboard.html",
        guild_id=guild_id, guild_info=guild_info, cfg=cfg,
        tierlist=tierlist, promotions=promotions,
        leaderboard=leaderboard, audit=audit, strikes=strikes,
        channels=text_channels, categories=categories, roles=roles
    )


@app.route("/guild/<int:guild_id>/config", methods=["POST"])
def save_config(guild_id):
    data = request.form.to_dict()
    int_fields = [
        "log_channel", "results_channel", "queue_channel_na", "queue_channel_eu",
        "queue_channel_as", "strikes_forum", "staff_updates_channel", "points_log_channel",
        "tester_alert_channel", "high_ticket_category", "lt2_ticket_category",
        "waitlist_role", "ht3_role", "lt2_role", "ht2_role", "lt1_role", "ht1_role",
        "lt3_role", "staff_role", "admin_role", "cooldown_days", "cooldown_ht3_days",
        "signup_channel"
    ]
    kwargs = {}
    for f in int_fields:
        if f in data and data[f].strip() and data[f].strip() != "0":
            try:
                kwargs[f] = int(data[f])
            except ValueError:
                pass
    if kwargs:
        existing = db_query("SELECT guild_id FROM guild_config WHERE guild_id = %s", (guild_id,), fetchall=False)
        if existing:
            sets = ", ".join(f"`{k}` = %s" for k in kwargs)
            db_exec(f"UPDATE guild_config SET {sets} WHERE guild_id = %s", (*kwargs.values(), guild_id))
        else:
            kwargs["guild_id"] = guild_id
            cols = ", ".join(f"`{k}`" for k in kwargs)
            placeholders = ", ".join("%s" for _ in kwargs)
            db_exec(f"INSERT INTO guild_config ({cols}) VALUES ({placeholders})", tuple(kwargs.values()))
    flash("✅ Config saved!", "success")
    return redirect(url_for("dashboard", guild_id=guild_id))


@app.route("/guild/<int:guild_id>/permissions")
def permissions(guild_id):
    commands_list = [
        "list", "strike", "passeval", "close", "next", "autoadd", "deadline",
        "removedeadline", "demotionfight", "leaderboard", "stats", "broadcastlist",
        "showlist", "checkverify", "cleanuplists", "cooldownreset", "cooldownset",
        "setupstrikes", "setweight", "showweights", "skip", "transcript",
        "forcetest", "add", "remove", "promote", "demote",
        "addtester", "removetester", "addpoints", "removepoints",
        "tierwipe", "tiertransfer", "forceauth"
    ]
    perms = {}
    for cmd in commands_list:
        rows = db_query(
            "SELECT role_id FROM command_permissions WHERE guild_id = %s AND command_name = %s",
            (guild_id, cmd)
        ) or []
        perms[cmd] = [r["role_id"] for r in rows]
    roles = get_guild_roles(guild_id)
    return render_template("permissions.html", guild_id=guild_id, perms=perms, commands=commands_list, roles=roles)


@app.route("/guild/<int:guild_id>/permissions/set", methods=["POST"])
def set_permission(guild_id):
    cmd = request.form["command"]
    role_id = request.form["role_id"].strip()
    action = request.form["action"]
    if action == "add" and role_id.isdigit():
        db_exec(
            "INSERT IGNORE INTO command_permissions (guild_id, command_name, role_id) VALUES (%s, %s, %s)",
            (guild_id, cmd, int(role_id))
        )
        flash(f"Role added to /{cmd}", "success")
    elif action == "remove" and role_id.isdigit():
        db_exec(
            "DELETE FROM command_permissions WHERE guild_id = %s AND command_name = %s AND role_id = %s",
            (guild_id, cmd, int(role_id))
        )
        flash(f"Role removed from /{cmd}", "success")
    return redirect(url_for("permissions", guild_id=guild_id))


@app.route("/guild/<int:guild_id>/strikes")
def strikes(guild_id):
    records = db_query("SELECT * FROM lt2_records WHERE guild_id = %s ORDER BY strikes DESC", (guild_id,)) or []
    logs = db_query("SELECT * FROM strikes_log WHERE guild_id = %s ORDER BY recorded_at DESC LIMIT 50", (guild_id,)) or []
    return render_template("strikes.html", guild_id=guild_id, records=records, logs=logs)


@app.route("/guild/<int:guild_id>/points")
def points(guild_id):
    lb = db_query("SELECT * FROM staff_points WHERE guild_id = %s ORDER BY points DESC LIMIT 50", (guild_id,)) or []
    logs = db_query("SELECT * FROM points_log WHERE guild_id = %s ORDER BY logged_at DESC LIMIT 100", (guild_id,)) or []
    return render_template("points.html", guild_id=guild_id, leaderboard=lb, logs=logs)


if __name__ == "__main__":
    app.run(host="0.0.0.0", port=5000, debug=True)
