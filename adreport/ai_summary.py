"""Optional AI summary. Off by default.

Only the calculated totals are sent (platform and campaign numbers),
never the raw CSV files. If anything goes wrong, the report is still
written without the AI part.
"""

import json
import urllib.request


def build_prompt(report):
    """Turn the report numbers into a short prompt."""
    keep = ["platform", "campaign", "cost", "clicks", "leads", "conversions",
            "conversion_value", "ctr", "cpc", "cpl", "cpa", "roas"]
    data = {
        "date": report["date"],
        "overall": {k: report["overall"].get(k) for k in keep},
        "platforms": [{k: p.get(k) for k in keep} for p in report["platforms"]],
        "campaigns": [{k: c.get(k) for k in keep} for c in report["campaigns"]],
        "rule_based_notes": report["notes"],
    }
    return (
        "You are helping a performance marketer read yesterday's ad results. "
        "Using ONLY the numbers below, write 3 to 5 short bullet points in simple English: "
        "what went well, what needs attention, and one next step. Do not invent numbers. "
        "Money is in Indian rupees.\n\n" + json.dumps(data, indent=2)
    )


def get_ai_summary(report, settings, opener=urllib.request.urlopen):
    """Return AI text, or None if turned off, not set up, or the call fails."""
    if not settings.get("ai_summary"):
        return None
    if not settings.get("ai_api_key"):
        print("AI summary is on but AI_API_KEY is empty. Skipping the AI part.")
        return None

    body = json.dumps({
        "model": settings["ai_model"],
        "messages": [{"role": "user", "content": build_prompt(report)}],
        "temperature": 0.2,
    }).encode("utf-8")
    request = urllib.request.Request(
        settings["ai_api_url"],
        data=body,
        headers={"Content-Type": "application/json", "Authorization": f"Bearer {settings['ai_api_key']}"},
    )
    try:
        with opener(request, timeout=30) as response:
            answer = json.loads(response.read().decode("utf-8"))
        return answer["choices"][0]["message"]["content"]
    except Exception as error:  # network, bad key, unexpected reply
        print(f"AI summary failed ({type(error).__name__}). The report was written without it.")
        return None
