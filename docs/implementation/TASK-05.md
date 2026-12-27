# TASK-05 · Template changes 1–3 (navigation and phone layout)

**Mode:** Claude implements directly, with a Sonnet subagent doing the edits. Opus reviews and checks the result in
the browser.

## Why
The owner's template changes, listed in `{course-hub}/COURSE-BRIEF.md` under "Template changes",
apply to every course app:
1. A "Back to module" link (patch `01-back-to-module.patch`, including the `.bt` ellipsis fix);
2. Header title ellipsis on phones (`02-header-title-ellipsis.patch`);
3. Part labels on the home page that no longer overlap (`03-part-strip.patch`).

## Scope
Apply the three patches to `app/`, adapted to this app's file names. There are no content changes.

## Done when
- `npm test` and `npm run build` pass.
- Browser check of the built site:
  - at desktop and 375px, a lesson shows "← Module N · name", and clicking it lands on the home page with that
    module open;
  - at 320px, the header title ends in "…" and does not run under the theme buttons;
  - the Part labels do not overlap at phone width, and wrap at 900px or wider.
- REPORT-05 is written.
