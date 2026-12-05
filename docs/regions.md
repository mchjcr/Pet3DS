# Region availability and progress

> **v1.0.3 is temporarily withdrawn** after a reported SD saving failure.
> Public CIA/3DSX downloads and existing QR codes currently provide v1.0.2,
> which supports USA HOME only. The v1.0.3 availability below describes the
> withdrawn build pending investigation.

Pet3DS v1.0.3 detects the running HOME Menu and checks its installed title and
version. **HOME → Region** also allows manual selection. A manual choice that
conflicts with the detected HOME is rejected.

| Region | HOME title | Supported version | Available in v1.0.3 | Progress / remaining work |
| --- | --- | --- | --- | --- |
| USA | `0004003000008F02` | 30720 | Pets, battery percentage, or both | New battery combination awaits console testing |
| EUR / AUS | `0004003000009802` | 29696 | Pets or battery percentage separately | Combining both remains pending; executable padding is insufficient |
| JPN | `0004003000008202` | 31745 | Pets, battery percentage, or both | Regional engine and battery combination await console testing |
| KOR | `000400300000A902` | — | Region recognition and Stock restoration | Preparation: detection implemented; patch profile and hardware tests pending |
| CHN | `000400300000B102` | — | Region recognition and Stock restoration | Preparation: detection implemented; patch profile and hardware tests pending |
| TWN | `000400300000B202` | — | Region recognition and Stock restoration | Preparation: detection implemented; patch profile and hardware tests pending |

KOR, CHN and TWN do not yet have installable pet or battery patches. Their
recognition does not mean a USA/EUR/JPN patch can be used on them. No release
date is committed for the pending profiles. Other HOME versions also require
their own verified profiles.

The new USA battery, EUR and JPN implementations passed desktop installer,
region detection and ARM execution checks. Console confirmation of these new
functions is still pending. Existing hardware confirmations cover earlier USA
pet builds, including Old and New 3DS models.

Battery percentage replaces the date in the top-screen HUD. In USA/JPN, enable
**Battery percentage** and **Pets in HOME**, then Apply and restart. In EUR,
enable only one; enabling both is rejected before replacing the active patch.
An empty pet list or **Pets in HOME: Off** allows battery-only installation.

## Existing QR codes

Both existing QR destinations remain unchanged:

- FBI CIA: <https://github.com/mchjcr/Pet3DS/releases/latest/download/Pet3DS.cia>
- Universal-Updater store: <https://raw.githubusercontent.com/mchjcr/Pet3DS/main/distribution/Pet3DS.unistore>

The CIA asset retains the name `Pet3DS.cia`. The UniStore remains at its existing
path and points to the new version's 3DSX, metadata and credits. Printed QR
codes and saved copies continue to work. Existing release assets remain
available at their versioned URLs.
