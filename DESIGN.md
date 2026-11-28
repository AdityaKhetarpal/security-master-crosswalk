# Security Master Crosswalk: design decisions

One question: **can the securities US funds hold be matched to one FIGI and one legal entity automatically, and which
need a person?** Readers: hiring managers on reference-data and data-science teams at asset managers (30 seconds), and
data people who want to check the method (a few minutes).

## The memorable thing
- **The crosswalk.** The opening screen walks one real security across the five rules: what the funds reported on the
  left, what the crosswalk resolved on the right, one ruled line per rule. A switch shows a second real security that
  passes four rules and fails the name rule, drawn in amber, so the 22% has a face too. The lines draw across in rule
  order (GSAP) when the figure comes into view and when the case changes. It is the method and the finding in one
  picture, and the only animation on the site. The undrawn state is set in CSS before first paint (`html.motion`), so
  the figure never flashes drawn, then blank, then drawn.

## Material
- A **registry page**: white paper, ink, ruled lines, identifiers set in a monospace face because they are codes.
- Type: **Public Sans** (the US government's open typeface, fitting public SEC data) for everything people read;
  **Red Hat Mono** only for real identifiers (ISIN, CUSIP, FIGI, LEI, CIK), never for labels.
- Colour carries meaning only: **blue = matched**, **amber = a person has to look**. Nothing else is coloured. The
  headline's two numbers carry the same two colours. Amber marks in charts (`--hold-mark`) are at least 3:1 on the page.
- Radius 5px. Light and dark themes from the same tokens.

## Restraint
- Three type sizes: display, title, body (17px), plus the lead (19px) and two caption sizes (15px, 14px), all as
  `--fs-*` tokens in globals.css. No other sizes. Tabular figures only in tables, the ladder, the facts and codes.
- Sentence-case labels. No all-caps tags, no eyebrow lines, no "A · B · C" strings, no arrows on links.
- Numbered markers appear only on the rule ladder, because the rules really are checked in order.
- No stat strip on the opening screen; the business numbers sit in a ruled list further down.

## Movement
- Rooms in order: the answer and the crosswalk; where securities drop out (the rule ladder); the three locked questions;
  what it saves; links to the lookup and the review queue.
- Vanta (a faint net) sits behind the opening screen only, off on phones and with reduced motion. three.js and Vanta are
  bundled with the site (no outside CDN), and the net settles into a still picture after 4.5 seconds, so nothing moves
  for more than five seconds (WCAG 2.2.2). Lenis smooths scrolling.

## It teaches itself
- The lookup searches by anything a person might have: name, ticker, ISIN, CUSIP, FIGI, LEI or CIK. The 12 largest are
  rendered on the server, so the page has content before the full file loads.
- The rule ladder has a key (blue still matching, amber sent to review so far). The review queue downloads as a CSV.
- Nav labels are short (Results, Lookup, Review queue, Pipeline) so all four fit on a 360px phone; if they ever don't,
  the row's right edge fades.
- Every review reason is written in plain words ("N-PORT and GLEIF name different issuers"), not as a code.
- Tables that scroll sideways are focusable regions; every control is at least 44px tall; a skip link leads to the content.

## Change log
- 2026-11-28: design review fixes: crosswalk failure case, settled Vanta, pre-paint motion state, type tokens, ladder
  key, hand-check dots, hero links, short nav, server-rendered lookup, review CSV, run history on the pipeline page.
- 2026-11-28: deployed to security-master-crosswalk.vercel.app with the 2026 Q3 results.
- 2026-11-27: first design (frontend-design, design-council).
