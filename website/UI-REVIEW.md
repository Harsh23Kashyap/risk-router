# UI review

Audited on 29 November 2026 UTC against UI-SPEC.md, with native browser evidence captured on 28 November UTC. The review covers the main application and missing-page view. The parent captured the direction board, full application, dark desktop, phone at 250% text, tablet and missing-page states. Private fixture screenshots retain their measured iframe width; they are not physical-device captures.

## Pillar scores

| Pillar | Score | Finding |
| --- | ---: | --- |
| Copywriting | 3/4 | The strict-manifest tie and extra escalation lead; technical contract terms still require the adjacent explanations. |
| Visuals | 4/4 | Paired handoff tracks explain the selected native route, and charts use the actual complete census rather than decorative figures. |
| Color | 3/4 | Warm brass is limited to selection, route and key counts; automated contrast checks retain unresolved overlap nodes. |
| Typography | 3/4 | Self-hosted Barlow and Barlow Condensed have clear roles and scale to 250%; 15px chart/table labels are a small exception to the initial role scale. |
| Spacing | 3/4 | The dispatch grid and responsive wrapping hold, although a twelve-case desktop queue can extend beyond the adjacent detail content. |
| Experience design | 3/4 | Native selection, recovery, playback and source flows pass; spoken assistive technology and some utility actions remain untested. |

Overall: **19/24**. There is no known unresolved task-blocking defect in the checked flows. The score does not imply complete WCAG coverage. Dated hosted performance evidence is recorded separately in QUALITY.md.

## Priority findings

1. The missing-label initialization failure, shipment-summary overflow and missing-page overflow were fixed and rechecked. Keep the ID regression check and large-text geometry evidence in the delivery record.
2. Resolve the remaining contrast nodes through a separate manual computed-style review before claiming complete contrast coverage. Neither a palette calculation nor a later Lighthouse score replaces that work.
3. Spoken screen-reader navigation, physical-device use, print, all rich-text menus and source export remain distinct checks. Do not infer their results from native keyboard or automated DOM checks.

## Detailed findings

**Copywriting — 3/4.** `template.html:70` gives the mechanism question, immediately followed by the exact strict-manifest tie, retained shipments and additional expensive calls. `template.html:242` and `template.html:275` name the resource each retry fetches. Reset filters clears search and all filters together. The bound, schema and snapshot vocabulary is appropriate to the tool, but readers need its inline explanations. Claims about answer correctness, full-paper reproduction and general statistical guarantees are explicitly bounded. The footer credits Codex assistance.

**Visuals — 4/4.** The authored route drawing in `model.mjs` and paired opening in `template.html` give the page a specific dispatch-board structure. The selected M0001 opening is disclosed as a post-study explanatory example. All eleven methods appear in the actual outcome chart and accessible table; the calibration ruler retains the infeasible fallback. The separate browser sandbox demonstrates an application without replacing a native result. Full-page and native viewport captures substantiate hierarchy and responsive composition. No stock images, generic shields, gradients or decorative fake data were added.

**Color — 3/4.** `style.css:35` centralizes light and dark tokens. Accent use is concentrated in route lines, selected controls and a few key figures. Semantic pass/fail states also use text and line shape. The initial light border was darkened before final checks. The retained axe reports have zero violations in the captured states, but between 4 and 181 contrast nodes remain incomplete in different main/editor scans; missing-page and source-dialog final scans have none. These incompletes remain a limitation, not a pass.

**Typography — 3/4.** `style.css:148` sets the display role; body and controls use Barlow, with Barlow Condensed for headings and the shipment count. The final main and missing page fit a 390px frame with 45px body text at 250%. Source and edit headers retain wrapping. Chart and table labels use 15px in a few places, beyond the original 14/16px support/control roles. The text remains real HTML and scales; figure captions do not depend on small embedded SVG lettering.

**Spacing — 3/4.** `style.css:280` and `style.css:431` establish the main grid and measured section gaps. `style.css:498` now lets the shipment summary wrap. The error-page grid has a zero minimum track and wrapping children. Main document width remains 390 at 250% text, with large tables scrolling inside labelled regions. The twelve-row case list can leave spare space below the adjacent details on desktop; pagination prevents the entire census from lengthening the page.

**Experience design — 3/4.** `app.js` resets failed load promises, rejects stale case responses and defers hydration while editing. Native tests covered all eleven methods, sixteen calibration selections, cohort/filter states, empty recovery, both injected 503 recoveries and a delayed-selection race. Manual route playback is finite and cancellable; reduced motion keeps static evidence and Next step. Source Styles/Apply/Back/Cancel and receipt-copy prefix checks passed. The source dialog and visible editor were scanned as whole documents without exclusions. Some offscreen utility pointer targeting was unavailable to the automation backend; keyboard paths were tested instead. The manual gaps in QUALITY.md remain.

## Review references and files

The review applied current UI guidance, its six-pillar visual audit and slop check, pinned standalone Unslop, Clean Slop, Humanizer formal-documentation guidance, and UI Skills 0.2.4 routing/accessibility/motion guidance invoked through npx. These are review references, not evidence of human-only authorship. Third-party notices retain the standalone Unslop attribution.

Files reviewed: `template.html`, `style.css`, `app.js`, `model.mjs`, `build.py`, `check_markup.py`, `check.mjs`, `editor.html`, `UI-SPEC.md`, `ASSETS.md`, generated main/404 output and the parent's private screenshots, interaction receipts, geometry and whole-document axe reports. The 34-file scientific package was not cosmetically rewritten after its seal. The first hosted performance test exposed font-related reflow; its original scores and specific font/skip-link repair are recorded in QUALITY.md. Native normal/fallback reflow and actual Tab/Return checks passed after the repair.

The already-started second official report, `8juxluqelje3rqjns6t6vh`, was read after the owner unlocked the Mac rather than restarted. It measured implementation `b772c9d41387b518e98a893e2d43b24e331a4343` on 29 November 2026 at 12:52:25 IST: mobile performance **98**, desktop **100**, and accessibility/best practices/SEO **100** on each. Displayed CLS is zero on both. The original 89/94 report and nonzero CLS remain preserved; mobile Speed Index is slower in the repaired report. These dated laboratory results do not erase the unresolved contrast nodes, spoken assistive-technology gaps or untested utility actions. The subsequent delivery changes documentation only and retains the tested runtime bytes.
