# Handoff: combining v28, star top-up 3 and the website preview (temporary file - delete before merging)

Written 2026-12-20 by the parent session from the previous session's last report, without its involvement. Check claims
against the files. This commit is a SNAPSHOT of its unfinished merge, not a finished one.

## State of this commit
- Parents: a2acbc060700a99316b5017e6737d14718ba2b68 (v27 merged, clean) and bbfb0d896d148cbfe9b5a9c0e65933098d1876cb (star top-up 3 as first merged).
- Four files still hold conflict markers: data/comp_pins.tsv, data/modules.tsv, data/needs-ruling.tsv, enrichment-audit.md.
  Merge modules.tsv by row id and field with a script, from the two parents; regenerate the audit. Both sides pin p1237 and p1252
  to the same boards: keep one line each.
- The star branch has moved on (origin/claude/star-topup-3-6ee28d, at least 59b9f1878): p1260, d's rulings, recheck.py and the
  recheck gate in generate.py. Merge its tip too.
- Detector v28 is in the working files: fixes SMDIP read as DIP, and whole footprint libraries named 'usb' / 'midi' read as panel parts.
- readme_links.py gaps are fixed (retry, carts, temp file); deleted-repo and timeout tests passed; a brief network failure and
  redirected output: tests finished, results not looked at. panel_photos.py checked: no existing row loses a panel source.
- cpl_audit.py changed to cope with newer rows (p1146 crashed it), not run.

## Re-run results, not applied
Copies of modules.tsv written by the v28 re-runs, on this Mac only:
/Users/danielsai/Documents/GitHub/my-awesome-eurorack/.claude/worktrees/combine-v27-stars-f6ce52/.measure/ (m_new*.tsv new rows; m_old* / m_op* / m_ou* old rows; all finished by about 05:30 UTC, results not looked at yet).
Use them if complete and made with the final v28 code; otherwise re-run. New rows expected to change SMD -> both: p1207, p1208,
p1209, p1229, p1233. p1202 and p1215 still need their hand notes; the other six hand-corrected rows should come out right.

## Still to do
1. Finish the merge, apply the v28 re-run (old and new rows, p1260 included), run generate.py.
2. p1185 BitMap: licence blank, but its gerber README allows non-commercial use only. Correct it with the quote.
3. Apply d's rulings below. 4. Run cpl_audit for all rows missing from it (Myriad showed 'no KiCad board').
5. Hand checks: every changed new verdict plus at least 25 other new rows, against the boards.
6. Preview: branch from origin/website, merge this work and claude/website-smd-count (d 2026-12-20: 'Keep it in'); carry over the
   draft type tags and licence entries from origin/claude/star-topup-3-preview; add the category 'VCF (multimode, AS3320)'.
   Build, check in a browser (p236's SMD count against its board). A local branch claude/combined-preview exists; rebuild if unsure.
7. STATE.md entry, delete this file, push. Never push to website, the work branch or main: d approves merging and publishing.

## d's rulings, 2026-12-20
- Lenimal (lennartquerter/euro-rack-synth): include helpers/cable-tester, helpers/euro-mate and both STM32 prototyping boards
  (helpers/proto-boards/stm32F411, stm32G474): 'yes'. Row them; remove their needs-ruling lines and any skips.
- HAGIWO MOD1 (p1173): 'one row'. Remove the needs-ruling line.
- YASH (schmitzbits.de sah.html, handwritten row 3): include it: 'yes'. The page says it also runs on 12 V, as with 3320VCF. Web-sourced row.
- p186 and p235 (deleted repos): do NOT link to the surviving copies. d: 'the fix will come when i put my backup online'. Keep rows and
  links; put this in their needs-ruling line.
- Copy the newly added repos into the private media backup (eurorack-meta-test): 'yes', after this work is merged. A separate session.

## Cross-check by the parent session, 2026-12-20 05:35 UTC (read from .measure/, not judged)
- All 755 old rows with a v28 result keep their v27 verdict: 0 changes.
- m_newun*.tsv is an earlier run that blanks rows needing pinned files; use m_new0-2.tsv for the new rows.
- Script output:
final-run changes {'p1207': ['SMD->both'], 'p1208': ['SMD->both'], 'p1209': ['SMD->both'], 'p1229': ['SMD->both'], 'p1233': ['SMD->both']}
not run 291 [(('27', 'no'), 138), (('24', 'schematic'), 75), (('24', 'BOMs'), 11), (('24', 'PDF'), 10), (('24', 'Pure'), 7), (('24', 'from'), 7), (('27', '1'), 3), (('24', 'one'), 3), (('26', 'kicad'), 3)]
new not run ['p1146', 'p1202', 'p1215', 'p1260']
- Rows 'not run' must be explained before applying: either v28's CHANGED_PATHS really leaves their path alone, or run them.
- TRAM8, Befaco midithing and hermflink/3320VCF are ruled (c771, c772, p1260): their needs-ruling lines stay out.
- Local October backup for later scripts: match files by stage3/ASSET-MANIFEST.json (source_pin, source_git_blob, sha256), not by name.
- The snapshot leaves out generated data/__pycache__ files on purpose; git-ignore that folder.
- The recheck gate was saved and pushed (59b9f1878). The parent's view: it fits better in a pre-publish check than in generate.py.
  d approved the gate, so keep it and don't move it without d's say.
