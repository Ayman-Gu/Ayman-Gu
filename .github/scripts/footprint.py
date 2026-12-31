"""Draw weekly contributions and language shares (black, white, orange) into dist/."""
import json
import os
import urllib.request
from collections import Counter
from html import escape
from pathlib import Path

K, W, O = "#0A0A0A", "#FFFFFF", "#FF5F00"
FONT = "Impact,'Arial Narrow',Helvetica,sans-serif"
QUERY = """query($u:String!){user(login:$u){
 contributionsCollection{contributionCalendar{totalContributions weeks{contributionDays{contributionCount}}}}
 repositories(first:100,ownerAffiliations:OWNER,isFork:false,privacy:PUBLIC){
  nodes{name languages(first:20){edges{size node{name}}}}}}}"""


def fetch(user):
    req = urllib.request.Request(
        "https://api.github.com/graphql",
        data=json.dumps({"query": QUERY, "variables": {"u": user}}).encode(),
        headers={"Authorization": f"Bearer {os.environ['GITHUB_TOKEN']}", "User-Agent": user},
    )
    with urllib.request.urlopen(req, timeout=30) as res:
        body = json.load(res)
    if body.get("errors"):
        raise SystemExit(body["errors"])
    return body["data"]["user"]


def parse(data, user):
    cal = data["contributionsCollection"]["contributionCalendar"]
    weeks = [sum(d["contributionCount"] for d in w["contributionDays"]) for w in cal["weeks"]]
    langs = Counter()
    for repo in data["repositories"]["nodes"]:
        if repo["name"].lower() != user.lower():
            for edge in repo["languages"]["edges"]:
                langs[edge["node"]["name"]] += edge["size"]
    total = sum(langs.values())
    shares = [(n, s / total) for n, s in langs.most_common(4)] if total else []
    return cal["totalContributions"], weeks, shares


def text(x, y, value, size, fill, anchor="start"):
    return (f'<text x="{x}" y="{y}" font-family="{FONT}" font-size="{size}" letter-spacing="1" '
            f'fill="{fill}" text-anchor="{anchor}">{escape(str(value))}</text>')


def render(total, weeks, shares, mobile):
    width, pad = (600, 32) if mobile else (1200, 48)
    base, tall = 330, 180
    peak = max(weeks, default=0) or 1
    step = (width - 2 * pad) / max(len(weeks), 1)
    height = 390 + 56 * len(shares)
    out = [f'<svg xmlns="http://www.w3.org/2000/svg" viewBox="0 0 {width} {height}" role="img" '
           f'aria-label="{total} contributions in the last year">',
           f'<rect width="{width}" height="{height}" fill="{K}"/>',
           text(pad, 100, f"{total:,}", 92, O),
           text(width - pad, 100, "CONTRIBUTIONS / 52 WEEKS", 22 if mobile else 28, W, "end")]
    for i, count in enumerate(weeks):
        bar = max(tall * count / peak, 4)
        fill = O if count == max(weeks) and count else W
        out.append(f'<rect x="{pad + i * step:.1f}" y="{base - bar:.1f}" width="{step * .68:.1f}" '
                   f'height="{bar:.1f}" fill="{fill}"/>')
    out.append(f'<rect x="{pad}" y="{base + 6}" width="{width - 2 * pad}" height="3" fill="{O}"/>')
    for i, (name, share) in enumerate(shares):
        y = 390 + 56 * i
        start = pad + 210
        room = width - pad - start - 100
        out.append(text(pad, y + 24, name.upper()[:14], 26, W))
        out.append(f'<rect x="{start}" y="{y}" width="{max(room * share, 4):.1f}" height="28" fill="{O}"/>')
        out.append(text(width - pad, y + 24, f"{share:.0%}", 28, W, "end"))
    out.append("</svg>")
    return "".join(out)


def main():
    user = os.environ.get("GH_USER", "Ayman-Gu")
    values = parse(fetch(user), user)
    dist = Path("dist")
    dist.mkdir(exist_ok=True)
    (dist / "footprint.svg").write_text(render(*values, False), encoding="utf-8")
    (dist / "footprint-m.svg").write_text(render(*values, True), encoding="utf-8")


if __name__ == "__main__":
    main()
