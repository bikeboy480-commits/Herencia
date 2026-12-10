# Art review

How Herencia judges art quality without spoiling sealed content. Matt is the judge of taste. Sealed art is reviewed by tools and by Claude, but only after Claude's judgment has been shown to match Matt's on art he can see.

The art asset contract (`docs/art-asset-contract.md`) covers what the engine needs, and the validator enforces it in CI. This document covers whether the art is good. Nothing here blocks CI.

## Tool

```
python tools/art_review.py                    metrics and flags for every sprite and tileset
python tools/art_review.py --agreement        Matt vs Claude rating agreement
python tools/art_review.py --sheet art/review/out/calibration.html
```

With no paths it reads `content/` and, if present, a sibling `herencia-content/content/`. Like the validator, it hashes sealed pack IDs and asset IDs unless `--reveal` is passed. The rating sheet never includes sealed assets.

## Metrics

Each metric is a number per asset. Output never contains pixels, colors or descriptions.

| Metric | Applies to | What it catches | Flag |
|---|---|---|---|
| `upscaled` | all | Share of 2x2 blocks that are one flat color. Art drawn at 2x and passed off as 1x scores near 1. | above 0.90 |
| `outline_breaks` | sprites, loose | Share of silhouette edge pixels lighter than the interior: gaps in the outline. | above 0.25 |
| `walk_motion` | sprites with a walk | Least pixel change between a step frame and the neutral frame. Near 0 means the walk barely moves. | below 0.06 |
| `walk_upper_motion` | sprites with a walk | Upper-body pose change (top 60% of the figure) between step and neutral frames, after aligning away a bob of up to 2 px. Least across directions. Near 0 means only the legs move. | below 0.10 |
| `walk_height_jump` | sprites with a walk | How far the top of a walk frame moves from neutral, in px. | above 3 |
| `walk_area_change` | sprites with a walk | Relative change in opaque area between walk frames: the figure changing size. | above 0.20 |
| `direction_height_range` | directional idle | Difference in idle height across directions, in px. | above 4 |
| `direction_color_overlap` | directional idle | Least shared-color ratio between two directions: a character that changes outfit when turning. | below 0.55 |
| `seam_ratio` | ground terrain tiles | Contrast at the tile's wrap edges against its inside. High means a visible grid when tiled. | above 2.5 |
| `colors`, `orphans_per_1k`, `outline_contrast` | all | Style: color count, isolated single pixels, edge darkness. | outliers only |

The style metrics have no fixed limit, because they vary with art style. For example, the Pueblo de Pruebas townsfolk have about 250 isolated pixels per thousand and the protagonist about 9, and both can be fine. Instead, any metric more than 3 standard deviations from the assets Matt approved (rated 4 or 5, same asset kind, at least 3 of them) gets an `outlier:<metric>` flag. That is how the tool learns the house style.

A flag means a person should look. It is not a verdict.

## Ratings

`art/review/ratings.json` holds ratings by rater, keyed by asset ID (a hashed ID for sealed assets):

- `overall`: 1 reject, 2 needs rework, 3 usable placeholder, 4 ship with polish, 5 ship as is
- `tags`: `off_style`, `unreadable_1x`, `anatomy`, `stiff_animation`, `broken_animation`, `inconsistent_frames`, `noisy_artifacts`, `too_plain`, `seams`, `standout`
- `note`: free text, public assets only. Notes on sealed assets never go in this repository.

## Calibration

The goal is to find out whether Claude's taste matches Matt's before Claude reviews sealed art.

1. Claude rates the public assets first and commits the ratings. Matt does not read them yet.
2. Matt opens the rating sheet, rates every asset and pastes the copied JSON to Claude, who adds it under `matt`.
3. `--agreement` compares the two raters. Disagreements are discussed, and Claude records what it learned about Matt's taste.
4. Repeat with more assets. Seven public assets are not enough. Add more to `art/review/calibration/`: earlier ChatGPT drafts Matt has already seen, good and bad, that show nothing sealed.

**Review method for Claude:** inspect every frame on its own at 6x, not the whole sheet. Count limbs in each frame, and treat anything that hangs from a shoulder or hand as a possible extra limb at 1x. Then watch the walk animation and check that the arms swing, not just the legs.

**Trust bar:** at least 10 shared assets, within one point on at least 80%, Spearman rank correlation at least 0.6, and no opposite calls (one rater 4 or more where the other gave 2 or less). Until the bar is met, Claude's reviews of sealed art are advisory only. After that, the bar is rechecked whenever Matt rates new public art.

## Sealed art review (after the trust bar)

1. ChatGPT delivers sealed art into `herencia-content`.
2. Claude runs `tools/art_review.py`, looks at the images and rates them against Matt's approved references.
3. The report Matt sees lists only the hashed asset ID, the overall rating, tags and metric flags. It has no descriptions.
4. ChatGPT gets the same report. Claude's specific notes go in a review file in `herencia-content`, which Matt does not open. Matt relays only a pointer to it, and ChatGPT revises.
5. Anything Matt dislikes when he meets it in play is reworked. Blind review is a filter, not the final word.

## Calibration log

### Round 1 (2026-12-10): 7 public assets

Agreement: within one point on 86%, exact on 43%, Spearman 0.79, no opposite calls. Bar not met: too few assets.

What Claude learned about Matt's taste:

- **Claude rates a point too generously.** Every disagreement went the same way. Matt gave nothing a 5, and 4 only to work that is clearly good. Shift Claude's scale down one point.
- **Anatomy errors are decisive.** A wrong limb or body shape sinks an asset to 1, however charming it is otherwise. Claude missed a doubled arm on `pdp.spr.guia`: in the front and side views, a raised hand holding a notebook plus binoculars hanging straight down on a strap read as two arms on one side. This led to the review method above.
- **Matt wants detail that is rich but clean.** He tagged the flat, low-color assets `too_plain` (both creatures, the tileset and the protagonist), and also tagged the dense townsfolk `noisy_artifacts`. The target is between the two. For the townsfolk, noise matches a high `orphans_per_1k` (about 250). For the protagonist (about 9) it seems to mean jagged, irregular edges on hair and clothes, which no metric measures yet.
- **Stiff means the arms don't move.** The protagonist's legs walk, but the upper body is frozen and only bobs. `walk_upper_motion` was added after this round. It flags exactly the three assets Matt tagged `stiff_animation` (both creatures and the protagonist) and none of the others.

Next round: at least 5 more assets in `art/review/calibration/`, including earlier drafts Matt rejected. Claude rates them first, applying the lessons above.

### Round 2 (2026-12-10): PixelLab villagers

Three new blind ratings: elder (Claude 4, Matt 5), boy (4, 5), smith (3, 5). Over the 10 blind assets so far: within one point on 80%, exact on 30%, Spearman 0.50, no opposite calls. **Bar not met:** rank correlation is below 0.6. The baker (4, "4 or 5" recorded as 4) is left out of these numbers because Matt saw Claude's rating first; `--agreement` includes it.

What Claude learned:

- **The round 1 correction was wrong.** Claude is not simply too generous. Claude bunches ratings in the middle, and Matt uses the whole scale: work he dislikes gets a 1, and work he likes gets a 5. Do not shift the scale down a point.
- **Small flaws seen only at 6x do not cost points.** Claude marked the smith down to 3 for a missing bun and apron in the back view and a trouser leg that changes color. Matt gave a 5. Report flaws like these as notes for a fix, not as a lower rating.
- **Belonging to the cast matters a lot.** The three villagers matched to `pdp.spr.vendedora` got 5s. The baker, matched to a different sprite, got "4 or 5".
