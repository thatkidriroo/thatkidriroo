"""Draws room.svg. Standard library only. `python room.py --demo` uses sample data."""
import json, os, sys, urllib.request
from xml.sax.saxutils import escape

USER, NAME, CITY = "thatkidriroo", "THATKIDRIROO", "Dodoma"
LAT, LON = -6.1722, 35.7395

def get(url):
    headers = {"User-Agent": "pixel-room"}
    token = os.getenv("GITHUB_TOKEN")
    if token and url.startswith("https://api.github.com/"):
        headers["Authorization"] = f"Bearer {token}"
    with urllib.request.urlopen(urllib.request.Request(url, headers=headers), timeout=20) as r:
        return json.load(r)

def live():
    w = get(f"https://api.open-meteo.com/v1/forecast?latitude={LAT}&longitude={LON}&current=weather_code,is_day")["current"]
    api = "https://api.github.com"
    repos = [r for r in get(f"{api}/users/{USER}/repos?sort=pushed&per_page=100") if not r["fork"]]
    commits = []
    for r in repos[:6]:
        try:
            for c in get(f"{api}/repos/{r['full_name']}/commits?author={USER}&per_page=4"):
                commits.append((c["commit"]["author"]["date"], r["name"], c["commit"]["message"].split("\n")[0]))
        except Exception as e:  # empty repos return 409
            print("skip", r["name"], e)
    lines = [f"{n}: {m}" for _, n, m in sorted(commits, reverse=True)[:12]]
    langs = list(dict.fromkeys(r["language"] for r in repos if r["language"]))
    return w["weather_code"], w["is_day"], lines, langs

def rect(x, y, w, h, fill, extra=""):
    return f'<rect x="{x}" y="{y}" width="{w}" height="{h}" fill="{fill}" {extra}/>'

FONT = {  # 5x5 pixel letters; add more if you change NAME
    "A": "01110 10001 11111 10001 10001",
    "D": "11110 10001 10001 10001 11110",
    "H": "10001 10001 11111 10001 10001",
    "I": "11111 00100 00100 00100 11111",
    "J": "00111 00010 00010 10010 01100",
    "K": "10001 10010 11100 10010 10001",
    "L": "10000 10000 10000 10000 11111",
    "O": "01110 10001 10001 10001 01110",
    "R": "11110 10001 11110 10010 10001",
    "S": "01111 10000 01110 00001 11110",
    "T": "11111 00100 00100 00100 00100",
    "U": "10001 10001 10001 10001 01110",
}

def sign(cx, y, px=6):
    width = len(NAME) * 6 * px - px
    x0 = cx - width // 2
    out = [rect(x0 - 14, y - 10, width + 28, 5 * px + 20, "#f1e6d0")]
    for i, ch in enumerate(NAME):
        for row, bits in enumerate(FONT[ch].split()):
            out += [rect(x0 + (i * 6 + col) * px, y + row * px, px, px, "#2a2130")
                    for col, b in enumerate(bits) if b == "1"]
    return "".join(out)

def window(code, day):
    rain = code >= 51 and not 71 <= code <= 77
    cloudy = code >= 2
    sky = ("#8fa3b8" if cloudy else "#78c0fa") if day else "#0b1838"
    out = [rect(52, 62, 196, 176, "#111018"), rect(60, 70, 180, 160, sky)]
    if day and code < 3:
        out.append(rect(182, 92, 32, 32, "#f9d448"))
    if not day:
        out += [rect(188, 94, 8, 32, "#f4eecb"), rect(196, 118, 20, 8, "#f4eecb")]
        if not cloudy:
            out += [rect(x, y, 4, 4, "#fff", 'class="twinkle"') for x, y in [(80, 90), (130, 120), (100, 190), (210, 180)]]
    if cloudy or code == 1:
        cloud = rect(76, 108, 52, 14, "#fff") + rect(88, 96, 26, 12, "#fff") + rect(150, 160, 44, 12, "#fff")
        out.append(f'<g class="drift">{cloud}</g>')
    if rain:
        for i in range(18):
            out.append(rect(66 + (i * 47) % 168, 70, 2, 10, "#cfe6ff",
                            f'class="rain" style="animation-delay:-{(i * 7) % 10 / 10}s"'))
    out += [rect(146, 70, 8, 160, "#111018"), rect(60, 146, 180, 8, "#111018"), rect(44, 238, 212, 12, "#6b4630")]
    return "".join(out)

