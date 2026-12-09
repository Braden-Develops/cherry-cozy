# Cherry's Cozy Corner

Bedtime stories for Cherry: read them, watch the read-aloud videos, and color them in.
Static site for GitHub Pages, built by `build.py` (plain Python, no dependencies).

- `stories.md` — the stories (one `## ` section each)
- `site.json` — per story: `unlocked`, `teaser`, `youtube`, `art`, `pages`
- `art/` — story illustrations (`make_art.py` copies them from the bedtime project)
- `coloring/` — printable 8.5×11 pages (PDF + PNG + thumbs), published from the coloring project

To unlock a story: set `"unlocked": true` in `site.json`, run `python build.py`, commit, push.
