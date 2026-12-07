# Additional characters

The current catalogue includes **Fish bowl**, **Coral** (pink/gray),
**Cupcake** and **Sweet bun**, grouped under **Aquarium** and **Kawaii food**.
The fish bowl retains nine swimming frames at the original timing; its connected
white border matte is made transparent. Coral and food retain static source art.
All five variants remain in place on either screen, in either size, with tilt
disabled for movement. Previous variant indices and saved keys remain unchanged.
Their CC0 sources and authors are listed in the [character credits](../assets/characters/CREDITS.md).
The complete catalogue contains 61 species, 139 variants and 940 animation choices.

The following characters join the original VS Code Pets collection:

| Character | Variant | Animations |
| --- | --- | --- |
| Doki Doki RPG | Monika, Sayori, Natsuki, Yuri, MC | Idle, walk, run, front step, sleep, celebrate, guard, dodge, item, hurt, spell, attack |
| Hinata | The Last | Idle, walk, run, front step, back step |
| Sailor Moon | Transformed Usagi | Idle, walk, run, front step, back step |
| Djinns | Venus / Flint, Mars / Forge, Jupiter / Gust, Mercury / Fizz | Idle, walk, run |
| Pikachu | Yellow | Idle, walk, run, sleep, pose, nod |
| Eevee | Brown | Idle, walk, run, sleep, pose, nod |
| Gengar | Purple | Idle, walk, run, sleep, pose, nod |
| Bulbasaur | Green | Idle, walk, run, sleep, pose, nod |
| Squirtle | Blue | Idle, walk, run, sleep, pose, nod |
| Hatsune Miku | Miku'n POP, Retro, Shimeji | Idle, walk, run |
| Charmander | Orange | Idle, walk, run, sleep, pose, nod |
| Vulpix | Orange | Idle, walk, run, sleep, pose, nod |
| Riolu | Blue | Idle, walk, run, sleep, pose, nod |
| Lucario | Blue | Idle, walk, run, sleep, pose, nod |
| Umbreon | Black | Idle, walk, run, sleep, pose, nod |
| Espeon | Purple | Idle, walk, run, sleep |
| Mimikyu | Yellow | Idle, walk, run, sleep |
| Psyduck | Yellow | Idle, walk, run, sleep, pose |
| Rowlet | Brown | Idle, walk, run, sleep, pose, nod |
| Kirby | Pink | Idle, walk, run |
| Waddle Dee | Orange | Idle, walk, run |
| Sonic | Blue | Idle, walk, run |
| Tails | Orange | Idle, walk, run |
| Knuckles | Red | Idle, walk, run |
| Yoshi | Green | Idle, walk, run |
| Mario | Red | Idle, walk, run |
| Luigi | Green | Idle, walk, run |
| Link | Green | Idle, walk, run |
| Agumon | Orange | Idle, walk, run |
| Gabumon | Blue | Idle, walk, run |

The original 95 variant indices are retained. Existing
saved selections still load by species/color/action. Up to three pets can be
mixed across the two screens; Pokemon and Miku automatic movement and tilt use the current engine.
The new characters do not climb walls.

![Kirby, Sonic, Mario, Zelda and Digimon additions](images/franchises-preview.png)

The Kirby/Sonic/Mario/Zelda additions use side-facing poses from Super Mario
War skins and a named Waddle Dee walking sequence from a Kirby project.
Encoded palettes and transparency are restored before conversion; Waddle Dee's
16-pixel art is doubled exactly. The skins expose idle, their two walking
poses and faster walking. Agumon/Gabumon retain 13 idle and 13 walking frames
from Digimon UP's baked animations, sharing one crop and registration. These
characters support automatic movement, fixed animation, tilt, both screens,
both sizes and the existing saved configuration.

The four Djinns now use directional overworld sprites from a complete Golden
Sun: The Lost Age sheet. Idle is a single quiet side-facing pose; movement
cycles nine same-direction poses for Venus/Mercury and ten for Mars/Jupiter.
Each pose is aligned to the same bottom baseline. Pet3DS assembles these poses
into its walking cycle; this is not a claim of the original game's exact
animation ordering. Run accelerates walking, and tilt can steer them. The
internal `idle`, `walk` and `walk_fast` IDs remain compatible with saved
selections from the earlier development CIA. Pokemon run reuses its walking
frames with faster timing. Other selected Pokemon sequences retain their source
frames. They are adapted to 32-pixel native limits with nearest-neighbor scaling,
body-marker alignment and timing rounded to 10 ms. These are Pet3DS movement
profiles, not a reproduction of the original games' AI.

Miku uses Miku'n POP sprites from the pinned MikuPet source. Her front-facing
idle switches to a right-facing walk when moving; the renderer mirrors it for
leftward movement. Run accelerates walking. All 20 idle frames and three walking
frames are preserved at 32 × 32 pixels. She supports both screens, both sizes,
automatic movement, fixed animations, tilt and saved selections.

