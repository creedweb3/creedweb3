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
ROLE = "Web developer in London."
LINE = "Computer Science graduate. Fast front-ends, GPU video and Shopify themes."
PROJECTS = [  # repo, title, description, links shown under the name: [(label, url), ...]
    ("anime4nerd", "anime4nerd", "Real-time GPU upscaling for any web video, in WebGL2. 1,000+ users, rated 5.0/5.",
     [("Website", "https://anime4nerd.com"), ("Chrome", "https://anime4nerd.com/chrome"), ("Firefox", "https://anime4nerd.com/firefox")]),
    ("TheCartRoom", "The Cart Room", "Responsive Shopify theme. Live demo at thecartroom.com, tested at 7 screen sizes.",
     [("Live store", "https://thecartroom.com")]),
    ("dotfiles", "dotfiles", "Hyprland + Quickshell rice for Arch. Every colour comes from the wallpaper.", []),
]
STACK = [("React", "Frontend"), ("Node.js", "Runtime"), ("Express", "Server"), ("MongoDB", "Database"), ("TypeScript", "Language"),
         ("JavaScript", "Language"), ("HTML5", "Markup"), ("CSS3", "Styling"), ("Python", "Scripting"), ("Supabase", "Backend"),
         ("Java", "Language"), ("PostgreSQL", "Database"), ("GraphQL", "API"), ("Shopify", "E-commerce"), ("Cloudflare", "Hosting"),
         ("Git", "Version control"), ("Playwright", "Testing"), ("WebGL", "Graphics"), ("Claude", "AI"), ("Arch Linux", "OS")]
