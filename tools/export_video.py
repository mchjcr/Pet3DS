"""Trim a real NTR capture and append Pet3DS's artist credits."""
import argparse
from pathlib import Path
import subprocess
import tempfile

ROOT = Path(__file__).resolve().parents[1]


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument('capture', type=Path)
    parser.add_argument('--start', type=float, default=0)
    parser.add_argument('--seconds', type=float)
    parser.add_argument('--output', type=Path, default=ROOT / 'build/videos/Pet3DS-demo.mp4')
    args = parser.parse_args()
    if args.start < 0 or (args.seconds is not None and args.seconds <= 0):
        parser.error('Start must be nonnegative and duration positive')
    if not args.capture.is_file():
        parser.error('Capture file does not exist')
    credits = ROOT / 'build/videos/credits.mp4'
    if not credits.is_file():
        parser.error('The prepared credits clip is missing')
    args.output.parent.mkdir(parents=True, exist_ok=True)
    with tempfile.TemporaryDirectory(prefix='pet3ds-video-') as directory:
        temp = Path(directory)
        clip = temp / 'capture.mp4'
        command = ['ffmpeg', '-hide_banner', '-loglevel', 'error', '-nostdin', '-y',
                   '-ss', str(args.start), '-i', str(args.capture.resolve())]
        if args.seconds is not None:
            command += ['-t', str(args.seconds)]
        command += ['-an', '-vf', 'scale=800:976:flags=neighbor,fps=12', '-c:v', 'libx264',
                    '-preset', 'veryfast', '-crf', '18', '-pix_fmt', 'yuv420p', str(clip)]
        subprocess.run(command, check=True)
        manifest = temp / 'concat.txt'
        # Only generated paths are placed in the concat manifest.
        staged_credits = temp / 'credits.mp4'
        staged_credits.write_bytes(credits.read_bytes())
        manifest.write_text("file 'capture.mp4'\nfile 'credits.mp4'\n")
        subprocess.run(['ffmpeg', '-hide_banner', '-loglevel', 'error', '-nostdin', '-y',
                        '-f', 'concat', '-safe', '0', '-i', str(manifest), '-an',
                        '-c:v', 'libx264', '-preset', 'veryfast', '-crf', '18',
                        '-pix_fmt', 'yuv420p', '-movflags', '+faststart', str(args.output.resolve())], check=True)
    print(args.output.resolve())


if __name__ == '__main__':
    main()
