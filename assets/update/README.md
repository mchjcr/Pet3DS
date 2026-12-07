# Updater dependencies

TLS uses Mbed TLS **3.6.5**, Apache-2.0, from the official Mbed-TLS GitHub tag.
`tools/setup_update_tls.py` pins the source SHA-256, builds it under `build/tls/`,
and changes only platform configuration for 3DS clocks, RNG and sockets.
`MBEDTLS-LICENSE.txt` is copied into RomFS and retained in release archives.

`cacert.pem` is the Mozilla CA bundle distributed by
[curl](https://curl.se/docs/caextract.html), fetched December 6, 2026.
SHA-256: `e356a5219f234da64b8589947e3a6f1ed9fc0906358c8d354d804bf3c0ff2f12`.
The included CA data uses Mozilla's MPL-2.0 terms. Certificates and hostnames
are checked; no insecure TLS fallback is enabled. The console date must be correct.

Refresh this bundle from the official source when maintaining future releases.

The release API JSON tokenizer is jsmn by Serge Zaitsev, MIT licensed, pinned to
commit `25647e692c7906b96ffd2b05ca54c097948e879c`. Its header SHA-256 is
`c04533e9181e1e33baceb0f55ac449b05145bb936e8c68cc77dfe0d8277514fb`.
The license is preserved in the vendored header and `JSMN-LICENSE.txt` in RomFS.

Update threading, runtime stack sizing and dynamic installation buffers were
reviewed against 3dsDL commit `2dd1f19626807474fcd9277b4200ba18d918de6f`.

Gzip update decompression uses **zlib 1.4**, under the zlib license. Its official
release archive is pinned in `tools/setup_update_gzip.py`:
<https://github.com/madler/zlib/releases/download/v1.4/zlib-1.4.tar.gz>.
SHA-256: `02dd159783677a749c04adbdd02b55b8a2bcc7e054f51b76b549199a916ad584`.
Only the inflate/checksum support objects are linked; no archive filenames are
used for extraction. The license is retained in `ZLIB-LICENSE.txt`, RomFS and
release ZIPs. Compressed and reconstructed executable hashes are both verified.

LZ4 frame transport uses **LZ4 1.10.0**, BSD-2-Clause, from the official tag
<https://github.com/lz4/lz4/tree/v1.10.0>. `tools/setup_update_lz4.py` pins its
source archive SHA-256 to
`537512904744b35e232912055ccf8ec66d768639ff3abe5788d90d792ec5f48b`.
The unmodified library license is retained in `LZ4-LICENSE.txt`, RomFS and ZIPs.
The host packer uses HC level 9, 64 KiB linked blocks, original content size,
block checksums and a content checksum. The console uses the standard fast
frame decoder, bounds its supported block size and verifies both SHA-256 hashes.

The 256 KiB input/grouped-write buffers, file preallocation, 20 FPS progress
rendering, temporary New 3DS CPU/L2 boost and optional core 2 worker were
reviewed against 3dsDL's `core/zip.cpp`, `core/archive_writer.cpp`,
`app/tasks.cpp` and `app/main.cpp` at the pinned commit above. Pet3DS implements
these changes independently; no 3dsDL source is redistributed.
