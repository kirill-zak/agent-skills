---
name: pdf-manual-translation
description: Use when the user asks to translate, restore, clean up, or production-prepare a scanned or vector PDF instruction manual (for example an English/French manual into Russian) — translating foreign-language pages or columns, adding a searchable OCR layer, cleaning scan defects and watermarks, replacing raster frames with vector ones, applying a color palette, improving typography and readability, building a cover or A4 booklet, or preparing print-ready files with bleed and crop marks.
---

# PDF Manual Translation

## Overview

Turn a scanned or vector PDF instruction manual into a clean, translated, searchable, print-ready document by running a **pipeline of independent stages**. Each stage is selected from the user's request, runs in a fixed dependency order, and has a known token weight.

**Core principle:** do not re-typeset the whole manual from scratch. Keep the original page geometry and raster artwork; erase only the raster text being translated; overlay **vector text** in the target language plus an **invisible OCR layer** (`render_mode=3`) for any remaining source-language text. Frames, color, and typography are then applied as separate, optional stages.

The stage map and token numbers below come from a 32-page scanned manual (612×792 pt, 1-bit raster, EN/FR → RU) processed stage-by-stage in clean context.

## Token weights

Work tokens = `input + output + reasoning` (do **not** count cache read).

| Label | Work tokens | Typical meaning |
|---|---|---|
| **Heavy** | ≥ 500k | many pages, iterative layout/vision work |
| **Medium** | 250k–500k | scripted document work with checks |
| **Light** | < 250k | single-page fixes, metadata, renumbering, small edits |

No stage in the reference pipeline is Light; the Light tier is reserved for small follow-up operations. Numbers for stages 1–7 are clean-context measurements; numbers for stages 8–10 are approximate estimates from a full booklet project (they include analysis/implementation work split differently).

## Stage map

| # | Stage | What it does | Weight | Work tokens | Include when |
|---:|---|---|---|---:|---|
| 1 | Source analysis | Inspect pages, raster vs vector, language map, frames, skew, defects, watermarks; baseline copy; annotated control page | **Heavy** | 608 770 | Almost always first (skip only if a previous analysis report already exists) |
| 2 | Translation | OCR source language, translate, erase translated raster text, lay out target-language vector text, add invisible OCR layer for remaining source text | **Heavy** | 1 283 461 | Source manual has text the user wants translated |
| 3 | Scan cleanup | Deskew raster, remove dark margin strips, dust, binding shadow, watermarks and their annotations/metadata | **Medium** | 452 040 | Input is a raster scan with defects or watermarks |
| 4 | Vector frames | Detect raster frame lines, erase only line pixels, draw crisp vector rectangles (e.g. navy `#0C2340`, 0.8 pt) | **Heavy** | 568 842 | Scan has raster frames and user wants a crisp/print-quality result |
| 5 | Color palette | Recolor vector text (and vector accents) to a defined palette; keep OCR invisible | **Medium** | 326 155 | User wants color; skip for black-and-white output |
| 6 | Readability | Normalize body font size, leading, TOC and small-note sizes; remove overlaps/overflow/clipping | **Heavy** | 819 017 | User asks for typography/readability or text is too small/inconsistent |
| 7 | Final verification | Independent checklist across all pages; fix critical defects; record remaining minor issues | **Medium** | 474 949 | Always last (recommended even for minimal requests) |
| 8 | Cover | Build vector cover pages matching the interior style and page-count math | **Medium** | ~200k–400k (estimate) | User asks for a cover or a booklet |
| 9 | A4 booklet + print instructions | 2-in-1 imposition on A4, page-count multiple of 4, print script/instructions, crop/cover | **Medium** | 337 471 | User wants to print the manual on A4 at home/office |
| 10 | Print-ready files | 3 mm bleed, crop/fold marks, TrimBox/BleedBox, K-only text, print-ready folder | **Medium** | 366 908 | Files go to a print shop / professional printing |

## Choosing stages

Always build an explicit route from the request before doing any work. Output it in this shape:

```
Route: [included stage numbers in order] | Skipped: [stage numbers with one-line reason]
1. Source analysis — Heavy (~0.6M work tokens) — <why included>
...
Total: ~X work tokens | Heavy: [stages] | Medium: [stages] | Light: [stages]
```

Rules:

