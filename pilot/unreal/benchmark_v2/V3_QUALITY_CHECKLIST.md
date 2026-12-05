# ChildPlay v3 Quality Checklist

Persistent visual, ergonomic, physical, and data-integrity checklist derived from iterative review of ChildPlay v3 (`v3/unified`). Every scenario (46 total across 6 indoor setups, locomotion, and bimanual skills) and generated dataset split must satisfy all criteria below.

---

## 1. Affordance & Skill Naturalness
- [ ] Every `(object, skill)` pair is physically and developmentally plausible (balls roll instead of stopping on push squares; books open right-to-left around a left spine; cups/sippies/bottles pour into a bowl; wide bins and handled baskets use bimanual grips; plates/bowls are not lifted single-handed).
- [ ] No unnatural skill mechanics:
  - `open_book`: flips **right-to-left** around the left spine with free-pivoting cover and clean spread reveal.
  - `pour`: holds lower body/handle (no fingers stuck inside open top rim) and tilts **away from the holding hand** (leftward) directly into the target bowl.
  - `roll`: brisk push with clear crossing of the finish line.
  - `hold_and_open`: left hand stabilizes container body while right hand opens lid cleanly without container flying or spinning.
  - `pull_drawer`: clean handle pull along slide axis without clipping or detaching.
  - `insert` / `stack` / `place`: object lands cleanly inside/on top of target without rim-balancing or teleporting.

## 2. Object Appearance, Recognizability & Toddler-Relative Scale
- [ ] Every object is immediately recognizable at a glance in both Third-Person Fixed and Egocentric Head views (no ambiguous silhouettes such as a bright yellow narrow shoe looking like a banana, or a pale stubby banana).
- [ ] Realistic toddler-relative scales:
  - Illustrated hinged book (`~9.4 × 7.4 cm` closed, `~18.8 cm` open spread).
  - Sculpted golden play banana (`~9.6 cm` long).
  - Toddler shoe (`~12.6 cm` long, matching toddler's ~12 cm bare foot; classic non-banana silhouettes).
  - Shoulder-width handled basket (`~15 cm` wide) and wide bin with clear side carry handles.
  - Vivid colors/textures (gentle chroma boost on real GSO/Poly Haven scans so scans do not wash out under indoor fill lighting).

## 3. Calm, BabyView-Authentic Surfaces & Lighting
- [ ] No visually confusing high-frequency checkerboard, Mondrian, or barcode patterns on floors, rugs, tabletops, or highchair trays.
- [ ] Warm, bright indoor **Homes Pro HD** (`bv_hd_*`) themes only (`warm_living_room`, `bright_kitchen_dinette`, `wood_play_nook`, `cozy_nursery`) — no dark legacy `bv_*` rooms and no outdoor `patio`.
- [ ] Zero gray/checkerboard Vulkan fallback shader frames on episode #0 or any subsequent frame.

## 4. Full Egocentric Visibility & Camera Framing
- [ ] Both the target object **and** active hand(s) remain clearly inside the Egocentric Head view from approach through grasp and peak manipulation (no half-cut-off basket, book, drawer, or toy at the bottom/side frame edge).
- [ ] Third-Person Fixed camera clearly frames the child's upper body, arms, target object, and goal without awkward cropping or occlusion.
- [ ] Head camera does not clip through the toddler's shirt collar, chin, or furniture (e.g., highchair tray/backrest, shelf edge, stroller bar).

## 5. Anatomically Natural Toddler Body, Joints, Wrists & Fingers
- [ ] **Shoulders & sleeves**: zero collar/deltoid skin poke-through, zero sleeve tearing or dark inside-out creases (continuous humeral twist `0%` at shoulder seam → `100%` at elbow).
- [ ] **Elbows**: pure 1-DOF flexion without axial twist pinches, without chicken-wing flaring, without behind-the-back T-Rex cramping, and without hyper-straight locked `1°` rods.
- [ ] **Forearms & wrists**: smooth radial-ulnar pronation/supination (`0%` at elbow → `100%` at wrist), natural wrist bend (`≤ ~25°`, no `50–70°` broken/kinked wrists, no candy-wrapper wrist pinches).
- [ ] **Hands & fingers**: right-side-up natural finger contact during manipulation (no `-280°` upside-down corkscrews in `open_book`, no bent-in-half palms on the un-boned left hand in bimanual tasks).
- [ ] **Bimanual symmetry**: both arms reach smoothly forward and both hands grip opposite carry handles/zones symmetrically from Tick 0 through lift peak.
- [ ] **Locomotion (`crawl`, `walk`)**: natural stride/crawl posture without floating limbs, floor penetration, or broken torso/arm transitions into reach/lift.
- [ ] **Seated/standing setups (`floor`, `highchair`, `table`, `shelf`, `book_nook`, `stroller`)**: no body-furniture interpenetration (legs/knees/arms clipping through highchair tray, shelf, stroller bar, or table).

## 6. Trajectory Smoothness & Dataset Integrity
- [ ] 100% episode quota filled per split (`train`: 4,600 = 46 × 100; `dev`: 920 = 46 × 20), all marked `success: true`.
- [ ] Smooth motion from Tick 0 → approach → grasp → action → peak (no stuck/oscillating 85-step drags, no abrupt teleports, no `wrong_target` contact).
- [ ] Valid `controls.npz`, `frames.npz` (`head`, `fixed`, `cue`, `tick`), and `episode.json` with matching lengths, finite values, non-empty instructions, and zero corrupted/black frames.
