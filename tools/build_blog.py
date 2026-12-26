#!/usr/bin/env python3
"""ブログを _blog_src/*.md から blog/ に書き出す（依存なし）。

使い方: python3 tools/build_blog.py
記事ファイルの先頭に --- で囲んだ項目（title, slug, description, date, updated,
cover, cover_alt, category, keyword, related）を書き、本文は簡単なMarkdownで書く。
使える書き方: ## 見出し / ### 小見出し / 段落 / - 箇条書き / 1. 番号付き /
**太字** / [文字](URL) / ![代替テキスト](画像) / | 表 | / :::cta（予約の枠）
"""
import shutil, sys
import html, json, re, pathlib

ROOT = pathlib.Path(__file__).resolve().parent.parent
SRC = ROOT / "_blog_src"
OUT = ROOT / "blog"
SITE = "https://business.fresca-tokyo.com"
HPB = "https://beauty.hotpepper.jp/CSP/kr/reserve/?storeId=H000797678&couponId=CP00000012318049&add=0"
LINE = "https://page.line.me/164shfiw?oat_content=url&openQrModal=true"
GTM = "GTM-N9G5M6JB"


def parse(path):
    text = path.read_text(encoding="utf-8")
    m = re.match(r"---\n(.*?)\n---\n(.*)", text, re.S)
    meta = {}
    for line in m.group(1).splitlines():
        if ":" in line:
            k, v = line.split(":", 1)
            meta[k.strip()] = v.strip()
    meta["related"] = [s.strip() for s in meta.get("related", "").split(",") if s.strip()]
    meta["body"] = m.group(2)
    return meta


def inline(s):
    s = html.escape(s, quote=False)
    s = re.sub(r"\*\*(.+?)\*\*", r"<strong>\1</strong>", s)

    def link(m):
        url = m.group(2)
        ext = url.startswith("http") and "business.fresca-tokyo.com" not in url
        attr = ' target="_blank" rel="noopener"' if ext else ""
        return f'<a href="{html.escape(url)}"{attr}>{m.group(1)}</a>'

    return re.sub(r"\[(.+?)\]\((.+?)\)", link, s)


CTA_HTML = f"""<aside class="cta-box">
  <p class="cta-name">ふれすかTOKYO <span>明大前駅 徒歩5分／代田橋駅 徒歩9分</span></p>
  <p class="cta-price">初回限定 <strong>60分 4,900円</strong>／<strong>90分 6,900円</strong><small>（税込・カウンセリング約15分込み）</small></p>
  <p class="cta-info">営業時間 毎日10:00〜22:00／完全予約制・完全個室・着替えあり</p>
  <div class="cta-buttons">
    <a class="btn btn-accent" href="{html.escape(HPB)}" target="_blank" rel="noopener">ホットペッパーで予約（初回クーポン）</a>
    <a class="btn btn-line" href="{html.escape(LINE)}" target="_blank" rel="noopener">LINEで相談する</a>
  </div>
</aside>"""


