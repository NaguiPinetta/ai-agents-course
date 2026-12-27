# REPORT-05 · Template changes 1–3

## Done
A Sonnet subagent applied the three university template patches, adapted to this app. Opus reviewed the result
and checked it in the browser.
- **Patch 01, back to module.**
  - The lesson load (`routes/learn/[...slug]/+page.server.js`) returns `back: { n, name }`.
  - `Deck.svelte` shows "← Module N · name", or "← Course" outside a module. The label sits in `<span class="bt">`,
    which carries the ellipsis.
  - On the home page, module buttons get `id="mN"`; on load and on hash change, the module opens and scrolls into
    view.
- **Patch 02, header title.** In `+layout.svelte`, the title goes in `<span class="lt">` with an ellipsis, and the
  CSS gets `.logo{min-width:0}`, `.logo svg{flex:none}` and `.seg{flex:none}`.
- **Patch 03, Part strip.** `.strip span{flex:none}`, with wrapping at 900px and wider.

## Evidence
- `npm test`: 200 pass, 0 fail (on the combined tree with wave 3). `npm run build`: "Wrote site to build".
- Browser checks on the built site:
  - Desktop: lesson 5.2 shows the link "← Module 5 · System prompts, skills and plugins", pointing to `/#m5`.
  - 375px: the link label is cut off with "…". Clicking it lands on `/#m5` with the module expanded
    (`aria-expanded=true`) and scrolled into view (top at 124px). The Part labels are 156, 218 and 156px wide and
    do not overlap.
  - 320px: the header title's right edge is at 114px and the theme buttons start at 206px, with `text-overflow`
    set to ellipsis and no horizontal scroll. The title "AI Agents" is short, so it is never actually cut.
  - Desktop at 1024px: the strip has `flex-wrap: wrap` and the labels do not overlap.

## Not verified
- I did not see a long course title actually cut at 320px, because this course's title is short; the CSS is in
  place.
