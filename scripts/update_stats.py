#!/usr/bin/env python3
"""Generate the local profile stats SVG using GitHub's API. Standard library only."""
import argparse
import datetime as dt
import json
import os
from pathlib import Path
import tempfile
import urllib.parse
import urllib.request
from xml.sax.saxutils import escape

ROOT = Path(__file__).resolve().parents[1]
OUT = ROOT / "assets" / "activity.svg"
COLORS = ("#172729", "#17483f", "#247962", "#40b69a", "#86f2d5")
LEVELS = {"NONE": 0, "FIRST_QUARTILE": 1, "SECOND_QUARTILE": 2,
          "THIRD_QUARTILE": 3, "FOURTH_QUARTILE": 4}
QUERY = """
query Profile($login: String!) {
  user(login: $login) {
    contributionsCollection {
      contributionCalendar {
        totalContributions
        weeks {
          contributionDays { date contributionLevel }
        }
      }
    }
  }
}
"""


def api(url, token, body=None):
    data = json.dumps(body).encode() if body is not None else None
    headers = {
        "Accept": "application/vnd.github+json",
        "Authorization": f"Bearer {token}",
        "User-Agent": "SharpNetOps-profile-stats",
        "X-GitHub-Api-Version": "2022-11-28",
    }
    if data is not None:
        headers["Content-Type"] = "application/json"
    req = urllib.request.Request(url, data=data, headers=headers)
    with urllib.request.urlopen(req, timeout=30) as response:
        return json.load(response)


def fetch(login, token):
    name = urllib.parse.quote(login, safe="")
    base = f"https://api.github.com/users/{name}"
    user = api(base, token)
    repos = []
    page = 1
    while True:
        batch = api(f"{base}/repos?type=owner&per_page=100&page={page}", token)
        if not isinstance(batch, list):
            raise ValueError("Unexpected repository API response")
        repos.extend(r for r in batch if not r["private"] and not r["fork"])
        if len(batch) < 100:
            break
        page += 1
    result = api("https://api.github.com/graphql", token,
                 {"query": QUERY, "variables": {"login": login}})
    if result.get("errors"):
        raise RuntimeError("GitHub GraphQL request returned errors.")
    calendar = result["data"]["user"]["contributionsCollection"]["contributionCalendar"]
    return {
        "repos": len(repos),
        "stars": sum(r["stargazers_count"] for r in repos),
        "followers": user["followers"],
        "contributions": calendar["totalContributions"],
        "weeks": calendar["weeks"],
        "updated": dt.datetime.now(dt.timezone.utc).date().isoformat(),
    }