def render_body(md):
    out, toc, lines = [], [], md.strip().split("\n")
    i = 0
    while i < len(lines):
        ln = lines[i].rstrip()
        if not ln:
            i += 1
            continue
        if ln.strip() == ":::cta":
            out.append(CTA_HTML)
            i += 1
            continue
        if ln.startswith("## "):
            t = ln[3:].strip()
            hid = f"s{len(toc) + 1}"
            toc.append((hid, t))
            out.append(f'<h2 id="{hid}">{inline(t)}</h2>')
            i += 1
            continue
        if ln.startswith("### "):
            out.append(f"<h3>{inline(ln[4:].strip())}</h3>")
            i += 1
            continue
        m = re.match(r"!\[(.*?)\]\((.+?)\)", ln)
        if m:
            out.append(f'<figure><img src="{m.group(2)}" alt="{html.escape(m.group(1))}" loading="lazy" width="1400" height="933"></figure>')
            i += 1
            continue
        if ln.startswith("|"):
            rows = []
            while i < len(lines) and lines[i].startswith("|"):
                cells = [c.strip() for c in lines[i].strip().strip("|").split("|")]
                if not all(re.fullmatch(r":?-+:?", c) for c in cells):
                    rows.append(cells)
                i += 1
            head = "".join(f"<th>{inline(c)}</th>" for c in rows[0])
            body = "".join("<tr>" + "".join(f"<td>{inline(c)}</td>" for c in r) + "</tr>" for r in rows[1:])
            out.append(f'<div class="table-wrap"><table><thead><tr>{head}</tr></thead><tbody>{body}</tbody></table></div>')
            continue
        if re.match(r"(- |\d+\. )", ln):
            tag = "ol" if ln[0].isdigit() else "ul"
            items = []
            while i < len(lines) and re.match(r"(- |\d+\. )", lines[i]):
                items.append(re.sub(r"^(- |\d+\. )", "", lines[i]).strip())
                i += 1
            out.append(f"<{tag}>" + "".join(f"<li>{inline(x)}</li>" for x in items) + f"</{tag}>")
            continue
        para = []
        while i < len(lines) and lines[i].strip() and not re.match(r"(#|- |\d+\. |\||!\[|:::)", lines[i]):
            para.append(inline(lines[i].strip()))
            i += 1
        out.append("<p>" + "<br>".join(para) + "</p>")
    return "\n".join(out), toc


def fmt(d):
    y, m, dd = d.split("-")
    return f"{y}.{m}.{dd}"


HEAD_COMMON = f"""<script>(function(w,d,s,l,i){{w[l]=w[l]||[];w[l].push({{'gtm.start':
new Date().getTime(),event:'gtm.js'}});var f=d.getElementsByTagName(s)[0],
j=d.createElement(s),dl=l!='dataLayer'?'&l='+l:'';j.async=true;j.src=
'https://www.googletagmanager.com/gtm.js?id='+i+dl;f.parentNode.insertBefore(j,f);
}})(window,document,'script','dataLayer','{GTM}');</script>
  <meta name="viewport" content="width=device-width, initial-scale=1.0">
  <link rel="icon" href="/blog/assets/favicon-48.png" type="image/png">
  <link rel="apple-touch-icon" href="/blog/assets/apple-touch-icon.png">
  <link rel="preconnect" href="https://fonts.googleapis.com">
  <link rel="preconnect" href="https://fonts.gstatic.com" crossorigin>
  <link href="https://fonts.googleapis.com/css2?family=Noto+Serif+JP:wght@400;700&family=Noto+Sans+JP:wght@400;500;700&display=swap" rel="stylesheet">
  <link rel="stylesheet" href="/blog/blog.css">"""

HEADER = f"""<noscript><iframe src="https://www.googletagmanager.com/ns.html?id={GTM}" height="0" width="0" style="display:none;visibility:hidden"></iframe></noscript>
<header class="bh">
  <div class="bh-inner">
    <a class="bh-logo" href="/">ふれすかTOKYO<span>明大前のストレッチ整体・鍼灸</span></a>
    <nav class="bh-nav"><a href="/blog/">コラム</a><a href="/#menu">料金</a><a href="/#access">アクセス</a></nav>
    <a class="btn btn-accent bh-cta" href="{html.escape(HPB)}" target="_blank" rel="noopener">初回¥6,900で予約</a>
  </div>
</header>"""

FOOTER = f"""<footer class="bf">
  <div class="bf-inner">
    <p class="bf-logo">ふれすかTOKYO</p>
    <p>東京都世田谷区松原1-46-6／明大前駅 徒歩5分・代田橋駅 徒歩9分</p>
    <p>営業時間 毎日10:00〜22:00・完全予約制</p>
    <p class="bf-links"><a href="/">トップ</a><a href="/blog/">コラム一覧</a><a href="/#access">アクセス</a></p>
    <p class="bf-copy">&copy; 2026 ふれすかTOKYO</p>
  </div>
</footer>
<div class="fixed-cta">
  <a class="fixed-cta-primary" href="{html.escape(HPB)}" target="_blank" rel="noopener">初回90分 ¥6,900で予約</a>
  <a class="fixed-cta-line" href="{html.escape(LINE)}" target="_blank" rel="noopener">LINE</a>
</div>"""


