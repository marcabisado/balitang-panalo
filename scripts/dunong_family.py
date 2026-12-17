"""The "Bahagi ng Dunong" strip shared by balita, basa, agapay, damayan, presyo, laro, bantay and asenso.dunong.org.

One self-contained block (its own scoped CSS, no fonts or scripts), placed just before </body>.
Marked with <!-- dunong-family --> comments so it can be replaced on every build without duplicates.
"""
import os, re, sys

SITES = [
    ("balita", "https://balita.dunong.org/", "☀️", "Balitang Panalo",
     "Good news para sa bawat Pilipino, araw-araw", "#ffb733"),
    ("basa", "https://basa.dunong.org/", "📖", "Dunong Basa",
     "Bible-based reading practice para sa mga bata", "#63cccb"),
    ("lingkod", "https://agapay.dunong.org/", "⭐", "Dunong Agapay",
     "Libreng tools para sa church, school at iba pang organization", "#e3c786"),
    ("damayan", "https://damayan.dunong.org/",
     '<img src="https://dunong.org/assets/strands/damayan-128.png" alt="" width="20" height="20">', "Dunong Damayan",
     "Tulong-tulong sa oras ng pangangailangan: Akay burol at abuloy page, at mga gabay", "#d9842f"),
    ("presyo", "https://presyo.dunong.org/",
     '<img src="https://dunong.org/assets/strands/presyo-128.png" alt="" width="20" height="20">', "Dunong Presyo",
     "Libreng tools sa presyo: gas, ₱20 na bigas, padala at papeles", "#2f7fd0"),
    ("laro", "https://laro.dunong.org/", "🎮", "Dunong Laro",
     "Libreng Bible games para sa mga bata at kabataan", "#8fcf6a"),
    ("bantay", "https://bantay.dunong.org/", "🛡️", "Dunong Bantay",
     "Libreng gabay laban sa scam para sa bawat Pilipino", "#d9684f"),
    ("asenso", "https://asenso.dunong.org/", "🌱", "Dunong Asenso",
     "Libreng tools para sa negosyo, ipon at pera", "#1b6b3a"),
]

CSS = (".dfam{border-top:1px solid rgba(127,140,150,.28);padding:22px max(5vw,16px) 26px;font:14px/1.45 system-ui,sans-serif;color:inherit}"
       ".dfam-in{max-width:980px;margin:0 auto}"
       ".dfam-h{margin:0 0 10px;font-size:13px;letter-spacing:.04em;text-transform:uppercase;opacity:.72}"
       ".dfam-h a{color:inherit;font-weight:700}"
       ".dfam ul{list-style:none;margin:0;padding:0;display:grid;grid-template-columns:repeat(auto-fit,minmax(220px,1fr));gap:10px}"
       ".dfam li>*{display:block;height:100%;box-sizing:border-box;padding:10px 12px;border:1px solid rgba(127,140,150,.28);border-left:4px solid var(--dfc);border-radius:10px;color:inherit;text-decoration:none}"
       ".dfam a.dfam-c:hover,.dfam a.dfam-c:focus-visible{background:rgba(127,140,150,.10)}"
       ".dfam b{display:block;font-size:15px}.dfam span{display:block;opacity:.75}"
       ".dfam em{font-style:normal;font-size:12px;opacity:.7}"
       "@media print{.dfam{display:none!important}}")

START, END = "<!-- dunong-family -->", "<!-- /dunong-family -->"


def block(current):
    items = []
    for key, url, icon, name, line, color in SITES:
        sep = "" if icon.startswith("<img") else " "  # an icon picture sits right before the name
        inner = f'<b>{icon}{sep}{name}</b><span>{line}</span>'
        if key == current:
            # the current site's card links back to its own home page
            items.append(f'<li style="--dfc:{color}"><a class="dfam-c" href="{url}">{inner}<em>Nandito ka · Home ›</em></a></li>')
        else:
            items.append(f'<li style="--dfc:{color}"><a class="dfam-c" href="{url}">{inner}</a></li>')
    return (f'{START}<nav class="dfam" aria-label="Dunong sites"><style>{CSS}</style><div class="dfam-in">'
            f'<p class="dfam-h">Bahagi ng <a href="https://dunong.org/">Dunong</a></p><ul>{"".join(items)}</ul></div></nav>{END}')


def apply(html, current):
    """Return html with the strip placed (or refreshed) just before </body>."""
    html = re.sub(re.escape(START) + r".*?" + re.escape(END) + r"\n?", "", html, flags=re.S)
    if "</body>" not in html or 'http-equiv="refresh"' in html:
        return html
    i = html.rfind("</body>")
    html = html[:i] + block(current) + "\n" + html[i:]
    # the Dunong bar (lamp + strand name) at the top of every page that has the strip
    import dunong_bar
    return dunong_bar.apply(html, current)


def apply_all(root, current, skip=()):
    n = 0
    for dp, dns, fns in os.walk(root):
        dns[:] = [d for d in dns if not d.startswith(".")]
        for fn in fns:
            if not fn.endswith(".html"):
                continue
            p = os.path.join(dp, fn); rel = os.path.relpath(p, root)
            if any(rel.startswith(s) for s in skip):
                continue
            old = open(p, encoding="utf-8").read(); new = apply(old, current)
            if new != old:
                open(p, "w", encoding="utf-8").write(new); n += 1
    return n


if __name__ == "__main__":
    print(apply_all(sys.argv[1], sys.argv[2], sys.argv[3:]))
