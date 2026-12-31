"""Draw the language distribution of your public, non-fork repositories as two SVGs."""
import json
import os
import urllib.request
from collections import Counter
from html import escape
from pathlib import Path

USER = os.environ.get("GH_USER", "Ayman-Gu")
TOKEN = os.environ.get("GITHUB_TOKEN")
TOP = 5
# Add names here to hide them, e.g. {"HTML", "Blade"}
EXCLUDE: set[str] = set()

THEMES = {
    "dark": {"bg": "#0B0F14", "line": "#1F2A37", "fg": "#E6EDF3", "mu": "#8492A6",
             "bars": ["#7CFFB2", "#7AA2F7", "#4FB88A", "#56729F", "#8492A6", "#3A4656"]},
    "light": {"bg": "#FBFCFD", "line": "#D5DCE4", "fg": "#0B0F14", "mu": "#566376",
              "bars": ["#087A49", "#2F5FC4", "#4FA880", "#7F9BD6", "#8492A6", "#C3CCD7"]},
}


def api(url):
    headers = {"Accept": "application/vnd.github+json", "User-Agent": USER}
    if TOKEN:
        headers["Authorization"] = f"Bearer {TOKEN}"
    with urllib.request.urlopen(urllib.request.Request(url, headers=headers), timeout=30) as res:
        return json.load(res)


def collect():
    totals, page = Counter(), 1
    while True:
        repos = api(f"https://api.github.com/users/{USER}/repos?per_page=100&page={page}&type=owner")
        for repo in repos:
            # The profile repo is skipped so this script does not count itself.
            if not repo["fork"] and repo["name"].lower() != USER.lower():
                totals.update(api(repo["languages_url"]))
        if len(repos) < 100:
            break
        page += 1
    for name in EXCLUDE:
        totals.pop(name, None)
    return totals


def shares(totals):
    total = sum(totals.values())
    if not total:
        return []
    top = totals.most_common(TOP)
    rows = [(name, size / total) for name, size in top]
    rest = total - sum(size for _, size in top)
    if rest:
        rows.append(("Other", rest / total))
    return rows


def render(rows, c):
    font = "ui-monospace,SFMono-Regular,Menlo,Consolas,monospace"

    def text(x, y, value, fill, size=20, anchor="start"):
        return (f'<text x="{x}" y="{y}" font-family="{font}" font-size="{size}" '
                f'fill="{fill}" text-anchor="{anchor}">{escape(value)}</text>')

    height = 116 + 34 * ((len(rows) + 1) // 2)
    out = [f'<svg xmlns="http://www.w3.org/2000/svg" viewBox="0 0 600 {height}" role="img" '
           f'aria-label="Language distribution across public repositories">',
           f'<rect x=".5" y=".5" width="599" height="{height - 1}" rx="12" fill="{c["bg"]}" stroke="{c["line"]}"/>',
           text(24, 38, "languages · public repos, by bytes", c["mu"], 18)]
    x = 24.0
    for i, (_, share) in enumerate(rows):
        width = share * 552
        out.append(f'<rect x="{x:.1f}" y="56" width="{max(width - 2, 1):.1f}" height="14" fill="{c["bars"][i]}"/>')
        x += width
    for i, (name, share) in enumerate(rows):
        left, y = 24 + 290 * (i % 2), 108 + 34 * (i // 2)
        out.append(f'<rect x="{left}" y="{y - 13}" width="12" height="12" fill="{c["bars"][i]}"/>')
        out.append(text(left + 22, y, name[:14], c["fg"]))
        out.append(text(left + 262, y, f"{share:.1%}", c["mu"], anchor="end"))
    if not rows:
        out.append(text(24, 108, "no public code yet", c["fg"]))
    out.append("</svg>")
    return "\n".join(out)


def main():
    dist = Path("dist")
    dist.mkdir(exist_ok=True)
    rows = shares(collect())
    for name, colors in THEMES.items():
        (dist / f"languages-{name}.svg").write_text(render(rows, colors), encoding="utf-8")


if __name__ == "__main__":
    main()
