"""Upload the tested crash-fix package; retain Luma's current boot settings."""
from datetime import datetime, timezone
from ftplib import FTP, error_perm, error_temp
from hashlib import sha256
from io import BytesIO
import json
import argparse
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]
parser = argparse.ArgumentParser(description=__doc__)
parser.add_argument('--host', required=True, help='Console FTP host')
parser.add_argument('--port', type=int, default=5000)
parser.add_argument('--selection', type=Path, default=ROOT / 'build/crash-diagnostics/latest/pets.cfg')
args = parser.parse_args()
selection = args.selection.resolve()
STAMP = datetime.now(timezone.utc).strftime('%Y%m%dT%H%M%SZ')
RECORD = ROOT / 'build' / ('ftp-crash-fix-' + STAMP)
RECORD.mkdir(parents=True)
ftp = FTP()
ftp.connect(args.host, args.port, timeout=30)
ftp.login()
receipt = {'host': f'{args.host}:{args.port}', 'timestamp_utc': STAMP, 'files': []}

def exists(path):
    try:
        ftp.cwd(path)
        ftp.cwd('/')
        return True
    except (error_perm, error_temp):
        return False

def file_exists(path):
    parent = str(Path(path).parent)
    return Path(path).name in {Path(p).name for p in ftp.nlst(parent)}

def mkdir(path):
    prefix = ''
    for component in path.strip('/').split('/'):
        prefix += '/' + component
        if not exists(prefix):
            ftp.mkd(prefix)

def read(path):
    output = BytesIO()
    ftp.retrbinary('RETR ' + path, output.write, blocksize=65536)
    return output.getvalue()

def upload(local, remote):
    mkdir(str(Path(remote).parent))
    digest = sha256(local.read_bytes()).hexdigest()
    if file_exists(remote) and sha256(read(remote)).hexdigest() == digest:
        receipt['files'].append({'local': str(local), 'remote': remote,
                                 'bytes': local.stat().st_size, 'sha256': digest})
        print('Verified existing staged file', remote, flush=True)
        return
    with local.open('rb') as stream:
        ftp.storbinary('STOR ' + remote, stream, blocksize=65536)
    actual = sha256(read(remote)).hexdigest()
    if digest != actual:
        raise RuntimeError('FTP hash mismatch: ' + remote)
    receipt['files'].append({'local': str(local), 'remote': remote,
                             'bytes': local.stat().st_size, 'sha256': digest})
    print('Verified', remote, local.stat().st_size, flush=True)

try:
    config = read('/luma/config.ini')
    (RECORD / 'luma-config-before.ini').write_bytes(config)
    receipt['game_patching_enabled'] = b'enable_game_patching = 1' in config
    app = '/3ds/Pet3DS-UI'
    mkdir(app)
    upload(ROOT / 'Pet3DS-UI.3dsx', app + '/Pet3DS-UI.3dsx.pending')
    upload(ROOT / 'Pet3DS-UI.smdh', app + '/Pet3DS-UI.smdh.pending')
    for name in ['Pet3DS-UI.3dsx', 'Pet3DS-UI.smdh']:
        # Preserve any app that appeared since the initial inspection.
        if file_exists(app + '/' + name):
            ftp.rename(app + '/' + name, app + '/' + name + '.previous-' + STAMP)
        ftp.rename(app + '/' + name + '.pending', app + '/' + name)

    mkdir('/3ds/Pet3DS')
    if not file_exists('/3ds/Pet3DS/pets.cfg'):
        upload(selection,
               '/3ds/Pet3DS/pets.cfg')
        receipt['selection_restored'] = True
    else:
        previous = read('/3ds/Pet3DS/pets.cfg')
        (RECORD / 'pets-before.cfg').write_bytes(previous)
        if previous != selection.read_bytes():
            raise RuntimeError('Selection changed on device; package activation stopped')

    stage = '/luma/titles/Pet3DS-crash-fix-' + STAMP
    mkdir(stage)
    package = ROOT / 'build/crash-diagnostics/fixed-selection'
    for relative in ['code.ips', 'PET3DS.id', 'PET-CREDITS.txt', 'romfs/launcher_LZ.bin']:
        upload(package / relative, stage + '/' + relative)

    target = '/luma/titles/0004003000008F02'
    backup = '/luma/backups/Pet3DS/' + STAMP + '-crash-fix'
    mkdir(backup)
    moved = exists(target)
    if moved:
        ftp.rename(target, backup + '/0004003000008F02')
    try:
        ftp.rename(stage, target)
    except Exception:
        if moved:
            ftp.rename(backup + '/0004003000008F02', target)
        raise
    receipt['active_title'] = target
    receipt['backup'] = backup
    for item in receipt['files']:
        item['remote'] = item['remote'].replace(stage, target).removesuffix('.pending')
        assert sha256(read(item['remote'])).hexdigest() == item['sha256']
    assert read('/luma/config.ini') == config
    receipt['status'] = 'uploaded-and-verified; hardware-test-pending'
    print('Deployment verified; Luma settings preserved', flush=True)
finally:
    (RECORD / 'receipt.json').write_text(json.dumps(receipt, indent=2) + '\n')
    ftp.close()
