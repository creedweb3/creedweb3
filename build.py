#!/usr/bin/env python3
"""Draws the Swiss minimal profile (light + dark SVGs) and README.md from live GitHub data.

Run:  GH_TOKEN=... python3 build.py
The daily GitHub Action runs this and commits whatever changed.
"""
import datetime
import json
import os
import urllib.request
from xml.sax.saxutils import escape as esc

import sys
sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
from icons import ICONS  # noqa: E402

USER = "creedweb3"
HERE = os.path.dirname(os.path.abspath(__file__))
W = 900
SANS = "Inter,'Helvetica Neue',Helvetica,Arial,sans-serif"

# Content that does not come from the API
NAME = "Creed."
ROLE = "Web developer. Linux tinkerer."
LINE = "Building for the web, fixing what Linux is missing."
PROJECTS = [  # repo, title, description
    ("anime4nerd", "anime4nerd", "Real-time 2x Anime4K upscaling for any web video, in WebGL2."),
    ("dotfiles", "dotfiles", "Hyprland + Quickshell rice for Arch. Every colour comes from the wallpaper."),
    ("openTHX", "openTHX", "Exact THX Spatial sound without Razer's own software stack."),
]
STACK = [("React", "Frontend"), ("Node.js", "Runtime"), ("Express", "Server"), ("MongoDB", "Database"), ("TypeScript", "Language")]
LINKS = [  # file, label, value, url (LinkedIn is a placeholder until the profile exists)
    ("l-discord", "Discord", "web3.creed", "https://discord.com/"),
    ("l-site", "Website", "anime4nerd", f"https://github.com/{USER}/anime4nerd"),
    ("l-linkedin", "LinkedIn", "sudo rebuild", "https://www.linkedin.com/"),
]

# Transparent backgrounds, so each version sits on GitHub's own page colour
THEMES = {
    "light": dict(k="#111111", red="#e4002b", mu="#666666", g="#d9d9d9", lv=["#f0f0f0", "#ffc9d1", "#ff8095", "#f0294a", "#a8001c"]),
    "dark": dict(k="#f2f2f2", red="#ff3b4e", mu="#9a9a9a", g="#30363d", lv=["#1c2027", "#4a0f18", "#8a1428", "#d81f3f", "#ff6b80"]),
}

QUERY = """query($login:String!){user(login:$login){
  contributionsCollection{contributionCalendar{totalContributions weeks{contributionDays{date contributionCount}}}}
  repositories(first:100,ownerAffiliations:OWNER,isFork:false,privacy:PUBLIC){nodes{name stargazerCount
    languages(first:10,orderBy:{field:SIZE,direction:DESC}){edges{size node{name}}}}}}}"""


def fetch():
    token = os.environ.get("GH_TOKEN") or os.environ.get("GITHUB_TOKEN")
    if not token:
        raise SystemExit("Set GH_TOKEN (or GITHUB_TOKEN) to a GitHub token.")
    req = urllib.request.Request("https://api.github.com/graphql", method="POST",
                                 data=json.dumps({"query": QUERY, "variables": {"login": USER}}).encode(),
                                 headers={"Authorization": f"bearer {token}", "Content-Type": "application/json"})
    with urllib.request.urlopen(req, timeout=30) as r:
        data = json.load(r)
    if "errors" in data:
        raise SystemExit(f"GitHub API error: {data['errors']}")
    return data["data"]["user"]