def render(stats=None):
    pending = stats is None
    s = stats or {}
    text = [
        '<svg xmlns="http://www.w3.org/2000/svg" width="900" height="286" viewBox="0 0 900 286" role="img" aria-labelledby="title desc">',
        '<title id="title">GitHub activity</title>',
        '<desc id="desc">' + ("Awaiting the first GitHub Actions refresh." if pending else
          escape(f'{s["repos"]} public non-fork repositories, {s["stars"]} stars, {s["followers"]} followers, {s["contributions"]} contributions in the past year.')) + '</desc>',
        '<rect x="1" y="1" width="898" height="284" fill="#080f13" stroke="#38615e" stroke-width="2"/>',
        '<rect x="2" y="2" width="896" height="29" fill="#15302f"/>',
        '<path d="M2 32H898M2 255H898" stroke="#38615e"/>',
        '<g font-family="DejaVu Sans Mono, Liberation Mono, Courier New, monospace" font-size="12">',
        '<text x="17" y="21" fill="#b9f8e9" font-size="13" font-weight="bold">GITHUB / ACTIVITY</text>',
        f'<text x="883" y="21" fill="#9abbb8" text-anchor="end">{"AWAITING SYNC" if pending else "DAILY SNAPSHOT"}</text>',
    ]
    metrics = [("repos", "PUBLIC REPOS*"), ("stars", "STARS EARNED*"),
               ("followers", "FOLLOWERS"), ("contributions", "CONTRIBUTIONS / YEAR")]
    for i, (key, label) in enumerate(metrics):
        x = 24 + i * 216
        value = "--" if pending else f"{s[key]:,}"
        text.extend([
            f'<rect x="{x}" y="45" width="204" height="55" fill="#0c171c" stroke="#315150"/>',
            f'<text x="{x+11}" y="62" fill="#88a4a4" font-size="11">{label}</text>',
            f'<text x="{x+11}" y="88" fill="#86f2d5" font-size="23" font-weight="bold">{value}</text>',
        ])
    # GitHub calendar is Sunday-first; position dates by weekday rather than list offset.
    weeks = s.get("weeks", [])
    if pending:
        for i in range(53):
            for day in range(7):
                x, y = 98 + i * 14, 131 + day * 14
                text.append(f'<rect x="{x}" y="{y}" width="11" height="11" fill="{COLORS[0]}"/>')
    else:
        if len(weeks) > 54:
            raise ValueError("Calendar exceeds expected one-year width")
        month, last_label = None, -10
        for i, week in enumerate(weeks):
            for day in week["contributionDays"]:
                date = dt.date.fromisoformat(day["date"])
                y = 131 + ((date.weekday() + 1) % 7) * 14
                x = 98 + i * 14
                if date.month != month:
                    month = date.month
                    if i - last_label >= 3:
                        text.append(f'<text x="{x}" y="123" fill="#88a4a4">{date:%b}</text>')
                        last_label = i
                color = COLORS[LEVELS[day["contributionLevel"]]]
                text.append(f'<rect x="{x}" y="{y}" width="11" height="11" fill="{color}"/>')
    for day, y in (("Mon", 155), ("Wed", 183), ("Fri", 211)):
        text.append(f'<text x="84" y="{y}" fill="#88a4a4" text-anchor="end">{day}</text>')
    if pending:
        text.extend([
            '<rect x="284" y="160" width="350" height="39" fill="#080f13" stroke="#38615e"/>',
            '<text x="459" y="176" text-anchor="middle" fill="#86f2d5">WAITING FOR FIRST WORKFLOW RUN</text>',
            '<text x="459" y="190" text-anchor="middle" fill="#88a4a4" font-size="10">No sample statistics shown</text>',
        ])
    text.append('<text x="24" y="241" fill="#88a4a4" font-size="11">* Owned, public, non-fork repositories</text>')
    text.append('<text x="731" y="241" fill="#88a4a4" font-size="11">LESS</text>')
    for i, color in enumerate(COLORS):
        text.append(f'<rect x="{767+i*13}" y="231" width="10" height="10" fill="{color}"/>')
    text.append('<text x="837" y="241" fill="#88a4a4" font-size="11">MORE</text>')
    updated = "NOT YET SYNCED" if pending else "UPDATED " + escape(s["updated"]) + " UTC"
    text.extend([
        '<text x="17" y="275" fill="#86f2d5">[ GITHUB ACTIONS / AUTO REFRESH ]</text>',
        f'<text x="883" y="275" fill="#88a4a4" text-anchor="end">{updated}</text>',
        '</g></svg>',
    ])
    return "\n".join(text) + "\n"


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--placeholder", action="store_true", help="Generate the initial, unpopulated panel.")
    parser.add_argument("--output", type=Path, default=OUT)
    args = parser.parse_args()
    if args.placeholder:
        svg = render()
    else:
        token = os.environ.get("GH_TOKEN")
        if not token:
            parser.error("GH_TOKEN is required for a live refresh.")
        svg = render(fetch(os.environ.get("GITHUB_PROFILE", "SharpNetOps"), token))
    args.output.parent.mkdir(parents=True, exist_ok=True)
    # Fetch and fully render first; a failed refresh must not overwrite the old SVG.
    with tempfile.NamedTemporaryFile(mode="w", encoding="utf-8", dir=args.output.parent,
                                     delete=False) as handle:
        handle.write(svg)
        tmp = Path(handle.name)
    tmp.replace(args.output)


if __name__ == "__main__":
    main()
