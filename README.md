# Balitang Panalo

Araw-araw na good news para sa bawat Pilipino. Live at https://balita.dunong.org

- `index.html`: the page
- `stories.json`: the stories, updated daily by a scheduled Claude task
- `feed.xml`: RSS feed of all stories
- `weekly.xml`: one post per week (Top 10 caption + graphic) for Facebook auto-posting
- `assets/top10-*.png`: weekly Top 10 graphics, made by `scripts/build_weekly.py`
- `kuwento/*.html`: one page per story (made by `scripts/build_pages.py`), plus `sitemap.xml`
- `reels/*.mp4`: vertical Facebook Reels (made by `scripts/build_reels.py`); silent, so music can be added in Facebook's reel editor
