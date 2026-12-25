"""Read settings from a .env file and the environment. No extra packages needed."""

import os


def read_env_file(path=".env"):
    """Read KEY=value lines from a .env file. Missing file means no settings."""
    values = {}
    if not os.path.exists(path):
        return values
    with open(path, encoding="utf-8") as handle:
        for line in handle:
            line = line.strip()
            if not line or line.startswith("#") or "=" not in line:
                continue
            key, value = line.split("=", 1)
            values[key.strip()] = value.strip().strip('"').strip("'")
    return values


def load_settings(env_path=".env"):
    """Environment variables win over the .env file."""
    values = read_env_file(env_path)
    values.update({k: v for k, v in os.environ.items() if k in KNOWN_KEYS})

    def number(key):
        text = values.get(key, "").strip()
        return float(text) if text else None

    return {
        "target_cpa": number("TARGET_CPA"),
        "min_roas": number("MIN_ROAS"),
        "ai_summary": values.get("AI_SUMMARY", "off").strip().lower() in ("on", "true", "yes", "1"),
        "ai_api_key": values.get("AI_API_KEY", ""),
        "ai_api_url": values.get("AI_API_URL", "https://api.openai.com/v1/chat/completions"),
        "ai_model": values.get("AI_MODEL", "gpt-4o-mini"),
    }


KNOWN_KEYS = ["TARGET_CPA", "MIN_ROAS", "AI_SUMMARY", "AI_API_KEY", "AI_API_URL", "AI_MODEL"]
