"""Draws about, project and activity SVGs. `--demo` uses sample data."""
import base64, datetime as dt, json, os, sys, textwrap, urllib.request
from xml.sax.saxutils import escape
from room import USER, rect

REPO_FIELDS = "name description url stargazerCount forkCount primaryLanguage{name}"

def gql(query):
    req = urllib.request.Request("https://api.github.com/graphql", json.dumps({"query": query}).encode(),
                                 {"Authorization": f"Bearer {os.environ['GITHUB_TOKEN']}", "User-Agent": "pixel-room"})
    with urllib.request.urlopen(req, timeout=30) as r:
        body = json.load(r)
    if body.get("errors"):
        raise RuntimeError(body["errors"])
    return body["data"]["user"]

def live():
    u = gql(f'''{{user(login:"{USER}"){{name bio avatarUrl(size:160) followers{{totalCount}}
      pullRequests{{totalCount}} contributionsCollection{{contributionYears}}
      repositories(first:100,ownerAffiliations:OWNER,privacy:PUBLIC,isFork:false,orderBy:{{field:STARGAZERS,direction:DESC}}){{totalCount nodes{{{REPO_FIELDS}}}}}
      pinnedItems(first:2,types:REPOSITORY){{nodes{{... on Repository{{{REPO_FIELDS}}}}}}}}}}}''')
    days, commits, year_total = {}, 0, 0
    this_year = dt.date.today().year
    for y in u["contributionsCollection"]["contributionYears"]:
        c = gql(f'''{{user(login:"{USER}"){{contributionsCollection(from:"{y}-01-01T00:00:00Z",to:"{y}-12-31T23:59:59Z"){{
          totalCommitContributions contributionCalendar{{totalContributions weeks{{contributionDays{{date contributionCount}}}}}}}}}}}}''')["contributionsCollection"]
        commits += c["totalCommitContributions"]
        if y == this_year:
            year_total = c["contributionCalendar"]["totalContributions"]
        for w in c["contributionCalendar"]["weeks"]:
            days.update({d["date"]: d["contributionCount"] for d in w["contributionDays"]})
    with urllib.request.urlopen(u["avatarUrl"], timeout=30) as r:
        avatar = f"data:{r.headers.get_content_type()};base64,{base64.b64encode(r.read()).decode()}"
    repos = u["repositories"]["nodes"]
    pinned = u["pinnedItems"]["nodes"]
    others = [r for r in repos if r["name"] != USER and r["name"] not in {p["name"] for p in pinned}]
    return dict(name=u["name"] or USER, bio=u["bio"] or "", avatar=avatar, followers=u["followers"]["totalCount"],
                repos=u["repositories"]["totalCount"], stars=sum(r["stargazerCount"] for r in repos),
                prs=u["pullRequests"]["totalCount"], commits=commits, year=year_total,
                days=days, projects=(pinned + others)[:2])

def streaks(days):
    today = dt.date.today().isoformat()
    best = run = 0
    for date in sorted(d for d in days if d <= today):
        if days[date]:
            run += 1
        elif date != today:  # an empty today doesn't break the streak yet
            run = 0
        best = max(best, run)
    return run, best

def text(x, y, s, size=14, fill="#c9d1d9", extra=""):
    return f'<text x="{x}" y="{y}" font-size="{size}" fill="{fill}" {extra}>{escape(str(s))}</text>'

def svg(w, h, body):
    return (f'<svg xmlns="http://www.w3.org/2000/svg" viewBox="0 0 {w} {h}" font-family="monospace">'
            + rect(0, 0, w, h, "#0d1117", 'rx="10"') + body + "</svg>")

def heading(s, y=30):
    return text(20, y, f"> {s}", 16, "#3fb950", 'font-weight="bold"')

