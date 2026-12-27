# REPORT-09: Code blocks stay whole in the cards

- `app/src/lib/cards.js` now skips headings inside code blocks (the version the Docker course already uses).
- Two work kit pages changed on the site: their templates are shown whole. No lesson card and no text changed.
- The word-keeping test follows the same rule, and a new test covers a heading inside a code block. All tests pass.
