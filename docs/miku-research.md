# Miku source and adaptation

Miku is now included in the local development catalogue. See
[character behavior and validation](characters.md) and
[bundled artwork credits](../assets/characters/CREDITS.md).

The local catalogue now offers three styles: **Miku'n POP**, **Retro** from
magonxesp/Miku and **Shimeji** from AlexanderGracetantiono/Shimeji-Miku-V2.
All three have directional movement. The Retro source provides eight running
poses; Shimeji provides distinct walking/running sequences. The source files,
metadata and hashes are pinned in `assets/characters/sources.json`.

![The three selectable Miku styles](images/miku-styles-preview.png)

The recommended candidate is the pixel artwork distributed by
[MikuPet](https://github.com/CharlesWiiFlowers/MikuPet/tree/2976ad7085c38baf671fa4667046833b3872fa08/assets/characters/miku),
originally from **Miku'n POP**, by **BYP Studio and Chaim Videogames**.
It preserves Miku's silhouette and twin tails at Pet3DS's native 32 × 32 size.

The downloaded source contains 20 idle frames and three walking frames for each
direction, with 100 ms frame durations. Cropping the original 64 × 100 cells to
the common rectangle `(0, 36, 64, 100)` and reducing by exactly two with
nearest-neighbor scaling produces 32 × 32 frames with binary transparency.
This fits the existing frame budget. Only those supplied actions are confirmed;
running could reuse walking with faster timing, as the current characters do.

A frame from
[MikuShimeji](https://github.com/HayasakaAi-0204/MikuShimeji/tree/79eb0468b84c357553c9498c8674163f32509009)
was also compared. Its visible artwork occupies about 530 × 510 pixels and loses
more detail when reduced to 32 pixels. No artwork license was established for
that sample.

## Attribution

- Artwork: BYP Studio and Chaim Videogames, Miku'n POP.
- Original sheet: [The Spriters Resource](https://www.spriters-resource.com/pc_computer/mikunpop/sheet/46493/).
- Animation files: Charles Flowers / MikuPet, pinned at commit `2976ad7085c38baf671fa4667046833b3872fa08`.
- Attribution reference: [MikuCodexPet](https://github.com/vkostyanetsky/MikuCodexPet/blob/c50f9ce25b1260dd8685eb15f25d05a8015779ae/ATTRIBUTION.md).
- Character: Hatsune Miku © Crypton Future Media, INC.

[Chaim Vester's public reply on the game's official page](https://chaim-videogames.itch.io/mikun-pop#post-15508543)
allows sprite reuse and requests credit. This is an informal artist statement;
it does not establish a formal license or speak for BYP Studio. MikuPet's GPL
license for code and metadata does not relicense the artwork. Preserve these
distinctions and the source credits when preparing an integration.

## Local samples

The ignored `build/miku-research/` directory contains the downloaded files,
`sources.json` with URLs and SHA-256 hashes, a verified `fit-report.json`,
32-pixel strips, animated previews and `miku-options-preview.png`.
The samples record the initial research. Production assets now use the pinned
files in `assets/characters/sources.json` and the conversion in
`tools/character_assets.py`; no public release has been created for the addition.