def card(p):
    return f"""<a class="card" href="/blog/{p['slug']}/">
  <div class="card-img"><img src="/blog/assets/{p['cover']}" alt="{html.escape(p['cover_alt'])}" loading="lazy" width="1400" height="933"></div>
  <div class="card-body">
    <p class="card-meta"><span class="tag">{html.escape(p['category'])}</span><time datetime="{p['date']}">{fmt(p['date'])}</time></p>
    <h3>{html.escape(p['title'])}</h3>
    <p class="card-desc">{html.escape(p['description'])}</p>
  </div>
</a>"""


def build_post(p, by_slug):
    body, toc = render_body(p["body"])
    url = f"{SITE}/blog/{p['slug']}/"
    img = f"{SITE}/blog/assets/{p['cover']}"
    toc_html = "".join(f'<li><a href="#{h}">{html.escape(t)}</a></li>' for h, t in toc)
    related = [by_slug[s] for s in p["related"] if s in by_slug]
    rel_html = ""
    if related:
        rel_html = '<section class="related"><h2>あわせて読みたい</h2><div class="cards">' + "".join(card(r) for r in related) + "</div></section>"
    ld = [{
        "@context": "https://schema.org", "@type": "BlogPosting",
        "headline": p["title"], "description": p["description"], "image": img,
        "datePublished": p["date"], "dateModified": p.get("updated", p["date"]),
        "author": {"@type": "Organization", "name": "ふれすかTOKYO", "url": SITE + "/"},
        "publisher": {"@type": "Organization", "name": "ふれすかTOKYO",
                      "logo": {"@type": "ImageObject", "url": f"{SITE}/blog/assets/apple-touch-icon.png"}},
        "mainEntityOfPage": url,
    }, {
        "@context": "https://schema.org", "@type": "BreadcrumbList",
        "itemListElement": [
            {"@type": "ListItem", "position": 1, "name": "ふれすかTOKYO", "item": SITE + "/"},
            {"@type": "ListItem", "position": 2, "name": "コラム", "item": SITE + "/blog/"},
            {"@type": "ListItem", "position": 3, "name": p["title"], "item": url},
        ],
    }]
    upd = ""
    if p.get("updated") and p["updated"] != p["date"]:
        upd = f'<span>更新 <time datetime="{p["updated"]}">{fmt(p["updated"])}</time></span>'
    page = f"""<!DOCTYPE html>
<html lang="ja">
<head>
  <meta charset="UTF-8">
  {HEAD_COMMON}
  <title>{html.escape(p['title'])}</title>
  <meta name="description" content="{html.escape(p['description'])}">
  <link rel="canonical" href="{url}">
  <meta property="og:type" content="article">
  <meta property="og:title" content="{html.escape(p['title'])}">
  <meta property="og:description" content="{html.escape(p['description'])}">
  <meta property="og:url" content="{url}">
  <meta property="og:image" content="{img}">
  <meta name="twitter:card" content="summary_large_image">
  <script type="application/ld+json">{json.dumps(ld, ensure_ascii=False)}</script>
</head>
<body>
{HEADER}
<main class="post">
  <nav class="crumbs"><a href="/">トップ</a> › <a href="/blog/">コラム</a> › <span>{html.escape(p['category'])}</span></nav>
  <article>
    <header class="post-head">
      <p class="post-meta"><span class="tag">{html.escape(p['category'])}</span><span>公開 <time datetime="{p['date']}">{fmt(p['date'])}</time></span>{upd}</p>
      <h1>{html.escape(p['title'])}</h1>
    </header>
    <figure class="post-cover"><img src="/blog/assets/{p['cover']}" alt="{html.escape(p['cover_alt'])}" width="1400" height="933"></figure>
    <nav class="toc"><p>この記事の内容</p><ol>{toc_html}</ol></nav>
    <div class="post-body">
{body}
    </div>
  </article>
  {rel_html}
</main>
{FOOTER}
</body>
</html>
"""
    d = OUT / p["slug"]
    d.mkdir(parents=True, exist_ok=True)
    (d / "index.html").write_text(page, encoding="utf-8")


