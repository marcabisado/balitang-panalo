"""Share buttons for every page: one shared look, used by build_pages, build_guides, build_exams and build_calendar.

- "I-share": the phone's own share sheet (Messenger, Viber, WhatsApp, SMS, group chats...), shown only where the
  browser supports it (most phones).
- Facebook: the Facebook share dialog.
- Messenger and Viber: open the app on phones (hidden on computers, where those links don't work).
- "Kopyahin ang link": copies the page link.
No tracking scripts and no third-party widgets: plain links plus a few lines of JavaScript.
"""
import html
from urllib.parse import quote

e = lambda s: html.escape(str(s or ""), quote=True)

CSS = """.share{display:flex;flex-wrap:wrap;align-items:center;gap:8px;margin:18px 0}.share b{font-size:15px;margin-right:2px}
.share a,.share button{display:inline-flex;align-items:center;gap:6px;min-height:40px;padding:0 14px;border-radius:999px;border:0;font:inherit;font-size:15px;font-weight:700;text-decoration:none;cursor:pointer;color:#fff}
.share .sh-native{background:#e8553d}.share .sh-fb{background:#1877f2}.share .sh-ms{background:#0a7cff}.share .sh-vb{background:#7360f2}
.share .sh-copy{background:var(--chip,#f2f5f9);color:var(--ink,#0f2a4a);border:1px solid var(--line,#e3e8ef)}.share [hidden]{display:none!important}"""

JS = """<script>(function(){var m=/Android|iPhone|iPad|iPod/i.test(navigator.userAgent);
document.querySelectorAll('.share').forEach(function(s){var u=s.dataset.url,t=s.dataset.title;
var n=s.querySelector('.sh-native');if(n&&navigator.share){n.hidden=false;n.onclick=function(){navigator.share({title:t,text:t,url:u}).catch(function(){})}}
s.querySelectorAll('.sh-mobile').forEach(function(a){a.hidden=!m});
var c=s.querySelector('.sh-copy');if(c)c.onclick=function(){var done=function(){c.textContent='Nakopya na ✓';setTimeout(function(){c.textContent='Kopyahin ang link'},1800)};
if(navigator.clipboard&&navigator.clipboard.writeText){navigator.clipboard.writeText(u).then(done,function(){prompt('Kopyahin ang link:',u)})}else{prompt('Kopyahin ang link:',u)}}})})()</script>"""


def bar(url, title, label="I-share sa pamilya at kaibigan:"):
    """HTML for the share buttons. Include CSS in the page's <style> and JS once per page (after the bars)."""
    u, t = quote(url, safe=""), quote(f"{title} {url}", safe="")
    return (f'<div class="share" data-url="{e(url)}" data-title="{e(title)}"><b>{e(label)}</b>'
            f'<button type="button" class="sh-native" hidden>📤 I-share</button>'
            f'<a class="sh-fb" href="https://www.facebook.com/sharer/sharer.php?u={u}" target="_blank" rel="noopener">Facebook</a>'
            f'<a class="sh-ms sh-mobile" href="fb-messenger://share/?link={u}" hidden>Messenger</a>'
            f'<a class="sh-vb sh-mobile" href="viber://forward?text={t}" hidden>Viber</a>'
            f'<button type="button" class="sh-copy">Kopyahin ang link</button></div>')