- **Stage 7 (Final verification) is always last** and is included by default. Drop it only if the user explicitly declines verification.
- **Dependency order:** 1 → 2 → 3 → 4 → 5 → 6 → 7 → 8 → 9 → 10. Translation (2) runs before cleanup (3) so cleanup operates on the final raster; cleanup before frames (4); frames before color (5) so frames keep their own color; color before readability (6); cover (8) uses the final interior style; booklet (9) after cover because page count must be a multiple of 4; print-ready (10) last.
- **Skip by content:** no foreign-language text → skip 2; already vector PDF → skip 3 and 4; already target language → skip 2; black-and-white print → skip 5; no cover/booklet request → skip 8 and 9; screen-only delivery → skip 10.
- **Skip by request:** include only the stages the user asked for plus the stages they depend on. Do not add cover, booklet, or print-ready unless requested.
- Mark every included stage with its weight and approximate work-token cost. If the document is much smaller or larger than 32 pages, scale the estimate proportionally and say so.

Common routes:

| Request | Route |
|---|---|
| Full production: translate, clean, vector frames, color, readability, cover, A4 booklet, print shop | 1, 2, 3, 4, 5, 6, 7, 8, 9, 10 |
| Translate only (clean source) | 1, 2, 7 |
| Translate + clean scan | 1, 2, 3, 7 |
| Scan already in target language: cleanup + check | 1, 3, 7 (add 4/5/6 only if requested) |
| Vector PDF already in target language: color + readability | 1 (light check), 5, 6, 7 — skip 2, 3, 4, 8, 9, 10 |
| Print-ready only from an existing final PDF | 1, 7, 10 |

## Stage recipes

### 1. Source analysis — Heavy (~609k)

- **Input:** source PDF (read-only; keep an untouched copy and record its md5).
- **Light variant (vector PDF):** if the input is already a clean vector PDF, stage 1 shrinks to a Light check (<250k): confirm the text is vector and extractable, inventory styles (headings, accents, notes, footers), fonts, current sizes/leading, frame coordinates, and pick a control page. Skip OCR, skew, defect mapping, and raster inventory; report it as `Light` in the route.
- **Do:** page count, page size, per-page image inventory (1-bit/8-bit, pixel size, bbox), text layer presence, language map per page and column, frame coordinates, skew estimate, scan defects, watermark text/lines/annotations/metadata, printed page numbers vs PDF pages. Pick a control page with a box, table, and text; render an annotated PNG marking defects and elements.
- **Output:** `out.pdf` (byte-identical baseline) + `analysis.md` + annotated control-page PNG.
- **Accept:** page count/size match source; every page has a language entry; control page annotated.

### 2. Translation — Heavy (~1.28M)

- **Input:** step 1 baseline, `analysis.md`.
- **Do:** OCR the source-language regions (macOS Vision via Swift, Tesseract, or another local engine). Translate to the target language; keep numbers, units, model names, safety warnings accurate; build a glossary for repeated terms. Erase only the source-language raster pixels (never figures, lines, or the other column). Place **vector text** in the freed area with an embedded font supporting the target script (e.g. Arial Regular/Bold/Italic for Cyrillic), matching original column geometry. Keep untranslated source text as raster and add an **invisible OCR layer** (`render_mode=3`) over it so search works. Update running headers/footers to the target language; keep page numbering unchanged.
- **Output:** `out.pdf` + `report.md` (per-page language coverage, fonts, search checks).
- **Accept:** translated pages have target-language vector text and no visible source-language text; untranslated pages have no accidental target text; search finds phrases in both the vector layer and the OCR layer; fonts are embedded; page count unchanged.
- **Pitfalls:** 1-bit raster text erasure must not clip neighboring lines; OCR-layer text must stay invisible; do not move page geometry.

### 3. Scan cleanup — Medium (~452k)

- **Input:** previous `out.pdf`.
- **Do:** raster-only operations. Deskew each page's image inside its existing bbox (vector text must not move or rasterize). Remove dark margin strips, dust specks, binding shadow, and the watermark (visible text, underline, link annotations, metadata). Protect content: tabs, figures, and text are not defects.
- **Output:** `out.pdf` + `report.md` (per-page angles, pixels removed, watermark removal evidence).
- **Accept:** watermark leftovers = 0 (text, annotations, metadata); target-language text/search unchanged; no new ink outside allowed masks; page count unchanged.
- **Pitfalls:** deskew only the raster; do not erase content that merely looks like noise; keep a record of ambiguous marks left in place.

### 4. Vector frames — Heavy (~569k)

- **Input:** cleaned `out.pdf` + frame coordinates from analysis.
- **Do:** detect long horizontal/vertical raster lines forming boxes. Whiten only line pixels (use a keep-mask for intersections with content, tabs, figures). Draw vector rectangles in place: e.g. navy `#0C2340`, stroke 0.8 pt, no fill, no double lines. Convert split-box outer contours, dividers, and rules as separate stroked paths; for a box interrupted by a heading, use one polyline with the same geometry. Do not rasterize the page; vector text and OCR layer stay intact.
- **Output:** `out.pdf` + `report.md` (per-page frame table: coordinates, count, erased pixels).
- **Accept:** all raster frame lines removed (no doubles); vector frames have expected color/width; extracted text identical to input; control page frames are vector.
- **Pitfalls:** inner figure grids stay raster unless the user asks for full vectorization; black tabs and logos are content; check intersections before erasing.