def build_index(posts):
    cards = "".join(card(p) for p in posts)
    page = f"""<!DOCTYPE html>
<html lang="ja">
<head>
  <meta charset="UTF-8">
  {HEAD_COMMON}
  <title>コラム｜明大前のストレッチ整体・鍼灸 ふれすかTOKYO</title>
  <meta name="description" content="明大前のストレッチ整体・鍼灸サロン ふれすかTOKYOのコラム。デスクワークの肩や腰の疲れ、整体・鍼灸の選び方、明大前・代田橋・下北沢の街の話題を、国家資格者が在籍するサロンからお届けします。">
  <link rel="canonical" href="{SITE}/blog/">
  <meta property="og:type" content="website">
  <meta property="og:title" content="コラム｜ふれすかTOKYO">
  <meta property="og:url" content="{SITE}/blog/">
  <meta property="og:image" content="{SITE}/blog/assets/{posts[0]['cover']}">
</head>
<body>
{HEADER}
<main>
  <section class="blog-hero">
    <p class="eyebrow">COLUMN</p>
    <h1>明大前で働く人の、<br class="sp">からだのコラム</h1>
    <p>デスクワークの肩や腰の疲れ、整体・鍼灸の選び方、<br class="pc">明大前・代田橋・下北沢の街のことを、サロンからお届けします。</p>
  </section>
  <section class="blog-list">
    <div class="cards">{cards}</div>
  </section>
  <section class="blog-band">
    <p class="band-lead">読んで気になったら、まずは一度ご相談ください</p>
    {CTA_HTML}
  </section>
</main>
{FOOTER}
</body>
</html>
"""
    (OUT / "index.html").write_text(page, encoding="utf-8")


def main():
    # draft: true の記事は、--preview のときだけ作る（本番のビルドでは作らず、残っていれば消す）
    preview = "--preview" in sys.argv
    posts = []
    for f in sorted(SRC.glob("*.md")):
        p = parse(f)
        if str(p.get("draft", "")).lower() == "true" and not preview:
            shutil.rmtree(OUT / p["slug"], ignore_errors=True)
            continue
        posts.append(p)
    posts.sort(key=lambda p: p["date"], reverse=True)
    by_slug = {p["slug"]: p for p in posts}
    for p in posts:
        build_post(p, by_slug)
    build_index(posts)
    # sitemap
    urls = [(f"{SITE}/", None), (f"{SITE}/en/", None), (f"{SITE}/blog/", posts[0].get("updated", posts[0]["date"]))]
    urls += [(f"{SITE}/blog/{p['slug']}/", p.get("updated", p["date"])) for p in posts]
    xml = ['<?xml version="1.0" encoding="UTF-8"?>', '<urlset xmlns="http://www.sitemaps.org/schemas/sitemap/0.9" xmlns:xhtml="http://www.w3.org/1999/xhtml">']
    alt = (f'<xhtml:link rel="alternate" hreflang="ja" href="{SITE}/"/>'
           f'<xhtml:link rel="alternate" hreflang="en" href="{SITE}/en/"/>'
           f'<xhtml:link rel="alternate" hreflang="x-default" href="{SITE}/en/"/>')
    for u, lm in urls:
        xml.append(f"  <url><loc>{u}</loc>" + (f"<lastmod>{lm}</lastmod>" if lm else "") + (alt if u in (f"{SITE}/", f"{SITE}/en/") else "") + "</url>")
    xml.append("</urlset>")
    if preview:
        print(f"built {len(posts)} posts (preview: drafts included, sitemap not written)")
        return
    (ROOT / "sitemap.xml").write_text("\n".join(xml) + "\n", encoding="utf-8")
    print(f"built {len(posts)} posts")


if __name__ == "__main__":
    main()
