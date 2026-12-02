# Balitang Panalo

Araw-araw na good news para sa bawat Pilipino. Live at https://balita.dunong.org

- `index.html`: the page
- `stories.json`: the stories, updated daily by a scheduled Claude task
- `feed.xml`: RSS feed of all stories
- `weekly.xml`: one post per week (Top 10 caption + graphic) for Facebook auto-posting
- `assets/top10-*.png`: weekly Top 10 graphics, made by `scripts/build_weekly.py`
- `kuwento/*.html`: one page per story (made by `scripts/build_pages.py`), plus `sitemap.xml`
- `kategorya/*.html`, `lugar/*.html`, `petsa/*.html`: topic, place and date pages that the clickable category, place and date on every story link to (made by `scripts/build_pages.py`; old pages are kept so links never break)
- `reels/*.mp4`: vertical Facebook Reels (made by `scripts/build_reels.py`); silent, so music can be added in Facebook's reel editor. Every reel ends on a slide whose main text is "Good news naman para good mood", with the details (link, follow line, site) under it; this lives in `slide_outro()` in that script, so every future reel gets it automatically
- `search/terms.json`: search-term database (good-news words per category in English, Tagalog and Cebuano, places, outlets, monthly seasonal terms, real headline examples, and a `learned` list the runs add to)
- `scripts/search_plan.py daily|midday|weekly`: prints that run's list of web searches from `search/terms.json`; terms rotate by date so every term comes up over the following weeks