### 5. Color palette — Medium (~326k)

- **Input:** `out.pdf` after frames.
- **Do:** recolor only target-language vector text via PDF color operators. Example palette B: navy `#0C2340` for headings and semantic accents, red `#A6192E` for warnings/accents (e.g. safety blocks, language tab), gray `#595959` for secondary notes/footers. Frames keep their own navy. Keep OCR text at `render_mode=3`; do not touch the raster layer.
- **Output:** `out.pdf` + `report.md` (palette, rules, per-page recolor counts).
- **Accept:** control page headings are exactly the palette navy; warning pages contain red; search still works; text content and layout unchanged.
- **Pitfalls:** never recolor invisible OCR text; keep white text on colored labels white; use exact hex values.

### 6. Readability — Heavy (~819k)

- **Input:** `out.pdf` after color.
- **Do:** normalize target-language vector text: body 7.8 pt with leading 1.29 (≈10.06 pt), TOC 7.6 pt, copyright/small notes 6.9 pt; align columns and margins; eliminate overlaps, overflow into frames, and clipped text. Adjust baselines/spacing and line wrapping without changing text content. Keep colors, vector frames, raster, and invisible OCR intact.
- **Output:** `out.pdf` + `report.md` (before/after font-size and leading metrics per page, adjustments, limitations).
- **Accept:** control page body = 7.8 pt and leading ratio ≈1.29; TOC = 7.6 pt; search unchanged; zero gross overlaps; PDF opens.
- **Pitfalls:** dense warning pages may need smaller text — leave them and record it; keep line text content identical (allow re-wrap only); preserve `render_mode=3` on OCR streams.

### 7. Final verification — Medium (~475k)

- **Input:** previous `out.pdf`.
- **Do:** run an independent checklist: 32 pages (or expected count), valid PDF that renders; target-language vector text present and searchable on translated pages; untranslated pages remain source-language only; no visible source-language words left on translated pages (including figure labels and OCR strings); no watermark text/annotations/metadata; vector frames have expected color/width with no raster doubles; palette present; readability metrics met; control page neat (table, frames, footer). Fix critical defects using the same principles (raster edits only to repair defects, vector text for replacements) and record remaining minor issues.
- **Output:** final `out.pdf` + `report.md` with PASS/FAIL per checklist item, evidence, fixes made, remaining defects.
- **Accept:** every checklist item PASS or explicitly recorded; final PDF valid and searchable.

### 8. Cover (optional) — Medium (~200k–400k estimate)

- **Input:** final interior PDF, palette and typography rules.
- **Do:** design vector cover pages matching the interior palette; keep text vector and fonts embedded; recalculate page count to a multiple of 4 if a booklet follows.
- **Accept:** cover style matches interior; page count is a multiple of 4; fonts embedded; no rasterized text.

### 9. A4 booklet + print instructions (optional) — Medium (~337k)

- **Input:** interior (+ cover) PDF.
- **Do:** impose 2-in-1 on A4 (saddle-stitch order), handle crop/cover pages, write a short print instruction file (printer settings, duplex/short-edge rules, page order), test the print workflow.
- **Accept:** spreads and page order correct; page count multiple of 4; instructions reproducible; test print matches.

### 10. Print-ready files (optional) — Medium (~367k)

- **Input:** final booklet/interior PDF.
- **Do:** add 3 mm bleed, crop/fold marks, set TrimBox/BleedBox; keep text K-only (mono) where required; verify fonts embedded; produce a separate print-ready folder/file. Preflight script checks boxes, marks, page count.
- **Accept:** boxes and marks correct; preflight passes; text/line art quality suitable for print; final screen PDF remains separate.

## Optional: token accounting

If the user wants a cost report, attribute work tokens (`input + output + reasoning`, no cache read) per stage from the agent sessions, and present a table: stage name | description | work tokens, with a total row. Keep the metric definition visible.

## Common mistakes

- Planning generic "OCR → translate → rebuild everything" instead of the hybrid raster + vector text + OCR layer approach.
- Omitting token weights or giving no route/skip rationale.
- Cleaning the scan before translation and losing the erased-text alignment; or deskewing vector text along with the raster.
- Rasterizing the page or flattening vector text/OCR during frames/color/readability stages.
- Removing "noise" that is actually content (tabs, logos, small print); forgetting the watermark's annotation and metadata.
- Recoloring invisible OCR text; letting vector text overflow frames after font-size changes.
