"""Capture both real 3DS screens for Pet3DS demos via NTR 3.6.

Adapted from the local Laucher3DS capture tool.
"""

import argparse
from io import BytesIO
import json
from pathlib import Path
import socket
import struct
import subprocess
import time

from PIL import Image


def start_stream(host, quality):
    # NTR debugger packet: magic, sequence, type, command, 16 arguments, data size.
    # Remoteplay is command 901. Balance both screens and limit bandwidth to 10Mbps.
    arguments = [0x101, quality, 10 * 1024 * 1024 // 8] + [0] * 13
    packet = struct.pack("<21I", 0x12345678, 3000, 0, 901, *arguments, 0)
    with socket.create_connection((host, 8000), timeout=5) as connection:
        connection.sendall(packet)
    time.sleep(3)
    # NTR starts the sender when the debugger client reconnects after remoteplay.
    with socket.create_connection((host, 8000), timeout=5):
        pass


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--host", required=True, help="Console IP address")
    parser.add_argument("--start", action="store_true")
    parser.add_argument("--seconds", type=float, default=15)
    parser.add_argument("--quality", type=int, default=75)
    parser.add_argument("--record-bottom", action="store_true",
                        help="Save an eight-fps GIF of the lower screen for animation checks")
    parser.add_argument("--video", action="store_true",
                        help="Record both screens to an 800x976 H.264 MP4 using ffmpeg")
    parser.add_argument("--output", type=Path, default=Path(__file__).resolve().parents[1] / "build/captures")
    args = parser.parse_args()
    if not 1 <= args.quality <= 100 or args.seconds <= 0:
        parser.error("Quality must be 1–100 and duration must be positive")
    args.output.mkdir(parents=True, exist_ok=True)
    udp = socket.socket(socket.AF_INET, socket.SOCK_DGRAM)
    udp.setsockopt(socket.SOL_SOCKET, socket.SO_RCVBUF, 4 * 1024 * 1024)
    udp.bind(("0.0.0.0", 8001))
    udp.settimeout(0.5)
    if args.start:
        start_stream(args.host, args.quality)
    frames = {}
    latest = {}
    counts = {"top": 0, "bottom": 0}
    packets = 0
    started = time.monotonic()
    saved_at = 0
    recorded, last_recorded = [], 0
    encoder, encoder_log = None, None
    video_frames, next_video_frame = 0, None
    if args.video:
        encoder_log = (args.output / "video-encoder.log").open("wb")
        encoder = subprocess.Popen([
            "ffmpeg", "-hide_banner", "-loglevel", "error", "-nostdin", "-y",
            "-f", "rawvideo", "-pixel_format", "rgb24", "-video_size", "400x488",
            "-framerate", "12", "-probesize", "32", "-analyzeduration", "0", "-i", "pipe:0", "-an",
            "-vf", "scale=800:976:flags=neighbor", "-c:v", "libx264", "-preset", "veryfast",
            "-tune", "zerolatency", "-threads", "2",
            "-crf", "18", "-pix_fmt", "yuv420p", "-movflags", "+faststart",
            str(args.output / "pet3ds-raw.mp4"),
        ], stdin=subprocess.PIPE, stderr=encoder_log)
    started = time.monotonic()
    while time.monotonic() - started < args.seconds:
        try:
            data, peer = udp.recvfrom(2048)
        except socket.timeout:
            continue
        if peer[0] != args.host or len(data) < 5:
            continue
        packets += 1
        frame, flags, format_, index = data[:4]
        if format_ != 2:
            continue
        screen = "top" if flags & 1 else "bottom"
        key = screen, frame
        now = time.monotonic()
        entry = frames.setdefault(key, {"parts": {}, "last": None, "time": now})
        entry["parts"][index] = data[4:]
        if flags & 0x10:
            entry["last"] = index
        last = entry["last"]
        if last is not None and all(i in entry["parts"] for i in range(last + 1)):
            jpeg = b"".join(entry["parts"][i] for i in range(last + 1))
            del frames[key]
            try:
                image = Image.open(BytesIO(jpeg)).convert("RGB")
                expected = (240, 400 if screen == "top" else 320)
                if image.size != expected:
                    continue
                latest[screen] = image.transpose(Image.Transpose.ROTATE_90)
            except (OSError, ValueError):
                continue
            counts[screen] += 1
            if encoder and len(latest) == 2:
                combined_video = Image.new("RGB", (400, 488), (20, 20, 20))
                combined_video.paste(latest["top"], (0, 0))
                combined_video.paste(latest["bottom"], (40, 248))
                if next_video_frame is None:
                    next_video_frame = now
                while next_video_frame <= now:
                    encoder.stdin.write(combined_video.tobytes())
                    video_frames += 1
                    next_video_frame += 1 / 12
            if args.record_bottom and screen == "bottom" and now - last_recorded >= .12:
                recorded.append(latest[screen].copy())
                last_recorded = now
            if now - saved_at >= 0.5 and len(latest) == 2:
                for name, image in latest.items():
                    image.save(args.output / f"latest-{name}.png")
                combined = Image.new("RGB", (400, 488), (20, 20, 20))
                combined.paste(latest["top"], (0, 0))
                combined.paste(latest["bottom"], (40, 248))
                combined.save(args.output / "latest-both.png")
                saved_at = now
        frames = {key: entry for key, entry in frames.items() if now - entry["time"] < 2}
    udp.close()
    if encoder:
        encoder.stdin.close()
        if encoder.wait(timeout=30) != 0:
            raise RuntimeError("Video encoding failed; see video-encoder.log")
        encoder_log.close()
    result = {"host": args.host, "packets": packets, "frames": counts,
              "duration_seconds": time.monotonic() - started}
    if args.video:
        result["video_frames"] = video_frames
        result["video_duration_seconds"] = video_frames / 12
    (args.output / "capture.json").write_text(json.dumps(result, indent=2) + "\n")
    if recorded:
        recorded[0].save(args.output / "recording-bottom.gif", save_all=True,
                         append_images=recorded[1:], duration=125, loop=0)
    print(json.dumps(result))
    if not all(counts.values()):
        raise SystemExit("No complete frames received from both screens")
    print(args.output / "latest-both.png")


if __name__ == "__main__":
    main()