Miku also has Retro and Shimeji styles, selected with the editor's style arrows.
Retro retains ten idle and eight movement frames. Shimeji retains its separate
one-pose idle, four-pose walking and four-pose running sequences. Both include
directional movement and use the same saved species key with distinct style
keys. Previous `miku classic` selections still resolve to the original style.

The visible catalogue is grouped as **VS Code Pets → Pokemon → Digimon →
Golden Sun → Hatsune Miku → Kirby → Mario → Sonic → Zelda → Doki Doki → Naruto → Sailor Moon → Aquarium →
Kawaii food**. Original pets keep their previous order; Pokemon follow National Dex order. Other themes remain
together, with Mario/Luigi/Yoshi and Sonic/Tails/Knuckles in that order.
`UI_VARIANTS` maps display positions to stored variant indices, so visual
sorting and non-adjacent Miku styles do not rewrite existing selections.
Category labels appear on catalogue cards. The thumbnail atlas grows to a
power-of-two height when necessary, and the renderer uses its generated size.

The original VS Code panda is nearly front-facing when walking, but has its own
animated stepping sequence; its run sequence rolls. Totoro switches to a side
view for walking. Pet3DS's shared engine moves those walking/running states and
mirrors the art to follow direction. The new Djinn profiles follow the same
directional convention. The original 95 variant profiles are unchanged.

Pokemon artwork is sourced from the pinned PMDCollab/SpriteCollab repository.
Djinn overworld graphics come from the sheet mirrored by TheAXPerience's Golden
Sun Djinn Guide; previous front-facing graphics came from Golden Sun Universe. See
[character artwork credits and source terms](../assets/characters/CREDITS.md)
and `assets/characters/sources.json` for exact URLs, hashes and attribution.
Original game artwork retains its owners' rights; the wiki's text license and
SpriteCollab's community-submission policy do not relicense official game sprites.

Sources are downloaded to the ignored `assets/characters/source/` folder on
the first build, with SHA-256 checks. `tools/character_assets.py` converts them
and the existing build pipeline produces previews, native profiles and atlases.

Validation commands:

```sh
.venv/bin/python tools/check_characters.py
.venv/bin/python tools/check_native_atlas.py
.venv/bin/python tools/audit_animations.py
.venv/bin/python tools/check_home_install.py
.venv/bin/python tools/check_ui.py
```

The user reported console testing of the development CIA. Automated validation
covers the release CIA/3DSX, saved selections, UI and ARM rendering for the
supported regional profiles. These build/validation commands do not publish
releases themselves.

For future characters, moving profiles must include a confirmed side-facing
walk aligned with positive X. Use the renderer's mirroring or a supported
direction-specific sequence for the other direction. Front-facing-only artwork
must use an idle-only profile with zero speed, including with tilt enabled.
The asset loader checks this declaration; orientation is also verified against
the source frames and visually reviewed before enabling movement.
See [inspected Djinn and Pokemon alternatives](character-options.md) for samples.

Additional variant order is explicit in `assets/characters/sources.json`.
New additions are appended without renumbering existing saved variants. Each
Pokemon exposes only actions available in its source; missing Pose or Nod animations are not fabricated.

## Doki Doki RPG

**Doki Doki RPG** is one catalogue option with Monika, Sayori, Natsuki, Yuri and MC
in that order, using Goldfang’s pixel artwork. The editor labels the selector
**Character**. Its right-facing 48-pixel walking row supplies three distinct
poses; the renderer mirrors it for leftward movement. The 64-pixel side-view
actor sheets supply the additional actions. Cells are reduced to 32 × 32
and registered at the same bottom baseline. Automatic mode can choose sleep,
celebration, front steps and item poses; other actions are available in fixed
mode. These characters do not climb walls.

Miku 8-bit and Doki Doki Shimeji were retired after console review. Saved
configurations omit those entries while keeping the remaining pets, their
actions, sizes and screen settings. Doki Doki RPG’s saved species and character
keys are retained. Unused generated profiles and animations are pruned from
RomFS.

![Doki Doki RPG action previews](images/pixel-additions-preview.png)

## Hinata and Sailor Moon

Hinata (The Last outfit) and transformed Sailor Moon (Usagi) have separate
catalogue entries under Naruto and Sailor Moon. Each uses the source's three
32 × 32 walking poses, cycling the quiet pose between steps, and exposes Idle,
Walk, Run, Front step and Back step. The right-facing row supplies movement;
the renderer mirrors it for leftward motion. Front and back stepping animations
play in place. Neither character climbs or uses fabricated attack/sleep frames.

Only Usagi's first transformed Scout block is cropped from MangaHybrid's large
character collection. The duplicate Scout block on the green matte is used so the costume’s white
pixels remain opaque when the page background is removed, including green
pockets enclosed by her hair and arms. Native artwork and thumbnails were visually
reviewed after conversion. The previous 136 saved keys remain in order; MC,
Hinata and transformed Sailor Moon are appended.

![MC, Hinata and Sailor Moon action previews](images/rpg-new-characters-preview.png)
