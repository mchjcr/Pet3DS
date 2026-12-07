# Character candidates and directional artwork

These samples preserve source research and future candidates. Miku, Charmander,
Vulpix, Riolu and Lucario are already included. Jigglypuff, Snorlax, Mew and
Mudkip remain research options.

## Golden Sun Djinns

![Djinn source samples and viewing angles](images/djinn-options.png)

The following Golden Sun Universe files were inspected during the initial
research. A complete directional sheet was subsequently found in
[TheAXPerience's GoldenSunDjinnGuide](https://github.com/TheAXPerience/GoldenSunDjinnGuide/blob/f61b0688b253fa187f0b25be62bce10fc3655002/goldensunguide/public/assets/Game%20Boy%20Advance%20-%20Golden%20Sun%202%20The%20Lost%20Age%20-%20Djinns.png)
and now supplies all four Djinn profiles.

![Current directional Djinn profiles](images/djinn-directional-preview.png)

| Element / character | Source sample | Assessment |
| --- | --- | --- |
| Venus / Flint | [VenusDjinniGif.gif](https://goldensunwiki.net/wiki/File:VenusDjinniGif.gif) | Front-facing; unsuitable for lateral walking |
| Mars / Forge | [MarsDjinniGif.gif](https://goldensunwiki.net/wiki/File:MarsDjinniGif.gif) | Three-quarter battle view; not a side-walking sequence |
| Jupiter / Gust | [JupiterDjinniGif.gif](https://goldensunwiki.net/wiki/File:JupiterDjinniGif.gif) | Three-quarter battle view |
| Jupiter / Gust | [DjinnDDIconGust.gif](https://goldensunwiki.net/wiki/File:DjinnDDIconGust.gif) | Side-facing animated icon; possible lateral hover candidate |
| Mercury / Fizz | [MercuryDjinniGif.gif](https://goldensunwiki.net/wiki/File:MercuryDjinniGif.gif) | Three-quarter battle view; not a side-walking sequence |

The four `DjinniGif` files are 64 × 64, four-frame elemental battle images.
They are examples of each element, not unique character-specific walking sets.
The compared Dark Dawn Flint and Forge icons are frontal, and no Fizz icon was
returned in the wiki's Dark Dawn icon listing. Gust's icon is 21 × 23 with three
frames. Original artwork is credited to Camelot / Nintendo via Golden Sun
Universe; its image policy does not relicense the game artwork.

These initial GIF/icon candidates are not used in the current installed
profiles. Current Djinns use side-facing overworld poses and directional
movement, documented in [character behavior](characters.md).

## Pokemon alternatives from SpriteCollab

![Confirmed right-facing Pokemon walking frames](images/pokemon-options.png)

The pinned [PMDCollab/SpriteCollab](https://github.com/PMDCollab/SpriteCollab/tree/0d043511a4595bfe97ff708da65ebec34eb1eccc)
catalogue has confirmed right-facing walking rows for these candidates:

| Character | Source directory | Walk frames |
| --- | --- | --- |
| Charmander | [0004](https://github.com/PMDCollab/SpriteCollab/tree/0d043511a4595bfe97ff708da65ebec34eb1eccc/sprite/0004) | 4 |
| Vulpix | [0037](https://github.com/PMDCollab/SpriteCollab/tree/0d043511a4595bfe97ff708da65ebec34eb1eccc/sprite/0037) | 5 |
| Jigglypuff | [0039](https://github.com/PMDCollab/SpriteCollab/tree/0d043511a4595bfe97ff708da65ebec34eb1eccc/sprite/0039) | 5 |
| Snorlax | [0143](https://github.com/PMDCollab/SpriteCollab/tree/0d043511a4595bfe97ff708da65ebec34eb1eccc/sprite/0143) | 4 |
| Mew | [0151](https://github.com/PMDCollab/SpriteCollab/tree/0d043511a4595bfe97ff708da65ebec34eb1eccc/sprite/0151) | 6 |
| Mudkip | [0258](https://github.com/PMDCollab/SpriteCollab/tree/0d043511a4595bfe97ff708da65ebec34eb1eccc/sprite/0258) | 6 |
| Riolu | [0447](https://github.com/PMDCollab/SpriteCollab/tree/0d043511a4595bfe97ff708da65ebec34eb1eccc/sprite/0447) | 4 |
| Lucario | [0448](https://github.com/PMDCollab/SpriteCollab/tree/0d043511a4595bfe97ff708da65ebec34eb1eccc/sprite/0448) | 4 |

Samples use row 2 from each `Walk-Anim.png`, scaled to fit 32 pixels with
nearest-neighbor interpolation. The original per-character `credits.txt` files
were checked; the selected Walk artwork is credited to CHUNSOFT. Other actions
may have additional community contributors and need their own credit review
when integrated. The inspected tracker contains no named Golden Sun Djinn
entries, so it does not supply the missing four-character Djinn set.

## Integrated Miku

![Miku idle and both walking directions](images/miku-preview.png)

Miku's Miku'n POP implementation uses the right-facing walk from MikuPet, mirrored
by Pet3DS for leftward movement. It retains 20 idle frames and three walking
frames; Run accelerates walking. See [the source review](miku-research.md) and
[bundled credits](../assets/characters/CREDITS.md) for BYP Studio, Chaim
Videogames, Charles Flowers and Crypton Future Media attribution.

Source downloads and supplementary reports for the candidate research remain
in the ignored `build/djinn-research/` directory. The candidate sheets are not
included in the app's RomFS.
