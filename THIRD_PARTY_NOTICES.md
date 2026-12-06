# Third-party notices

Pet3DS uses code, behavior references, and artwork from
[VS Code Pets](https://github.com/tonybaloney/vscode-pets), pinned to commit
`c9ed4f736bda011f361e052e252b947928501d68`.

The upstream code is MIT licensed. Its license is preserved at
`assets/vscode-pets/LICENSE`. Artwork has separate terms; the code license does
not replace the artists' licenses or grant rights to Nintendo resources.

Artist credits are preserved at `assets/vscode-pets/CREDITS.md` and are included
in each release as `PET-CREDITS.txt`. Individual notices include the dog artwork
license at `assets/native-dog/license.txt` and
`assets/vscode-pets/media/dog/license.txt`. The upstream cat distribution notice
is preserved at `assets/vscode-pets/media/README.md`.

Release builds contain processed sprites and a HOME template derived from
Nintendo HOME USA version 30720 resources. These resources retain their owners'
rights. Nintendo originals and locally imported source sprites are excluded
from the source repository. Building locally requires supplying compatible
original files and the VS Code Pets extension assets as described in the README.

Battery support is based on [R-YaTian/3ds-battery-patches](https://github.com/R-YaTian/3ds-battery-patches),
release r9, with credits to nowrep, LittleFIve233, Trademarked69, James-Makoto
and R-YaTian. Its MIT license (David Rosca, 2017) is preserved in
`assets/battery/LICENSE.md`, bundled in RomFS, and installed with the battery patch.
Pet3DS changes its negative syscall error fallback to retain the cached percentage.
HUD/font/exheader resources retain their original owners' rights and remain
outside the source repository. The build verifies the upstream archive hashes.

Regional IDs and customization references were checked against
[AromaKitsune's guide source](https://github.com/AromaKitsune/aromakitsune.github.io/blob/master/pages/3DS-Home-Menu-UI-Layout-Customization.md),
[AromaKitsune's battery links](https://aromakitsune.github.io/3DS-Custom-Home-Menu-UI),
and [Axities' guide](https://axities.github.io/). Original HOME resources are
fetched through the public CDN documented in [3DNUS](https://github.com/wyatt8740/3DNUS).

The local additional-character catalogue uses Pokemon sprites from pinned
[PMDCollab/SpriteCollab](https://github.com/PMDCollab/SpriteCollab), credited to
CHUNSOFT, Emboarger for the selected Gengar additions and Emmuffin for Lucario's
Pose/Nod, plus community contributions credited to baronessfaron, JFain, G〜
and Reimu_needs_$$$ in the original character records, and Golden Sun Djinn
artwork from the sheet mirrored by [TheAXPerience's GoldenSunDjinnGuide](https://github.com/TheAXPerience/GoldenSunDjinnGuide)
and earlier [Golden Sun Universe](https://goldensunwiki.net/) sources, credited to
Camelot/Nintendo. Their original rights remain separate from Pet3DS code.
Hatsune Miku uses Miku'n POP artwork credited to BYP Studio and Chaim Videogames,
via Charles Flowers's MikuPet; the character belongs to Crypton Future Media.
MikuPet's code/metadata license does not relicense the third-party artwork.
Additional Retro and Shimeji Miku styles come from magonxesp/Miku and
AlexanderGracetantiono/Shimeji-Miku-V2. These are distribution sources;
separate artwork authorship/license statements were not identified there.
Original character/artwork rights remain separate from Pet3DS code.
Kirby, Sonic, Mario and Zelda additions use skins mirrored by Super Mario War
data, with filename credits to link901, FTG and sgraff where identified; Waddle
Dee uses cstack/kirby-clone's named walking sequence. Original character/game
art remains credited to HAL Laboratory/Nintendo and SEGA/Sonic Team.
Agumon/Gabumon use dannyphang/digimon-up-sprites, whose source credits the
artwork to Bandai Namco. Original Digimon rights are retained. These source
projects' code licenses do not relicense their game-derived artwork.
See [additional character notices](assets/characters/CREDITS.md) for source
terms, attribution and adaptations. Full selected SpriteCollab credit records
are included in generated `PET-CREDITS.txt`; original source files are excluded
from Git and verified by the pinned hashes in `assets/characters/sources.json`.
