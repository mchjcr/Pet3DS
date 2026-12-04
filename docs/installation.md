# Installation

Pet3DS requires a New Nintendo 3DS with Luma3DS, Homebrew Launcher, and HOME USA
title `0004003000008F02`, version `30720`. Enable **Enable game patching** in
Luma's configuration: hold SELECT while turning on the console, enable the
setting, and press START to save.

## Download on the console

Install [Universal-Updater](https://universal-team.net/projects/universal-updater)
if it is not already available. Open Universal-Updater, go to **Settings → Select
UniStore**, and press **Y** or tap the QR/add button. Scan this QR, add the
Pet3DS store, select Pet3DS, and choose **Install Pet3DS (.3dsx)**.

![Scan in Universal-Updater to download Pet3DS](images/download-qr.png)

The QR points to the project's UniStore:
<https://raw.githubusercontent.com/mchjcr/Pet3DS/main/distribution/Pet3DS.unistore>.
It downloads the release's app, Homebrew Launcher metadata, and credits. Future
releases can be downloaded by updating the Pet3DS store. This QR is for
Universal-Updater; FBI's QR installer expects a `.cia` file.

## Download on a computer

Download the ZIP from the [latest release](https://github.com/mchjcr/Pet3DS/releases/latest)
and extract it to the SD card root. The app files should be:

```text
/3ds/Pet3DS-UI/Pet3DS-UI.3dsx
/3ds/Pet3DS-UI/Pet3DS-UI.smdh
/3ds/Pet3DS/PET-CREDITS.txt
```

You can also download the `.3dsx` and `.smdh` individually and copy them into
`/3ds/Pet3DS-UI/`. `SHA256SUMS.txt` contains checksums for the release files.

## Apply pets to HOME

Open **Pet3DS** in Homebrew Launcher. Choose pets in **Catalog**, configure them,
and tap **Add**. Tap **Apply**, wait for the completion message, and restart the
console. The app installs the engine, patch, and resources automatically when
you apply your selection. Opening the app alone does not change HOME.

To restore the original HOME Menu, tap **Stock** and restart. Your selection is
kept so you can apply it again later. Configuration and recovery files are in
`/3ds/Pet3DS/`; keep that directory when updating the app. Updating the app does
not replace the active HOME patch until you tap **Apply** again.
