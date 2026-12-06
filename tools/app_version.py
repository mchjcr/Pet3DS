"""Read the version shared with the C application."""

import argparse
from pathlib import Path
import re

ROOT = Path(__file__).resolve().parents[1]


def app_version():
    text = (ROOT / "include/app_version.h").read_text()
    match = re.search(r'^#define PET3DS_VERSION "(\d+\.\d+\.\d+(?:-[A-Za-z0-9.-]+)?)"$', text, re.MULTILINE)
    if not match:
        raise ValueError("Invalid PET3DS_VERSION in include/app_version.h")
    return match[1]


def numeric_version():
    return app_version().split("-", 1)[0]


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--display", action="store_true")
    parser.add_argument("--numeric", action="store_true")
    args = parser.parse_args()
    print(numeric_version() if args.numeric else app_version())


if __name__ == "__main__":
    main()