def summarise(user):
    cal = user["contributionsCollection"]["contributionCalendar"]
    weeks = cal["weeks"]
    counts = [d["contributionCount"] for w in weeks for d in w["contributionDays"]]
    best = run = 0
    for v in counts:
        run = run + 1 if v else 0
        best = max(best, run)
    cur, i = 0, len(counts) - 1
    if counts and counts[i] == 0:  # today not counted yet does not break the streak
        i -= 1
    while i >= 0 and counts[i]:
        cur += 1
        i -= 1
    sizes, stars = {}, {}
    for r in user["repositories"]["nodes"]:
        stars[r["name"]] = r["stargazerCount"]
        for e in r["languages"]["edges"]:
            sizes[e["node"]["name"]] = sizes.get(e["node"]["name"], 0) + e["size"]
    total = sum(sizes.values()) or 1
    langs = sorted(((n, s * 100 / total) for n, s in sizes.items()), key=lambda x: -x[1])[:3]
    return dict(weeks=weeks, total=cal["totalContributions"], best=best, cur=cur, active=sum(1 for v in counts if v),
                maxd=max(counts or [0]), langs=langs, stars=stars)


def T(x, y, s, sz, fill, w=400, a="start", ls=0):
    return (f'<text x="{x}" y="{y}" font-family="{SANS}" font-size="{sz}" font-weight="{w}" fill="{fill}" '
            f'text-anchor="{a}" letter-spacing="{ls}">{esc(str(s))}</text>')


def svg(w, h, body, css=""):
    return (f'<svg xmlns="http://www.w3.org/2000/svg" width="{w}" height="{h}" viewBox="0 0 {w} {h}">'
            f'<style>{css}</style>{body}</svg>\n')


def header(t):
    return svg(W, 228, f'<rect x="48" y="36" width="24" height="24" fill="{t["red"]}"/>' + T(46, 148, NAME, 96, t["k"], 800, ls=-4)
               + T(50, 184, ROLE, 20, t["k"], 500) + T(50, 210, LINE, 14, t["mu"]))


def link(t, label, value, first):
    x = 48 if first else 0  # the first link lines up with the page margin
    return svg(x + max(150, len(value) * 10 + 30), 46, T(x, 14, label.upper(), 10, t["mu"], 600, ls=1.5) + T(x, 37, value, 16, t["k"], 700))


def section(t, label):
    return svg(W, 44, T(48, 24, label, 11, t["red"], 700, ls=2) + f'<line x1="48" y1="36" x2="852" y2="36" stroke="{t["g"]}"/>')


def project(t, i, title, desc, stars):
    star = T(852, 32, f"★ {stars}", 13, t["red"], 700, "end") if stars else ""
    return svg(W, 72, T(48, 32, f"0{i}", 12, t["red"], 700) + T(84, 32, title, 22, t["k"], 700, ls=-.5) + star
               + T(84, 54, desc, 12.5, t["mu"]) + f'<line x1="48" y1="71" x2="852" y2="71" stroke="{t["g"]}"/>')


def stack(t):
    out = []
    for i, (s, role) in enumerate(STACK):
        x = 48 + i * 162
        # 30px logo in the text colour, name beside it, role underneath
        out += [f'<path transform="translate({x} 12) scale(1.25)" d="{ICONS[s]}" fill="{t["k"]}"/>',
                T(x + 42, 30, s, 18, t["k"], 700), T(x + 42, 48, role.upper(), 9.5, t["mu"], 600, ls=1.5)]
    return svg(W, 68, "".join(out))


