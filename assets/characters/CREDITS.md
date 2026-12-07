# Additional character artwork

## Pokemon

Pikachu, Eevee, Gengar, Bulbasaur, Squirtle, Charmander, Vulpix, Riolu, Lucario,
Umbreon, Espeon, Mimikyu, Psyduck and Rowlet sprites are sourced from
[PMDCollab/SpriteCollab](https://github.com/PMDCollab/SpriteCollab), pinned to
commit `0d043511a4595bfe97ff708da65ebec34eb1eccc`.

Original game sprite contributions are credited to **CHUNSOFT** in the
repository's per-character `credits.txt` files. Gengar's additional Pose/Nod animations also
credit **Emboarger** (`<@!237286997645983744>` in the pinned credit records).
Lucario's Pose/Nod animations credit **Emmuffin** (`<@!356635814668664832>`).
Umbreon's community modifications credit **Emmuffin**; its historical records
also include **JFain**. Mimikyu's current artwork credits **baronessfaron**
(`<@!544245909639397378>`), with historical contributions from **JFain** and
**G〜**. Rowlet's records credit **Reimu_needs_$$$** (`<@!378654902181691392>`)
and **Emmuffin**. The original and historical records are preserved verbatim.
Full original credit records are included with this build's credits.

Pokemon characters retain their owners' rights. The repository's
[submission/use policy](https://github.com/PMDCollab/SpriteCollab/blob/0d043511a4595bfe97ff708da65ebec34eb1eccc/README.md)
uses CC BY-NC 4.0 for community submissions with attribution; this does not
relicense the official CHUNSOFT artwork. These character files are not covered
by Pet3DS's GPL code license.

Pet3DS extracts a side-facing direction, aligns the source's body markers,
fits the animation set into 32 pixels with nearest-neighbor scaling, and
rounds source frame timing to the native engine's 10 ms units. Run reuses the
walking frames with faster timing. Sleep, Pose and Nod retain their source
sequences; Pet3DS supplies its own wandering/tilt behavior.

## Golden Sun Djinns

The Venus, Mars, Jupiter and Mercury Djinn graphics are original Golden Sun
artwork by **Camelot / Nintendo**, obtained from **Golden Sun Universe**:

- [Venus / Flint](https://goldensunwiki.net/wiki/Flint)
- [Mars / Forge](https://goldensunwiki.net/wiki/Forge)
- [Jupiter / Gust](https://goldensunwiki.net/wiki/Gust)
- [Mercury / Fizz](https://goldensunwiki.net/wiki/Fizz)

The wiki describes these game images as copyrighted material used under its
fair-use image policy. Its general CC BY-SA text license does not grant a new
license to the game artwork. Original character/image rights are retained.

Current builds use directional overworld frames from the **Golden Sun: The Lost
Age — Djinns** sheet mirrored by
[TheAXPerience / GoldenSunDjinnGuide](https://github.com/TheAXPerience/GoldenSunDjinnGuide/blob/f61b0688b253fa187f0b25be62bce10fc3655002/goldensunguide/public/assets/Game%20Boy%20Advance%20-%20Golden%20Sun%202%20The%20Lost%20Age%20-%20Djinns.png).
Original game art remains credited to **Camelot / Nintendo**; hosting the sheet
does not grant a new artwork license. The original PNG is pinned by SHA-256.

Pet3DS extracts same-direction poses, aligns their bottom baselines, uses a
single quiet idle frame and cycles those poses while walking. Run changes
timing. Partially transparent edge pixels are thresholded at alpha 128 for
the native texture's one-bit alpha. This adaptation supplies Pet3DS's own sequence and movement, not the
original game's exact animation mapping. Old front-facing GIF sources remain
recorded for provenance but no longer supply the installed Djinn animations.

## Hatsune Miku

Miku sprites are from **Miku'n POP**, credited to **BYP Studio and Chaim
Videogames**, distributed in [Charles Flowers's MikuPet](https://github.com/CharlesWiiFlowers/MikuPet)
at commit `2976ad7085c38baf671fa4667046833b3872fa08`.
The original sheet is available at
[The Spriters Resource](https://www.spriters-resource.com/pc_computer/mikunpop/sheet/46493/).
Hatsune Miku © **Crypton Future Media, INC.**

[Chaim Vester's public reply on the official game's page](https://chaim-videogames.itch.io/mikun-pop#post-15508543)
allows sprite reuse and asks for credit. This informal statement does not
establish a formal license or speak for BYP Studio. MikuPet's GPL-3.0 license
covers its code and animation metadata, not these third-party sprites.
The upstream GPL text is bundled alongside these separate artwork notices.
See the pinned [MikuCodexPet attribution reference](https://github.com/vkostyanetsky/MikuCodexPet/blob/c50f9ce25b1260dd8685eb15f25d05a8015779ae/ATTRIBUTION.md).

Pet3DS crops the common 64 × 64 character area from 64 × 100 cells and reduces
it by exactly two with nearest-neighbor scaling. It retains all 20 idle frames
and three right-facing walking frames. The shared renderer mirrors the right
walk when moving left; MikuPet's separate left-walk sheet is not bundled.
Run reuses walking at faster timing. No new artwork or extra actions are claimed.

Two further styles are distributed as additional Miku variants:

- **Retro**: idle/right-running sheets from [magonxesp/Miku](https://github.com/magonxesp/Miku/tree/827ddd4e989b1d7b542b8716824b73e07016f2ef).
  The source renderer identifies ten idle frames, eight running frames and a
  100 ms update interval. Pet3DS aligns the different cell sizes to a shared
  bottom/center registration and reduces them to 32 × 32. Walk uses the running
  poses at normal timing; Run accelerates them. The README is bundled as a
  provenance reference.
- **Shimeji**: images and named Stand/Walk/Run sequences from
  [AlexanderGracetantiono/Shimeji-Miku-V2](https://github.com/AlexanderGracetantiono/Shimeji-Miku-V2/tree/8a2b3eb6868b1eaf5691c4972de5e43b6f866779).
  The XML supplies one standing pose, four walking poses and four running
  poses. Its negative-X direction is mirrored for Pet3DS's right-facing base;
  128 × 128 frames are reduced to 32 × 32. Pose order and anchor registration
  are preserved; 60 Hz durations are quantized into 10 ms units.

These repository names identify distribution sources, not asserted artwork
authorship. Separate artwork author/license statements were not identified
in the inspected additional-source files. Hatsune Miku rights remain with
Crypton Future Media; the repositories' code/metadata do not grant Pet3DS
ownership of the character artwork. The earlier BYP Studio/Chaim attribution
applies to the Miku'n POP style and is not assumed for these different sheets.

## Kirby, Sonic, Mario and Zelda characters

Kirby, Sonic, Tails, Knuckles, Yoshi, Mario, Luigi and Link use the 32-pixel
skins distributed by [Super Mario War data](https://github.com/mmatyas/supermariowar-data/tree/1139d89ef7e38368536317afd7db54cea2488d5b/gfx/skins).
The pinned filenames preserve these community credit identifiers:

- **link901**: `link901_Tails.png`, `link901_Knuckles.png`.
- **FTG**: `FTG_Yoshi.png`.
- **sgraff**: `sgraff_Mario.png`, `sgraff_Luigi.png`.
- `Kirby.png`, `Sonic.png` and `Link.png`: the distributed Super Mario War
  assets do not include an individual creator identifier in these filenames.

The game sprites/characters retain their original rights: **HAL Laboratory /
Nintendo** for Kirby, **SEGA / Sonic Team** for Sonic, Tails and Knuckles, and
**Nintendo** for Mario, Luigi, Yoshi and Link. The data mirror and game code
licenses do not grant Pet3DS ownership of this artwork.

Pet3DS uses the skin format's first two side-facing poses for walking, a quiet
first-pose idle and faster walking for Run. The source game's pinned palette
restores the encoded skin colors and transparency. Limited palette overrides
give Kirby pink, Tails orange, Yoshi red shoes and Link a green tunic. The
sprite shapes are preserved. Frame timing is adapted to Pet3DS.

Waddle Dee uses the named `WaddleDeeWalk` sequence and enemy sheet from
[cstack/kirby-clone](https://github.com/cstack/kirby-clone/tree/14b88fecbde5fbb41521e555336bb00100da92bf).
Original Kirby artwork is credited to **HAL Laboratory / Nintendo**. The
source project hosts the sheet and Unity metadata; a separate sheet-ripper
credit was not identified there. Pet3DS verifies the two sprite IDs against
the animation file and rectangle metadata, reverses the source's left-facing
poses for the renderer's right-facing convention, restores orange/cream colors
and doubles the 16-pixel art with nearest-neighbor scaling. The animation's
pose order is retained with adapted timing.

## Digimon

Agumon and Gabumon use idle/walking frames from
[dannyphang/digimon-up-sprites](https://github.com/dannyphang/digimon-up-sprites/tree/4eaee71cc949953e45ce5a77564469ba93e36907).
The source describes this as a non-commercial fan project and credits the
artwork to **Bandai Namco**. Digimon character rights also belong to their
original rights holders, including **Akiyoshi Hongo / Toei Animation**.
This attribution does not relicense the game art under Pet3DS's code license.

All 13 idle and 13 walking frames are retained per character, in their supplied
order and shared registration. Pet3DS crops one common rectangle across both
actions, reduces it to fit 32 pixels with nearest-neighbor scaling and
thresholds edge alpha at 128 for RGBA5551. Source 62.5 ms timing is quantized
cumulatively into 10 ms units; Run accelerates walking. Attack/faint frames and
the source's profile text are not bundled. The source README is bundled as a
provenance/usage reference.

## Source records

Every downloaded XML, image and credit record is identified by URL and SHA-256
in `assets/characters/sources.json`. Source files remain in the ignored
`assets/characters/source/` directory. These character additions are included
in v1.0.5; their original rights remain separate from the code license.
# Aquarium and kawaii food

- **Fish bowl:** Blake Speers / Volcano of Bears, [Goldfish — 8-bit (ish) Sprite](https://opengameart.org/content/goldfish-8-bit-ish-sprite).
  The original `tinyfish.gif` preview retains all nine frames and their timing.
  The work offers CC0 and CC BY 4.0; Pet3DS uses the CC0 option and retains attribution.
- **Coral:** pezleha, [2D Pixelart corals!](https://opengameart.org/content/2d-pixelart-corals), CC0.
  Two 16×16 cells are cropped from the original `corals.png`.
- **Cupcake and sweet bun:** cwendeku, [Cute Food Sprites](https://opengameart.org/content/cute-food-sprites), CC0.
  The 16×16 cells are cropped from `food_sprites_0.png`. These artworks are static.

Source URLs and SHA-256 hashes are pinned in `sources.json`. Bowl, coral and food
stay in place, including with tilt enabled; no walking animation is fabricated.

## Doki Doki RPG

**Doki Doki RPG** artwork is by **Goldfang**, featuring Team Salvato's Monika,
Sayori, Natsuki and Yuri:

- [Walking sheet](https://www.deviantart.com/goldfang/art/Doki-Doki-RPG-Sprite-sheet-1-724085847)
- [Monika](https://www.deviantart.com/goldfang/art/Monika-Battle-Sprite-Sheet-724085956)
- [Sayori](https://www.deviantart.com/goldfang/art/Sayori-Sprite-Sheet-724086433)
- [Natsuki](https://www.deviantart.com/goldfang/art/Natsuki-Sprite-Sheet-724086344)
- [Yuri](https://www.deviantart.com/goldfang/art/Yuri-Sprite-Sheet-724088828)

Pet3DS uses the right-facing 48-pixel walking row and selected 64-pixel
side-view actor poses, mirrored into its right-facing convention. Cells are
reduced to 32 × 32 and aligned at the bottom. Natsuki's source has one extra
padding column outside the 576-pixel actor grid. All four provide Idle, Walk,
Run, Front step, Sleep, Celebrate, Guard, Dodge, Item, Hurt, Spell and Attack.
The last actions animate their supplied poses; they do not create a combat
system, item inventory or spell effects. Fixed actions animate in place.
Automatic movement can also choose sleep, celebration, front steps and item
poses. These RPG characters do not climb walls.

The public artist pages do not establish a separate formal artwork license.
The artwork retains its original rights and is not relicensed under Pet3DS's
GPL code license. Exact image URLs and SHA-256 hashes are pinned in
`sources.json`; only the selected images are included in generated assets.

## MC, Hinata and Sailor Moon

**MC** joins Doki Doki RPG, using Goldfang's
[MC Sprite Sheet](https://www.deviantart.com/goldfang/art/MC-Sprite-Sheet-724089724)
and the lower-left 48-pixel walking block of the already pinned world sheet.
It uses the same twelve actions and registration as the other Doki Doki RPG
characters. Doki Doki Literature Club character rights remain with Team Salvato;
Goldfang is credited for these fan-made RPG sprites.

**Hinata Hyuga** uses geminidrake's
[RPG Maker VX sprite](https://www.deviantart.com/geminidrake/art/RPG-Maker-VX-Sprite---Hinata-Hyuga-578298924),
featuring the outfit from **The Last**. The artist credits Masashi Kishimoto
for Hinata and identifies the work as an edited sprite, with hair/eye-color
inspiration credited on the linked source page. Original character and RPG
Maker-derived artwork retain their owners' rights.

**Sailor Moon / Usagi Tsukino, transformed** uses MangaHybrid's
[RPG Maker VX Sailor Moon sprites](https://www.deviantart.com/mangahybrid/art/RPG-Maker-VX-Sailor-Moon-Sprites---New-Version-380321407).
The source asks for attribution and references RPG Maker VX resources/tools.
Sailor Moon character rights belong to Naoko Takeuchi / PNP and associated
rights holders, including Toei Animation. Pet3DS crops only the first transformed
Scout block on the green matte at `(480, 21)`; civilian forms and the rest of the cast are not
exported into the catalogue or animation assets.

Hinata and Sailor Moon retain their 32 × 32 cells, with right-facing walking
row 2 and bottom-baseline alignment. The renderer mirrors this direction when
moving left. Each exposes Idle, Walk, Run, Front step and Back step. Run uses
faster walking; Front/Back step animate the respective source walking rows in
place. No attack/sleep sprites are invented. Sailor Moon's page matte is removed
for every exact green-matte pixel, including enclosed hair/arm pockets; costume
whites are preserved. Source URLs and image hashes are pinned in `sources.json`.
These artist pages do not establish a separate formal license for all derived
artwork; the sprites are not relicensed under Pet3DS's GPL code license.
