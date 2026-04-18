rank_full_names = {
    "HT1": "High Tier 1", "LT1": "Low Tier 1", "HT2": "High Tier 2", "LT2": "Low Tier 2",
    "HT3": "High Tier 3", "LT3": "Low Tier 3", "HT4": "High Tier 4", "LT4": "Low Tier 4",
    "HT5": "High Tier 5", "LT5": "Low Tier 5", "Unranked": "Unranked"
}

tier_points = {
    "HT1": 60, "LT1": 45, "HT2": 30, "LT2": 20, "HT3": 10,
    "LT3": 6, "HT4": 4, "LT4": 3, "HT5": 2, "LT5": 1
}

tier_ranking = ["HT1", "LT1", "HT2", "LT2", "HT3", "LT3", "HT4", "LT4", "HT5", "LT5", "Unranked"]

high_testing_tiers = {"HT1", "LT1", "HT2", "LT2", "HT3"}

TIER_COLORS = {
    "HT1": 0xef4444,
    "LT1": 0xfb923c,
    "HT2": 0x4ade80,
    "LT2": 0x60a5fa,
    "HT3": 0xfbbf24,
    "LT3": 0xc084fc,
    "HT4": 0xb464c8,
    "LT4": 0x787878,
    "HT5": 0x787878,
    "LT5": 0x787878,
}

POINT_REASONS = {
    "daily_activity": 0.2,
    "in_game_mute": 0.5,
    "discord_timeout": 0.5,
    "partnership": 1.0,
    "posting_result": 1.0,
    "testing_someone": 1.0,
    "lt2_strikes": 2.0,
    "deadline_closing": 2.0,
    "finding_cheater": 3.0,
    "restriction": 3.0,
}

TIER_REWARDS = {
    1: {"range": (1, 24),   "rewards": ["Cooldown Reset (15pts)", "Custom Emoji Head (25pts)"]},
    2: {"range": (25, 49),  "rewards": ["Custom Role Color (30pts)", "Custom Role Icon (40pts)"]},
    3: {"range": (50, 69),  "rewards": ["Host Event (50pts)", "In-Game VIP Rank (60pts)", "Nitro Basic (65pts)"]},
    4: {"range": (70, 89),  "rewards": ["Host Event w/ @here (70pts)", "Host Event w/ @everyone (80pts)"]},
    5: {"range": (90, 9999),"rewards": ["In-Game Staff Rank (90pts)", "Nitro (90pts)"]},
}
