"""Rebuild the contribution table and charts from GitHub's search API."""
import collections, html, json, math, os, re, urllib.parse, urllib.request

USER = "YASHcode-IIITV"
# Display names; any new repo falls back to its GitHub name.
NAMES = {
    "KanishJebaMathewM/Truxify": "Truxify",
    "SandeepVashishtha/Eventra": "Eventra",
    "ArpitaVerma16/Voice-Driven-Virtual-Customer-Success-Manager": "Voice-Driven Virtual Customer Success Manager",
    "piyushdotcomm/Editron": "Editron",
    "dhairyagothi/100_days_100_web_project": "100 Days 100 Web Projects",
    "Karanjot786/TermUI": "TermUI",
    "sudip-mondal-2002/Amplitron": "Amplitron",
    "nisshchayarathi/gitverse-nextjs": "GitVerse",
    "google/adk-python": "Google ADK",
    "fossasia/visdom-dev": "FOSSASIA visdom-dev",
    "JiyaBatra/CODEVIBE-": "CodeVibe",
}
COLORS = ["#7aa2f7", "#bb9af7", "#7dcfff", "#9ece6a", "#e0af68", "#f7768e", "#565f89"]

def search(query):
    items, page = [], 1
    while True:
        url = "https://api.github.com/search/issues?" + urllib.parse.urlencode(
            {"q": query, "per_page": 100, "page": page})
        req = urllib.request.Request(url, headers={"Accept": "application/vnd.github+json"})
        if os.getenv("GITHUB_TOKEN"):
            req.add_header("Authorization", "Bearer " + os.environ["GITHUB_TOKEN"])
        with urllib.request.urlopen(req, timeout=30) as res:
            data = json.load(res)
        if data["incomplete_results"]:
            raise SystemExit("Incomplete results, keeping the old files")
        items += data["items"]
        if not data["items"] or len(items) >= data["total_count"]:
            return items
        page += 1

def repo_of(item):
    return item["repository_url"].split("/repos/")[1]

def name_of(repo):
    return NAMES.get(repo, repo.split("/")[1])

def svg(width, height, title, body):
    return (f'<svg xmlns="http://www.w3.org/2000/svg" width="{width}" height="{height}" '
            f'viewBox="0 0 {width} {height}" font-family="Segoe UI,Ubuntu,sans-serif" font-size="13">'
            f'<rect width="{width}" height="{height}" rx="8" fill="#1a1b27"/>'
            f'<text x="20" y="30" font-size="16" font-weight="600" fill="#70a5fd">{title}</text>{body}</svg>\n')

def label(text, limit=30):
    return html.escape(text if len(text) <= limit else text[:limit - 1] + "…")

def pie(ranked, total):
    slices = [(name_of(r), c) for r, c in ranked[:6]]
    if len(ranked) > 6:
        slices.append(("Others", sum(c for _, c in ranked[6:])))
    body, offset = "", 0
    for i, (name, count) in enumerate(slices):
        share = 100 * count / total
        ring = 2 * math.pi * 70
        arc = ring * count / total
        body += (f'<circle cx="170" cy="145" r="70" fill="none" stroke="{COLORS[i]}" stroke-width="46" '
                 f'stroke-dasharray="{arc:.2f} {ring - arc:.2f}" stroke-dashoffset="{-offset:.2f}" '
                 f'transform="rotate(-90 170 145)"/>')
        y = 270 + i * 22
        body += (f'<rect x="20" y="{y - 10}" width="11" height="11" rx="2" fill="{COLORS[i]}"/>'
                 f'<text x="40" y="{y}" fill="#c0caf5">{label(name)}</text>'
                 f'<text x="320" y="{y}" fill="#c0caf5" text-anchor="end">{count} ({share:.0f}%)</text>')
        offset += arc
    body += f'<text x="170" y="153" font-size="24" font-weight="700" fill="#c0caf5" text-anchor="middle">{total}</text>'
    return svg(340, 280 + len(slices) * 22, "Merged PRs by project", body)

def bars(ranked):
    top, body = ranked[:5], ""
    for i, (repo, count) in enumerate(top):
        y = 62 + i * 32
        body += (f'<text x="20" y="{y}" fill="#c0caf5">{label(name_of(repo))}</text>'
                 f'<rect x="240" y="{y - 11}" width="{180 * count / top[0][1]:.0f}" height="13" rx="3" fill="{COLORS[i]}"/>'
                 f'<text x="460" y="{y}" fill="#c0caf5" text-anchor="end">{count}</text>')
    return svg(480, 55 + len(top) * 32, "Top repos by merged PRs", body)

def main():
    prs = search(f"author:{USER} is:pr is:merged -user:{USER}")
    # Google imports PRs internally: GitHub shows them closed, with a "merged" label.
    prs += [p for p in search(f"author:{USER} is:pr is:unmerged label:merged")
            if repo_of(p).startswith("google/")]
    if not prs:
        raise SystemExit("No PRs returned, keeping the old files")
    ranked = sorted(collections.Counter(map(repo_of, prs)).items(), key=lambda x: (-x[1], x[0].lower()))
    total = len(prs)

    rows = "".join(f"| [{name_of(r)}](https://github.com/{r}) | {c} |\n" for r, c in ranked)
    table = f"| Organization / Project | Merged PRs |\n|---|---|\n{rows}| **Total** | **{total}** |\n"
    with open("README.md", encoding="utf-8") as f:
        readme = f.read()
    readme, n = re.subn(r"(<!-- TABLE:START -->\n).*?(<!-- TABLE:END -->)",
                        lambda m: m[1] + table + m[2], readme, flags=re.S)
    if n != 1:
        raise SystemExit("Table markers missing from README.md")

    os.makedirs("assets", exist_ok=True)
    for path, text in (("README.md", readme), ("assets/pie.svg", pie(ranked, total)),
                       ("assets/top-repos.svg", bars(ranked))):
        with open(path, "w", encoding="utf-8") as f:
            f.write(text)
    print(total, "merged PRs across", len(ranked), "repos")

if __name__ == "__main__":
    main()