LINKS = [  # file, label, value, url
    ("l-discord", "Discord", "web3.creed", "https://discord.com/"),
    ("l-site", "Website", "heydeep.dev", "https://heydeep.dev/"),
    ("l-linkedin", "LinkedIn", "heydeep-dev", "https://www.linkedin.com/in/heydeep-dev/"),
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


# Helvetica Bold advance widths (per 1000 em), close to what GitHub's viewers render the SVG text in
_CW = dict(zip("abcdefghijklmnopqrstuvwxyz", [556, 611, 556, 611, 556, 333, 611, 611, 278, 278, 556, 278, 889,
                                              611, 611, 611, 611, 389, 556, 333, 611, 556, 778, 556, 556, 500]))
_CW.update({" ": 278, ".": 278, "-": 333, "↗": 800, "W": 944, "M": 833, "I": 278, "J": 556})


def text_w(label):
    """Width of a link label (with its arrow) at 12.5px."""
    return round(sum(_CW.get(c, 722 if c.isupper() else 556) for c in f"{label} ↗") * 12.5 / 1000)


def link_widths(links):
    """Widths of the pieces of the link row: each piece is its label, then a dot before the next one.
    They add up to W, so the pieces sit on one line at any page width."""
    ws = [(84 if j == 0 else 0) + text_w(label) + 24 for j, (label, _) in enumerate(links)]
    ws[-1] = W - sum(ws[:-1])  # the last piece takes the rest of the row
    return ws


def project_parts(t, i, title, desc, stars, links):
    """The same card cut into strips: the name and description link to the repo, each link under the name to its own page."""
    star = T(852, 32, f"★ {stars}", 13, t["red"], 700, "end") if stars else ""
    top = svg(W, 40, T(48, 32, f"0{i}", 12, t["red"], 700) + T(84, 32, title, 22, t["k"], 700, ls=-.5) + star)
    pieces = []
    for j, ((label, _), w) in enumerate(zip(links, link_widths(links))):
        x = 84 if j == 0 else 0
        dot = T(x + text_w(label) + 8, 12, "•", 12.5, t["mu"], 600) if j < len(links) - 1 else ""
        pieces.append(svg(w, 20, T(x, 12, f"{label} ↗", 12.5, t["red"], 600) + dot))
    bot = svg(W, 32, T(84, 14, desc, 12.5, t["mu"]) + f'<line x1="48" y1="31" x2="852" y2="31" stroke="{t["g"]}"/>')
    return top, pieces, bot


def stack(t):
    out = []
    for i, (s, role) in enumerate(STACK):
        x, y = 48 + i % 4 * 208, i // 4 * 64  # four to a row, so long names never crowd the next logo
        # 30px logo in the text colour, name beside it, role underneath
        out += [f'<path transform="translate({x} {12 + y}) scale(1.25)" d="{ICONS[s]}" fill="{t["k"]}"/>',
                T(x + 42, 30 + y, s, 18, t["k"], 700), T(x + 42, 48 + y, role.upper(), 9.5, t["mu"], 600, ls=1.5)]
    return svg(W, 68 + (len(STACK) - 1) // 4 * 64, "".join(out))


def activity_head(t, d):
    b = [f'<rect x="48" y="22" width="16" height="16" fill="{t["red"]}"/>', T(48, 76, "Activity.", 40, t["k"], 800, ls=-2),
         T(852, 44, "LAST 12 MONTHS", 11, t["red"], 700, "end", 2),
         T(852, 66, "  ·  ".join(f"{n} {p:.1f}" for n, p in d["langs"]), 12, t["mu"], 500, "end")]
    return svg(W, 92, "".join(b))


def activity_stats(t, d):
    # The grid itself is the snake (assets/<mode>/snake.svg), drawn by Platane/snk in the daily Action
    b = [f'<line x1="48" y1="8" x2="852" y2="8" stroke="{t["g"]}"/>']
    stats = [(f"{d['total']:,}", "Contributions"), (d["best"], "Best streak"), (d["cur"], "Streak now"), (d["active"], "Active days"), (d["maxd"], "Most in a day")]
    col = (852 - 48) / len(stats)  # equal columns across the full width, each stat centred in its own
    for i, (n, label) in enumerate(stats):
        x = round(48 + col * (i + 0.5), 1)
        b += [T(x, 52, n, 24, t["k"], 800, "middle", ls=-1), T(x, 68, label, 11, t["mu"], 500, "middle")]
    b.append(f'<line x1="48" y1="96" x2="852" y2="96" stroke="{t["g"]}"/>')  # bottom rule: stats sit midway between the two lines
    return svg(W, 104, "".join(b))


def footer(t):
    year = datetime.date.today().year
    # its top rule is drawn by activity_stats, so the stats band stays centred
    return svg(W, 28, T(48, 16, "Peekaboo. The snake eats my commits daily.", 11, t["mu"])
               + T(852, 16, f"{USER} · {year}", 11, t["mu"], a="end"))


def ver(mode, f):
    """?v=<content hash>: a changed image gets a new address, so GitHub and browsers never show a stale cached copy."""
    import hashlib
    p = os.path.join(HERE, "assets", mode, f"{f}.svg")
    return "?v=" + hashlib.sha1(open(p, "rb").read()).hexdigest()[:8] if os.path.exists(p) else ""


def pic(f, alt, extra='width="100%"'):
    return (f'<picture><source media="(prefers-color-scheme: dark)" srcset="assets/dark/{f}.svg{ver("dark", f)}">'
            f'<img src="assets/light/{f}.svg{ver("light", f)}" {extra} alt="{esc(alt)}"></picture>')


def main():
    d = summarise(fetch())
    for mode, t in THEMES.items():
        out = os.path.join(HERE, "assets", mode)
        os.makedirs(out, exist_ok=True)
        files = {"header": header(t), "work": section(t, "SELECTED WORK"), "stack-h": section(t, "STACK"), "stack": stack(t),
                 "activity": activity_head(t, d), "activity-stats": activity_stats(t, d), "footer": footer(t)}
        for i, (f, label, value, _) in enumerate(LINKS):
            files[f] = link(t, label, value, i == 0)
        for i, (repo, title, desc, links) in enumerate(PROJECTS, 1):
            st = d["stars"].get(repo, 0)
            if links:
                files[f"p{i}"], pieces, files[f"p{i}-desc"] = project_parts(t, i, title, desc, st, links)
                for j, piece in enumerate(pieces, 1):
                    files[f"p{i}-link{j}"] = piece
            else:
                files[f"p{i}"] = project(t, i, title, desc, st)
        for name, s in files.items():
            with open(os.path.join(out, f"{name}.svg"), "w") as fh:
                fh.write(s)
    links = "".join((f'<a href="{u}">' if u else "") + pic(f, f"{l}: {v}", 'height="46"') + ("</a>" if u else "") for f, l, v, u in LINKS)
    def card(i, repo, title, desc, links):
        gh = f"https://github.com/{USER}/{repo}"
        if links:
            # no whitespace between the pieces, or GitHub would put a gap (or a line break) between them
            row = "".join(f'<a href="{url}">{pic(f"p{i}-link{j}", label, f'width="{w / W * 100:.3f}%"')}</a>'
                          for j, ((label, url), w) in enumerate(zip(links, link_widths(links)), 1))
            return f'<a href="{gh}">{pic(f"p{i}", title)}</a>\n{row}\n<a href="{gh}">{pic(f"p{i}-desc", desc)}</a>'
        return f'<a href="{gh}">{pic(f"p{i}", f"{title}: {desc}")}</a>'
    work = "\n".join(card(i, *p) for i, p in enumerate(PROJECTS, 1))
    readme = f"""{pic("header", f"Creed. {ROLE} {LINE}")}

<p>
{links}
</p>

{pic("work", "Selected work")}
{work}

{pic("stack-h", "Stack")}
{pic("stack", "Stack: " + ", ".join(n for n, _ in STACK))}

{pic("activity", "Activity, last 12 months")}
{pic("snake", "A snake eating the contribution grid")}
{pic("activity-stats", f"{d['total']:,} contributions in the last 12 months, best streak {d['best']} days")}

{pic("footer", "Peekaboo. The snake eats my commits daily.")}
"""
    with open(os.path.join(HERE, "README.md"), "w") as fh:
        fh.write(readme)
    print(f"built: {d['total']} contributions, streak {d['cur']}/{d['best']}, langs {[(n, round(p, 1)) for n, p in d['langs']]}")


def fit_snake():
    """Re-frame Platane/snk's output so its grid lines up with the page's 48px margins (run after the snake step)."""
    import re
    for mode in THEMES:
        p = os.path.join(HERE, "assets", mode, "snake.svg")
        if not os.path.exists(p):
            continue
        svg_ = open(p).read()
        m = re.search(r'viewBox="(-?[\d.]+) (-?[\d.]+) ([\d.]+) ([\d.]+)" width="[\d.]+" height="[\d.]+"', svg_)
        if not m or m.group(1) != "-16":
            continue  # already fitted, or an unknown layout
        y, w, h = float(m.group(2)), float(m.group(3)), float(m.group(4))
        grid = w - 36  # snk cells run from x=2 to x=w-34
        k = grid / 804
        vw = W * k
        svg_ = svg_.replace(m.group(0), f'viewBox="{2 - 48 * k:.1f} {y:g} {vw:.1f} {h:g}" width="{W}" height="{h * W / vw:.0f}"', 1)
        open(p, "w").write(svg_)


if __name__ == "__main__":
    fit_snake() if "--fit-snake" in sys.argv else main()