def about(d):
    body = heading("ABOUT") + text(20, 66, d["name"], 22, "#fff", 'font-weight="bold"')
    for i, line in enumerate(textwrap.wrap(d["bio"], 75)[:2]):
        body += text(20, 92 + i * 20, line)
    body += text(20, 142, f'Dodoma · {d["followers"]} followers · {d["repos"]} repositories · {d["stars"]} stars', 12, "#8b949e")
    body += f'<image href="{d["avatar"]}" x="780" y="35" width="96" height="96"/>' if d["avatar"] else ""
    stats = [(d["commits"], "COMMITS"), (d["prs"], "PULL REQS"), (d["stars"], "STARS"), (f'{streaks(d["days"])[1]}D', "BEST STREAK")]
    for i, (value, label) in enumerate(stats):
        body += text(20 + i * 220, 202, f"{value:,}" if isinstance(value, int) else value, 34, "#fff", 'font-weight="bold"')
        body += text(20 + i * 220, 222, label, 11, "#8b949e")
    return svg(900, 240, body)

def project(p):
    body = rect(0, 0, 444, 160, "none", 'rx="10" stroke="#30363d" stroke-width="2"')
    body += text(20, 34, p["name"][:38], 17, "#fff", 'font-weight="bold"')
    for i, line in enumerate(textwrap.wrap(p["description"] or "No description yet", 48)[:3]):
        body += text(20, 62 + i * 19, line, 13, "#8b949e")
    lang = (p["primaryLanguage"] or {}).get("name", "")
    body += text(20, 140, f'★ {p["stargazerCount"]} · {p["forkCount"]} forks', 13) + text(424, 140, lang, 13, "#3fb950", 'text-anchor="end"')
    return svg(444, 160, body)

def activity(d):
    today = dt.date.today()
    start = today - dt.timedelta(days=(today.weekday() + 1) % 7 + 52 * 7)
    body = heading("ACTIVITY")
    for i in range((today - start).days + 1):
        n = d["days"].get((start + dt.timedelta(i)).isoformat(), 0)
        color = "#161b22" if n == 0 else "#0e4429" if n < 3 else "#006d32" if n < 6 else "#26a641" if n < 10 else "#39d353"
        body += rect(20 + i // 7 * 13, 48 + i % 7 * 13, 10, 10, color, 'rx="2"')
    current, best = streaks(d["days"])
    for i, (label, value) in enumerate([("CURRENT STREAK", f"{current} days"), ("BEST STREAK", f"{best} days"), ("THIS YEAR", f'{d["year"]:,}')]):
        body += text(730, 52 + i * 40, label, 10, "#8b949e") + text(730, 70 + i * 40, value, 17, "#fff", 'font-weight="bold"')
    return svg(900, 160, body)

def demo():
    today = dt.date.today()
    days = {(today - dt.timedelta(i)).isoformat(): (i * 7) % 11 for i in range(365)}
    p = dict(name="sample-project", description="Sample description to show how a project card wraps its text.",
             stargazerCount=3, forkCount=1, primaryLanguage={"name": "Python"})
    return dict(name="Lusajo Kusekwa", bio="Self-taught developer and Linux engineer", avatar="", followers=12,
                repos=20, stars=15, prs=34, commits=1234, year=900, days=days, projects=[p, p])

if __name__ == "__main__":
    d = demo() if "--demo" in sys.argv else live()
    files = {"about.svg": about(d), "activity.svg": activity(d)}
    links = []
    for i, p in enumerate(d["projects"]):
        files[f"project{i + 1}.svg"] = project(p)
        links.append(f'<a href="{p.get("url", "#")}"><img src="./project{i + 1}.svg" width="49%" alt="{escape(p["name"])}"></a>')
    for name, content in files.items():
        with open(name, "w", encoding="utf-8") as f:
            f.write(content)
    readme = f'''<img src="./room.svg" width="100%" alt="My room: live Dodoma weather, latest commits, and a cat">

<sub>The window shows the weather in Dodoma. The monitor scrolls my latest commits, the shelf holds a book for each language I write.</sub><br>
[GitHub](https://github.com/{USER}) · [Website](https://kusekwa.space)

<img src="./about.svg" width="100%" alt="About and stats">

**&gt; PROJECTS**

{" ".join(links)}

<img src="./activity.svg" width="100%" alt="Contribution activity">
'''
    with open("README.md", "w", encoding="utf-8") as f:
        f.write(readme)
