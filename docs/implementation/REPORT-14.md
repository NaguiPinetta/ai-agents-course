# REPORT-14: Published on GitHub Pages, from a clean repo

Published on 27 Dec 2026, after the owner's yes in chat ("yes, publish AI Agents and Git and GitHub").

- The repo holds one clean commit. The 17 versions from before are not reachable in it; the earlier repo is private and stays private.
- "Protect main" (no deletion, no force-push), secret scanning and push protection are on; workflows have read permission by default.
- Release `videos-v1`: 95 videos, each with the SHA-256 in `app/media-pages.json`.
- Live check of https://naguipinetta.github.io/ai-agents-course/: 132 of 132 pages and 95 of 95 videos. Lesson 0.1's video plays at phone size.
- 362 tests, publish guard and gitleaks passed before it was made public.
