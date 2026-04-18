CREATE DATABASE IF NOT EXISTS tier_testing;
USE tier_testing;

CREATE TABLE IF NOT EXISTS players (
    discord_id BIGINT PRIMARY KEY,
    uuid VARCHAR(36),
    minecraft_username VARCHAR(32)
);

CREATE TABLE IF NOT EXISTS tiers (
    discord_id BIGINT PRIMARY KEY,
    uuid VARCHAR(36),
    minecraft_username VARCHAR(32),
    tier VARCHAR(10) DEFAULT 'Unranked',
    peak_tier VARCHAR(10) DEFAULT 'Unranked',
    points INT DEFAULT 0,
    region VARCHAR(10),
    server VARCHAR(50),
    last_time_tested DATETIME,
    is_retired BOOLEAN DEFAULT FALSE
);

CREATE TABLE IF NOT EXISTS testing_tickets (
    channel_id BIGINT PRIMARY KEY,
    tested_user_id BIGINT,
    created_by BIGINT,
    creation_time DATETIME,
    warning_sent BOOLEAN DEFAULT FALSE
);

CREATE TABLE IF NOT EXISTS tickets_meta (
    channel_id BIGINT PRIMARY KEY,
    is_exempt BOOLEAN DEFAULT FALSE,
    ticket_type VARCHAR(20) DEFAULT 'eval',
    region VARCHAR(10),
    tester1_id BIGINT,
    tester2_id BIGINT,
    result VARCHAR(20),
    score VARCHAR(20),
    eval_passed BOOLEAN DEFAULT FALSE,
    deadline DATETIME,
    closed_at DATETIME
);

CREATE TABLE IF NOT EXISTS cooldowns (
    id INT AUTO_INCREMENT PRIMARY KEY,
    discord_id BIGINT,
    guild_id BIGINT,
    tier VARCHAR(10),
    expires_at DATETIME,
    given_by BIGINT,
    UNIQUE KEY unique_cd (discord_id, tier)
);

CREATE TABLE IF NOT EXISTS lt2_records (
    id INT AUTO_INCREMENT PRIMARY KEY,
    guild_id BIGINT,
    discord_id BIGINT,
    strikes INT DEFAULT 0,
    defences INT DEFAULT 0,
    can_retier BOOLEAN DEFAULT FALSE,
    last_updated DATETIME DEFAULT CURRENT_TIMESTAMP,
    UNIQUE KEY unique_record (guild_id, discord_id)
);

CREATE TABLE IF NOT EXISTS strikes_log (
    id INT AUTO_INCREMENT PRIMARY KEY,
    guild_id BIGINT,
    discord_id BIGINT,
    username VARCHAR(64),
    tier VARCHAR(10),
    opponent_id BIGINT,
    opponent_name VARCHAR(64),
    result VARCHAR(20),
    score VARCHAR(20),
    strike_count INT DEFAULT 0,
    defence_count INT DEFAULT 0,
    thread_id BIGINT,
    recorded_at DATETIME DEFAULT CURRENT_TIMESTAMP
);

CREATE TABLE IF NOT EXISTS staff_points (
    id INT AUTO_INCREMENT PRIMARY KEY,
    guild_id BIGINT,
    discord_id BIGINT,
    username VARCHAR(64),
    points FLOAT DEFAULT 0,
    last_updated DATETIME DEFAULT CURRENT_TIMESTAMP,
    UNIQUE KEY unique_pts (guild_id, discord_id)
);

CREATE TABLE IF NOT EXISTS points_log (
    id INT AUTO_INCREMENT PRIMARY KEY,
    guild_id BIGINT,
    discord_id BIGINT,
    points FLOAT,
    reason VARCHAR(255),
    logged_at DATETIME DEFAULT CURRENT_TIMESTAMP
);

CREATE TABLE IF NOT EXISTS verifications (
    id INT AUTO_INCREMENT PRIMARY KEY,
    guild_id BIGINT,
    discord_id BIGINT,
    mc_uuid VARCHAR(36),
    mc_username VARCHAR(32),
    verified_at DATETIME DEFAULT CURRENT_TIMESTAMP,
    UNIQUE KEY unique_verify (guild_id, discord_id)
);

CREATE TABLE IF NOT EXISTS command_permissions (
    id INT AUTO_INCREMENT PRIMARY KEY,
    guild_id BIGINT,
    command_name VARCHAR(64),
    role_id BIGINT,
    UNIQUE KEY unique_perm (guild_id, command_name, role_id)
);

CREATE TABLE IF NOT EXISTS audit_log (
    id INT AUTO_INCREMENT PRIMARY KEY,
    guild_id BIGINT,
    action VARCHAR(64),
    actor_id BIGINT,
    target_id BIGINT,
    details TEXT,
    logged_at DATETIME DEFAULT CURRENT_TIMESTAMP
);

CREATE TABLE IF NOT EXISTS promotions (
    id INT AUTO_INCREMENT PRIMARY KEY,
    guild_id BIGINT,
    discord_id BIGINT,
    username VARCHAR(64),
    old_tier VARCHAR(10),
    new_tier VARCHAR(10),
    promoted_by BIGINT,
    promoted_at DATETIME DEFAULT CURRENT_TIMESTAMP
);

CREATE TABLE IF NOT EXISTS guild_config (
    guild_id BIGINT PRIMARY KEY,
    log_channel BIGINT,
    results_channel BIGINT,
    queue_channel_na BIGINT,
    queue_channel_eu BIGINT,
    queue_channel_as BIGINT,
    strikes_forum BIGINT,
    staff_updates_channel BIGINT,
    points_log_channel BIGINT,
    tester_alert_channel BIGINT,
    high_ticket_category BIGINT,
    lt2_ticket_category BIGINT,
    waitlist_role BIGINT,
    ht3_role BIGINT,
    lt2_role BIGINT,
    ht2_role BIGINT,
    lt1_role BIGINT,
    ht1_role BIGINT,
    lt3_role BIGINT,
    staff_role BIGINT,
    admin_role BIGINT,
    cooldown_days INT DEFAULT 7,
    cooldown_ht3_days INT DEFAULT 14,
    signup_channel BIGINT
);
