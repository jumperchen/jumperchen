#!/usr/bin/env python3
"""Render the LeetCode "solved problems" card from LeetCode's public GraphQL API.

Usage: leetcode_svg.py <leetcode-username> <output.svg>

No login is needed. On any error the script exits non-zero and leaves the
output file untouched, so a failed run never commits an empty card.
"""
import json
import math
import sys
import urllib.request

API = "https://leetcode.com/graphql/"
QUERY = """query($username: String!) {
  allQuestionsCount { difficulty count }
  matchedUser(username: $username) {
    problemsSolvedBeatsStats { difficulty percentage }
    submitStatsGlobal { acSubmissionNum { difficulty count } }
  }
}"""

LEVELS = ("Easy", "Medium", "Hard")
# Per level: colour, background colour, ring radius, row y, x of the "solved/total" text.
STYLE = {
    "Easy":   ("#7BC8A4", "#a5d9c1", 125, 120, 240),
    "Medium": ("#FFC65D", "#ffdb99", 105, 190, 270),
    "Hard":   ("#F16745", "#f5977f", 85, 260, 240),
}
CX, CY = 20, 150          # ring centre
BAR_X, BAR_LEN = 180, 370  # bars run from x=180 to x=550


def fetch(username):
    body = json.dumps({"query": QUERY, "variables": {"username": username}}).encode()
    req = urllib.request.Request(API, data=body, headers={
        "Content-Type": "application/json",
        "Referer": "https://leetcode.com/",
        "User-Agent": "Mozilla/5.0 (leetcode-svg; GitHub Actions)",
    })
    with urllib.request.urlopen(req, timeout=30) as resp:
        data = json.load(resp)
    user = (data.get("data") or {}).get("matchedUser")
    if not user:
        raise SystemExit(f"LeetCode returned no user '{username}': {data.get('errors')}")
    total = {q["difficulty"]: q["count"] for q in data["data"]["allQuestionsCount"]}
    solved = {s["difficulty"]: s["count"] for s in user["submitStatsGlobal"]["acSubmissionNum"]}
    beats = {b["difficulty"]: b["percentage"] for b in user["problemsSolvedBeatsStats"] or []}
    stats = {lv: {"solved": solved.get(lv, 0), "total": total[lv], "beats": beats.get(lv)}
             for lv in LEVELS}
    if not all(stats[lv]["total"] > 0 for lv in LEVELS):
        raise SystemExit(f"Unexpected question totals: {total}")
    return stats


def arc(radius, ratio, colour):
    if ratio <= 0:
        return ""
    angle = 2 * math.pi * min(ratio, 0.9999)  # a full circle cannot be one arc
    x = CX + radius * math.sin(angle)
    y = CY - radius * math.cos(angle)
    large = 1 if angle > math.pi else 0
    return (f'\t<path d="M {CX} {CY - radius} A {radius} {radius} 0 {large} 1 '
            f'{x:.1f} {y:.1f}" stroke="{colour}"/>\n')


def render(stats):
    rings, bars, bars_bg, rows = "", "", "", ""
    for lv in LEVELS:
        colour, bg, radius, y, num_x = STYLE[lv]
        s = stats[lv]
        ratio = s["solved"] / s["total"]
        rings += arc(radius, ratio, colour)
        bars_bg += f'\t<line x1="{BAR_X}" y1="{y}" x2="{BAR_X + BAR_LEN}" y2="{y}" stroke="{bg}" />\n'
        bars += (f'\t\t<line x1="{BAR_X}" y1="{y}" x2="{BAR_X + BAR_LEN * min(ratio, 1):.1f}" '
                 f'y2="{y}" stroke="{colour}" />\n')
        beats = f'Beats {s["beats"]:.1f}%' if s["beats"] is not None else ""
        rows += (f'\t\t<text x="{BAR_X}" y="{y - 20}" fill="{colour}">{lv}</text>\n'
                 f'\t\t<text x="{num_x}" y="{y - 20}"><tspan fill="#404040">{s["solved"]}</tspan>'
                 f'<tspan fill="#ABABA1">/{s["total"]}</tspan></text>\n'
                 f'\t\t<text x="430" y="{y - 20}" fill="#989894">{beats}</text>\n')
    total_solved = sum(stats[lv]["solved"] for lv in LEVELS)

    return f"""<svg viewBox="0 0 650 300" height="200px" width="600px" xmlns="http://www.w3.org/2000/svg">
<style>
.label {{ font: bold 25px sans-serif; -webkit-text-stroke: 1px white; }}
.name {{ font: bold 20px sans-serif; }}
.line, .path {{
	stroke-dasharray: 1000;
	stroke-dashoffset: 1000;
	animation: dash 3.5s ease-in-out forwards;
	animation-iteration-count: infinite;
	animation-direction: alternate-reverse;
}}
.totalSum {{ font: 50px sans-serif; }}
.totalSumLabel {{ font: 20px sans-serif; }}
@keyframes dash {{ to {{ stroke-dashoffset: 0; }} }}
</style>
<g stroke="#E6E2E1" fill="none" stroke-width="2">
	<circle cx="{CX}" cy="{CY}" r="125" />
	<circle cx="{CX}" cy="{CY}" r="105" />
	<circle cx="{CX}" cy="{CY}" r="85" />
</g>
<g fill="none" stroke-width="20">
{bars_bg}</g>
<g fill="none" stroke-width="20" class="line">
{bars}</g>
<g fill="none" stroke-width="20" stroke-linecap="round" class="path">
{rings}</g>
<g class="name">
{rows}</g>
<g text-anchor="middle">
	<text x="{CX}" y="165" fill="#404040" class="totalSum">{total_solved}</text>
	<text x="{CX}" y="200" fill="#8A8883" class="totalSumLabel">Solved</text>
</g>
<g class="label">
	<text x="200" y="50" fill="gray">Leetcode Solved Problems:</text>
</g>
</svg>
"""


def main():
    if len(sys.argv) != 3:
        raise SystemExit(__doc__)
    username, out = sys.argv[1], sys.argv[2]
    if not username.strip():
        raise SystemExit("LeetCode username is empty: set the LEETCODE_USER repository secret")
    svg = render(fetch(username))
    with open(out, "w", encoding="utf-8") as f:
        f.write(svg)
    print(f"Wrote {out}")


if __name__ == "__main__":
    main()