def activity(t, d):
    h = 270
    b = [f'<rect x="48" y="22" width="16" height="16" fill="{t["red"]}"/>', T(48, 76, "Activity.", 40, t["k"], 800, ls=-2),
         T(852, 44, "LAST 12 MONTHS", 11, t["red"], 700, "end", 2),
         T(852, 66, "  ·  ".join(f"{n} {p:.1f}" for n, p in d["langs"]), 12, t["mu"], 500, "end")]
    weeks, x0, y0, w, gap = d["weeks"], 48, 92, 804, 3
    step = (w + gap) / len(weeks)
    cs = step - gap
    for wi, wk in enumerate(weeks):
        for dd in wk["contributionDays"]:
            wd = (datetime.date.fromisoformat(dd["date"]).weekday() + 1) % 7
            v = dd["contributionCount"]
            lv = 0 if v == 0 else 1 if v < 4 else 2 if v < 10 else 3 if v < 25 else 4
            b.append(f'<rect x="{x0 + wi*step:.2f}" y="{y0 + wd*step:.2f}" width="{cs:.2f}" height="{cs:.2f}" fill="{t["lv"][lv]}" '
                     f'class="c" style="animation-delay:{wi*.012:.2f}s"/>')
    hh = 7 * step - gap
    b.append(f'<line x1="48" y1="{y0+hh+14:.1f}" x2="852" y2="{y0+hh+14:.1f}" stroke="{t["g"]}"/>')
    stats = [(f"{d['total']:,}", "Contributions"), (d["best"], "Best streak"), (d["cur"], "Streak now"), (d["active"], "Active days"), (d["maxd"], "Most in a day")]
    for i, (n, label) in enumerate(stats):
        x = 48 + i * 162
        b += [T(x, round(y0 + hh + 44, 1), n, 24, t["k"], 800, ls=-1), T(x, round(y0 + hh + 60, 1), label, 11, t["mu"], 500)]
    css = ".c{opacity:0;animation:c .35s ease forwards}@keyframes c{to{opacity:1}}@media (prefers-reduced-motion:reduce){.c{animation:none;opacity:1}}"
    return svg(W, h, "".join(b), css)


def footer(t):
    year = datetime.date.today().year
    return svg(W, 44, f'<line x1="48" y1="8" x2="852" y2="8" stroke="{t["g"]}"/>' + T(48, 32, "Activity redrawn daily by a GitHub Action", 11, t["mu"])
               + T(852, 32, f"{USER} · {year}", 11, t["mu"], a="end"))


def pic(f, alt, extra='width="100%"'):
    return (f'<picture><source media="(prefers-color-scheme: dark)" srcset="assets/dark/{f}.svg">'
            f'<img src="assets/light/{f}.svg" {extra} alt="{esc(alt)}"></picture>')


def main():
    d = summarise(fetch())
    for mode, t in THEMES.items():
        out = os.path.join(HERE, "assets", mode)
        os.makedirs(out, exist_ok=True)
        files = {"header": header(t), "work": section(t, "SELECTED WORK"), "stack-h": section(t, "STACK"), "stack": stack(t),
                 "activity": activity(t, d), "footer": footer(t)}
        for i, (f, label, value, _) in enumerate(LINKS):
            files[f] = link(t, label, value, i == 0)
        for i, (repo, title, desc) in enumerate(PROJECTS, 1):
            files[f"p{i}"] = project(t, i, title, desc, d["stars"].get(repo, 0))
        for name, s in files.items():
            with open(os.path.join(out, f"{name}.svg"), "w") as fh:
                fh.write(s)
    links = "".join(f'<a href="{u}">{pic(f, f"{l}: {v}", "height=\"46\"")}</a>' for f, l, v, u in LINKS)
    work = "\n".join(f'<a href="https://github.com/{USER}/{repo}">{pic(f"p{i}", f"{title}: {desc}")}</a>'
                     for i, (repo, title, desc) in enumerate(PROJECTS, 1))
    readme = f"""{pic("header", f"Creed. {ROLE} {LINE}")}

<p>
{links}
</p>

{pic("work", "Selected work")}
{work}

{pic("stack-h", "Stack")}
{pic("stack", "Stack: " + ", ".join(n for n, _ in STACK))}

{pic("activity", f"Activity: {d['total']:,} contributions in the last 12 months, best streak {d['best']} days")}

{pic("footer", "Activity redrawn daily by a GitHub Action")}
"""
    with open(os.path.join(HERE, "README.md"), "w") as fh:
        fh.write(readme)
    print(f"built: {d['total']} contributions, streak {d['cur']}/{d['best']}, langs {[(n, round(p, 1)) for n, p in d['langs']]}")


if __name__ == "__main__":
    main()
