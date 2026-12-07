# Region compatibility

Pet3DS detects the running HOME Menu and checks its installed title/version.
**HOME → Region** also allows manual selection; a choice conflicting with the
detected HOME is rejected. Other HOME versions need their own verified profile.

| Region | HOME title | Version | Available features |
| --- | --- | --- | --- |
| USA | `0004003000008F02` | 30720 | Pets, battery percentage, or both |
| EUR / AUS | `0004003000009802` | 29696 | Pets or battery percentage separately |
| JPN | `0004003000008202` | 31745 | Pets, battery percentage, or both |
| KOR | `000400300000A902` | — | Region recognition and Stock restoration only |
| CHN | `000400300000B102` | — | Region recognition and Stock restoration only |
| TWN | `000400300000B202` | — | Region recognition and Stock restoration only |

EUR lacks executable padding for both engines; enabling both is rejected before
replacing the active patch. KOR, CHN and TWN do not yet have pet/battery profiles.
Recognition/restoration support does not make another region's patch compatible.
No release date is committed for additional profiles or EUR combined mode.

Battery percentage replaces the date in HOME's top-screen HUD. An empty pet
list or **Pets in HOME: Off** permits battery-only installation. Battery-code
changes require **Apply** and a console restart.

The USA/EUR/JPN profiles pass desktop/ARM checks. USA pet rendering and pet-only
reload with battery enabled were confirmed with the v1.0.8 development CIA on
Luma 13.5; separate EUR/JPN console tests remain pending. See
[validation status](https://github.com/mchjcr/Pet3DS/blob/main/docs/validation.md#hardware-status).

FBI and Universal-Updater QR URLs remain stable across releases:

- CIA: <https://github.com/mchjcr/Pet3DS/releases/latest/download/Pet3DS.cia>
- UniStore: <https://raw.githubusercontent.com/mchjcr/Pet3DS/main/distribution/Pet3DS.unistore>
