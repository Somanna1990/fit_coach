# Maps exercise names (lowercase) to YouTube video IDs
# Add more as needed — these are curated, injury-safe demo videos

EXERCISE_VIDEOS: dict[str, str] = {
    # Squat family
    "squat": "aclHkVaku9U",
    "goblet squat": "MeIiIdhvXT4",
    "bulgarian split squat": "2C-uNgKwPLE",
    "leg press": "IZxyjW7LMJA",
    "box squat": "LmJVTaE4PEQ",
    # Hinge family
    "deadlift": "op9kVnSso6Q",
    "romanian deadlift": "JCXUYuzwNrM",
    "hip thrust": "SEdqd1n0cvg",
    "good morning": "YA-h3n9L4YU",
    "kettlebell swing": "YSxHifyI6s8",
    # Push family
    "bench press": "rT7DgCr-3pg",
    "dumbbell bench press": "VmB1G1K7v94",
    "incline dumbbell press": "8iPEnn-ltC8",
    "push up": "IODxDxX7oi4",
    "overhead press": "2yjwXTZbDtY",
    "dumbbell shoulder press": "qEwKCR5JCog",
    "lateral raise": "3VcKaXpzqRo",
    "tricep pushdown": "2-LAMcpzODU",
    "skull crusher": "d_KZxkY_0cM",
    # Pull family
    "pull up": "eGo4IYlbE5g",
    "chin up": "9JC1EwqezGI",
    "lat pulldown": "CAwf7n6Luuc",
    "seated cable row": "GZbfZ033f74",
    "bent over row": "FWJR5Ve8bnQ",
    "dumbbell row": "roCP3RXp0eI",
    "face pull": "HSoHeSjFCsc",
    "bicep curl": "ykJmrZ5v0Oo",
    "hammer curl": "zC3nLlEvin4",
    # Core
    "plank": "ASdvSqZmOvA",
    "dead bug": "g_BYB0R-4Ws",
    "bird dog": "wiFNA3sqjCA",
    "pallof press": "AH_QZLm_0-s",
    "ab wheel rollout": "sxoLL0jByWY",
    "side plank": "K2VljzCC16g",
    "hollow hold": "LlDNef_Ztsc",
    # Cardio / conditioning
    "rowing machine": "H0r_GEhHKYQ",
    "treadmill": "aXrdqW-eBFY",
    "cycling": "g7-RFAOL6VM",
    "jump rope": "u3zgHI8QnqE",
    "battle ropes": "roMJiGNn6fE",
    "box jump": "52r_Ul5k03g",
    # Mobility / warm-up
    "hip flexor stretch": "YQmpO3SBqRM",
    "world greatest stretch": "Yl5qiRDhfxs",
    "thoracic rotation": "8UmqvAp9q0s",
    "ankle circles": "vSMJYcxNhJw",
    "glute bridge": "8bbE64NuDTU",
    "cat cow": "kqnua4rHVVA",
}


def get_video_id(exercise_name: str) -> str | None:
    """Return YouTube video ID for an exercise, or None if not found."""
    key = exercise_name.lower().strip()
    # Exact match first
    if key in EXERCISE_VIDEOS:
        return EXERCISE_VIDEOS[key]
    # Partial match
    for name, vid_id in EXERCISE_VIDEOS.items():
        if name in key or key in name:
            return vid_id
    return None


def get_embed_url(exercise_name: str) -> str | None:
    vid_id = get_video_id(exercise_name)
    if vid_id:
        return f"https://www.youtube.com/embed/{vid_id}"
    return None


def get_watch_url(exercise_name: str) -> str | None:
    vid_id = get_video_id(exercise_name)
    if vid_id:
        return f"https://www.youtube.com/watch?v={vid_id}"
    return None