def monitor(lines):
    lines = lines or ["no public commits yet"]
    text = "".join(
        f'<text x="318" y="{150 + i * 18}">{escape(s[:36])}</text>'
        for i, s in enumerate(lines * 2))  # doubled for a seamless loop
    dist = len(lines) * 18
    return (rect(304, 122, 292, 168, "#4a4f63") + rect(312, 130, 276, 152, "#0c1a26") +
            '<clipPath id="screen"><rect x="312" y="132" width="276" height="148"/></clipPath>'
            f'<style>.scroll{{animation:scroll {len(lines) * 2}s linear infinite}}'
            f'@keyframes scroll{{to{{transform:translateY(-{dist}px)}}}}</style>'
            f'<g clip-path="url(#screen)"><g class="scroll" fill="#8ff0a4" font-size="12">{text}</g></g>' +
            rect(440, 290, 20, 22, "#2b303d") + rect(410, 308, 80, 8, "#2b303d"))

def shelf(langs):
    colors = ["#e5534b", "#f2c744", "#4c9be8", "#57ab5a", "#b083f0", "#e8883a"]
    out = [rect(650, 176, 200, 10, "#6b4630")]
    for i, lang in enumerate(langs[:8]):
        x = 660 + i * 23
        out.append(f'<g><title>{escape(lang)}</title>{rect(x, 108, 19, 68, colors[i % len(colors)])}'
                   f'<text transform="translate({x + 13} 170) rotate(-90)" font-size="10" fill="#111">{escape(lang[:10])}</text></g>')
    return "".join(out)

def extras():
    plant = rect(132, 318, 44, 42, "#b5563c") + rect(150, 272, 8, 46, "#2ea043") + \
            rect(128, 286, 22, 10, "#2ea043") + rect(158, 270, 22, 10, "#2ea043")
    cat = ('<g class="breathe">' + rect(700, 334, 66, 26, "#e3a458") + rect(752, 318, 30, 28, "#e3a458") +
           rect(752, 310, 8, 8, "#c4843c") + rect(774, 310, 8, 8, "#c4843c") +
           rect(758, 330, 8, 3, "#2a2130") + rect(772, 330, 8, 3, "#2a2130") + '</g>' +
           rect(674, 348, 30, 10, "#c4843c") +
           '<text class="zzz" x="792" y="304" font-size="22" fill="#9aa0b5">z</text>')
    return plant + cat

def build(code, day, lines, langs):
    css = (".twinkle{animation:blink 2s steps(2) infinite}@keyframes blink{50%{opacity:.2}}"
           ".drift{animation:drift 8s ease-in-out infinite alternate}@keyframes drift{to{transform:translateX(24px)}}"
           ".rain{animation:rain 1s linear infinite}@keyframes rain{to{transform:translateY(150px)}}"
           ".breathe{animation:breathe 3s steps(3) infinite}@keyframes breathe{50%{transform:translateY(2px)}}"
           ".zzz{animation:zzz 3s linear infinite}@keyframes zzz{to{transform:translateY(-30px);opacity:0}}")
    return ('<svg xmlns="http://www.w3.org/2000/svg" viewBox="0 0 900 420" font-family="monospace" shape-rendering="crispEdges">'
            f'<title>{NAME}\'s room, weather in {CITY}</title><style>{css}</style>'
            + rect(0, 0, 900, 360, "#1c2030") + rect(0, 360, 900, 60, "#3a2a24") + rect(0, 360, 900, 6, "#6b4630")
            + window(code, day) + sign(450, 52) + monitor(lines) + shelf(langs)
            + rect(270, 314, 360, 14, "#6b4630") + rect(290, 328, 12, 32, "#4d3222") + rect(598, 328, 12, 32, "#4d3222")
            + extras() + "</svg>")

if __name__ == "__main__":
    demo = (61, 0, [f"demo-repo: sample commit {i}" for i in range(1, 9)], ["Python", "TypeScript", "Shell"])
    with open("room.svg", "w", encoding="utf-8") as f:
        f.write(build(*(demo if "--demo" in sys.argv else live())))
