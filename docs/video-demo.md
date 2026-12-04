# Pet3DS video

The three-pet test passed on hardware. The ×2 size is being tested. Once that
result is confirmed, a demonstration can be recorded directly from the console.

Open BootNTR Selector, choose NTR 3.6, and return to HOME. The receiver connects
to the console IP address on TCP port `8000` and receives both screens on UDP port 8001. On the
development Mac:

```sh
.venv/bin/python tools/capture_ntr.py --host <console-ip> --start --seconds 90 --video --output build/captures/demo
```

The capture combines both screens at 12 fps and 800×976 pixels. Nearest-neighbor
scaling preserves the sprites' appearance. NTR does not capture audio.

The demonstration can show HOME with three pets at ×2 size, a natural sequence
of swipes and climbing, the Pet3DS UI preview, and a return to HOME. Perform
these actions on the console while recording its screens. If an animation is
missing from a take, record another take and choose the moments that show it.

The credits card is prepared at `build/videos/credits.mp4`, listing the artists
of the cats and dog selected for this project. To trim a real capture and append
the credits:

```sh
.venv/bin/python tools/export_video.py build/captures/demo/pet3ds-raw.mp4 --seconds 45
```

The result is saved to `build/videos/Pet3DS-demo.mp4`. Before sharing it, check
that both screens, the pets, and the demonstrated controls are visible.
