# Pet3DS video

Record a real console session using BootNTR and the capture helper below.
Dedicated ×2-size hardware coverage remains pending; demonstrate only the
selection and behavior verified for the recording.

Open BootNTR Selector, choose NTR 3.6, and return to HOME. The receiver connects
to the console IP address on TCP port `8000` and receives both screens on UDP port 8001. On the
development Mac:

```sh
.venv/bin/python tools/capture_ntr.py --host <console-ip> --start --seconds 90 --video --output build/captures/demo
```

The capture combines both screens at 12 fps and 800×976 pixels. Nearest-neighbor
scaling preserves the sprites' appearance. NTR does not capture audio.

The demonstration can show HOME with up to three pets, a natural sequence
of swipes and climbing, the Pet3DS UI preview, and a return to HOME. Perform
these actions on the console while recording its screens. If an animation is
missing from a take, record another take and choose the moments that show it.

The export helper requires a separately prepared `build/videos/credits.mp4`
with credits for the pets shown, matching 800×976 at 12 fps. This clip is a local
input, not generated or included by the repository. With that input available,
trim a real capture and append the credits:

```sh
.venv/bin/python tools/export_video.py build/captures/demo/pet3ds-raw.mp4 --seconds 45
```

The result is saved to `build/videos/Pet3DS-demo.mp4`. Before sharing it, check
that both screens, the pets, and the demonstrated controls are visible.
