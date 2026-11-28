#!/usr/bin/env python3
"""Publishable media artifacts and an edition-specific authenticated-by-hash feed."""
import datetime
import hashlib
import json
import os
import pathlib
import shutil
import subprocess
import sys
sys.path.insert(0,str(pathlib.Path(__file__).resolve().parent))
from safe_archive import sha256

ROOT=pathlib.Path(__file__).resolve().parents[2]
TARGET=pathlib.Path(os.environ.get('TARGET_DIR',ROOT/'target'))
BUILD=pathlib.Path(os.environ.get('BUILD_DIR',ROOT))/'build.CoreELEC-Amlogic-no.aarch64-22'
SYSTEM=BUILD/'image/system'


def collect():
    profile=json.loads((SYSTEM/'usr/share/jioyzen-media/profile.json').read_text())
    assert sha256(SYSTEM/'usr/share/jioyzen-media/payload.tar.gz')==profile['payload_sha256']
    assert (SYSTEM/'usr/lib/systemd/system/kodi.service.d/20-media-provisioning.conf').is_file()
    assert (SYSTEM/'usr/lib/jioyzen-media/deploy.py').is_file()
    assert (SYSTEM/'usr/lib/jioyzen-media/activate.py').is_file()
    assert (SYSTEM/'usr/lib/jioyzen-media/wifi/wizard.py').is_file()
    binary=(SYSTEM/'usr/lib/kodi/kodi.bin').read_bytes()
    assert b'KODI_REMOTE_REPEAT_PERIOD_MS' in binary, 'Input policy not compiled into Kodi'
    updater=(SYSTEM/'usr/share/kodi/addons/service.coreelec.settings/resources/lib/s905x2_updates.pyc').read_bytes()
    assert b'media-channel/update.json' in updater, 'Dedicated media update feed missing'
    source=TARGET/'s905x2-release';out=TARGET/'s905x2-media-release'
    if out.exists():shutil.rmtree(out)
    out.mkdir()
    base=json.loads((source/'build-manifest.json').read_text())
    revision=subprocess.check_output(['git','rev-parse','HEAD'],cwd=ROOT,text=True).strip()
    tag='media-'+datetime.datetime.now(datetime.timezone.utc).strftime('%Y%m%d-%H%M')+'-'+revision[:8]
    package=None
    for path in source.iterdir():
        if path.name.endswith(('.img.gz','.tar')):
            name = 'SEI500.tar' if path.suffix == '.tar' else 'SEI500.img.gz'
            shutil.copy2(path,out/name)
            if name.endswith('.tar'):package=out/name
    assert package is not None
    feed={'schema':1,'edition':'media','board_id':base['dt_id'],'architecture':'Amlogic-no.aarch64',
          'version':base['version'],'build_id':revision,'profile_id':profile['profile_id'],
          'artifact':{'name':package.name,'url':'https://github.com/Jioyzen/CoreELEC/releases/download/'+tag+'/'+package.name,
                      'size':package.stat().st_size,'sha256':sha256(package)}}
    (out/'update.json').write_text(json.dumps(feed,indent=2)+'\n')
    validation=json.loads((pathlib.Path(os.environ['JIOYZEN_MEDIA_PAYLOAD_DIR'])/'offline-validation.json').read_text())
    assert validation['profile_id']==profile['profile_id'] and validation['payload_sha256']==profile['payload_sha256']
    (out/'offline-validation.json').write_text(json.dumps(validation,indent=2)+'\n')
    image_validation=json.loads((source/'offline-image-validation.json').read_text())
    assert image_validation['profile_id']==profile['profile_id'] and image_validation['embedded_installer']=='passed'
    (out/'offline-image-validation.json').write_text(json.dumps(image_validation,indent=2)+'\n')
    base.update(edition='media',release_tag=tag,profile=profile,artifacts={p.name:sha256(p) for p in out.iterdir() if p.name.endswith(('.img.gz','.tar'))})
    (out/'build-manifest.json').write_text(json.dumps(base,ensure_ascii=False,indent=2)+'\n')
    (out/'RELEASE-NOTES.md').write_text(
        'SEI500 海报墙版。.img.gz 用于外置介质刷写，.tar 用于同机型升级。' + chr(10))
    (out/'SHA256SUMS').write_text(''.join(sha256(p)+'  '+p.name+'\n' for p in sorted(out.iterdir()) if p.name!='SHA256SUMS'))
    print(out)


if __name__=='__main__':collect()
