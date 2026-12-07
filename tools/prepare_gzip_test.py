"""Build isolated gzip starter/target fixtures without publishing or touching a console."""
from hashlib import sha256
import json
from pathlib import Path
import shutil
import subprocess
from app_version import app_version, numeric_version
from prepare_release import write_update_gzip, write_update_manifest

ROOT=Path(__file__).resolve().parents[1]
TEST_TAG='test-gzip-20261207-5967b01'

def main():
    output=ROOT/'build/gzip-test'
    if output.exists():raise ValueError('Test output already exists; keep immutable targets or choose a fresh test before rebuilding')
    output.mkdir()
    header=ROOT/'include/app_version.h';original=header.read_text()
    base_label=app_version();version=numeric_version();starter=version+'-dev'
    def build(name,label,title,flags=''):
        header.write_text(original.replace('"'+base_label+'"','"'+label+'"'))
        with (output/(name+'-build.log')).open('w') as log:
            subprocess.run(['make','cia','APP_TITLE='+title,'EXTRA_CFLAGS='+flags],cwd=ROOT,stdout=log,stderr=subprocess.STDOUT,check=True)
            for script in ['check_cia.py','check_3dsx.py','check_update_stack.py']:
                subprocess.run([str(ROOT/'.venv/bin/python'),str(ROOT/'tools'/script)],cwd=ROOT,stdout=log,stderr=subprocess.STDOUT,check=True)
        destination=output/name;destination.mkdir()
        for file in ['Pet3DS.cia','Pet3DS-UI.3dsx','Pet3DS-UI.smdh','Pet3DS-UI.elf']:
            shutil.copy2(ROOT/file,destination/file)
        for file,target in [('build/cia/manifest.json','cia-manifest.json'),('build/cia/validation.json','cia-validation.json'),('build/3dsx-validation.json','3dsx-validation.json'),('build/update-stack-validation.json','stack-validation.json')]:
            shutil.copy2(ROOT/file,destination/target)
    try:
        print('Building fixed target '+version+' without test-feed flags.',flush=True)
        build('target',version,'Pet3DS Gzip Target')
        target=output/'target';write_update_gzip(target)
        assert write_update_manifest(target,'v'+version,compressed=True)
        header.write_text(original)
        print('Building isolated starter '+starter+' with manual gzip test feed.',flush=True)
        build('starter',starter,'Pet3DS Gzip Test','-DPET3DS_UPDATE_GZIP_TEST -DPET3DS_STARTUP_TEST')
    finally:
        header.write_text(original)
    print('Restoring normal development build and validation.',flush=True)
    with (output/'normal-build.log').open('w') as log:
        subprocess.run(['make','cia'],cwd=ROOT,stdout=log,stderr=subprocess.STDOUT,check=True)
        for script in ['check_cia.py','check_3dsx.py','check_update_stack.py']:
            subprocess.run([str(ROOT/'.venv/bin/python'),str(ROOT/'tools'/script)],cwd=ROOT,stdout=log,stderr=subprocess.STDOUT,check=True)
    upload=output/'upload';upload.mkdir()
    for suffix in ['cia','3dsx','smdh']:
        name='Pet3DS.cia' if suffix=='cia' else 'Pet3DS-UI.'+suffix
        shutil.copy2(output/'target'/name,upload/('Pet3DS-install-target.'+suffix))
    for suffix in ['cia','3dsx']:
        name='Pet3DS.cia.gz' if suffix=='cia' else 'Pet3DS-UI.3dsx.gz'
        shutil.copy2(output/'target'/name,upload/('Pet3DS-install-target.'+suffix+'.gz'))
    shutil.copy2(output/'target/Pet3DS-update.txt',upload/'Pet3DS-update-test.txt')
    for suffix in ['3dsx','smdh']:
        shutil.copy2(output/'starter'/('Pet3DS-UI.'+suffix),upload/('Pet3DS-gzip-starter.'+suffix))
    manifest={'test_release':TEST_TAG,'starter_version':starter,'target_version':version,
              'starter_flags':['PET3DS_UPDATE_GZIP_TEST','PET3DS_STARTUP_TEST'],'target_flags':[],
              'console_directory':'/3ds/Pet3DS-GzipTest','starter_title':'Pet3DS Gzip Test','target_title':'Pet3DS Gzip Target',
              'files':{p.name:{'size':p.stat().st_size,'sha256':sha256(p.read_bytes()).hexdigest()} for p in sorted(upload.iterdir())}}
    (output/'manifest.json').write_text(json.dumps(manifest,indent=2)+'\n')
    print('Prepared controlled test:',output,flush=True)
    for suffix in ['cia','3dsx']:
        p=upload/('Pet3DS-install-target.'+suffix+'.gz');print(p.name,p.stat().st_size,'bytes',flush=True)

if __name__=='__main__':main()
