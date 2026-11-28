# SPDX-License-Identifier: GPL-2.0-only
"""Validate the three device builds and publish one release with separate feeds."""
import argparse
import datetime
import hashlib
import json
import os
import re
import shutil
import subprocess
from pathlib import Path
from zoneinfo import ZoneInfo

REPO = 'Jioyzen/CoreELEC'
DOWNLOAD = f'https://github.com/{REPO}/releases/download'
ARCH = 'Amlogic-no.aarch64'
DEVICES = {
    'sei500-8822cs': ('SEI500', 'g12a_s905x2_u212_2g_rtl8822cs', 'media', 'media-channel'),
    'jiefu-bu-8822cs': ('Jiefu-BU', 'g12a_s905x2_u212_2g_jeff2021', 'jiefu-media', 'jiefu-channel'),
    'jiefu-nu-8822bs': ('Jiefu-NU', 'g12a_s905x2_u212_2g_jeff2021_nu', 'jiefu-nu-media',
                       'jiefu-nu-channel'),
}


def require(condition, message):
    if not condition:
        raise ValueError(message)


def sha256(path):
    with path.open('rb') as stream:
        return hashlib.file_digest(stream, 'sha256').hexdigest()


def read_json(path):
    return json.loads(path.read_text(encoding='utf-8'))


def write_json(path, value):
    path.write_text(json.dumps(value, ensure_ascii=False, indent=2) + '\n', encoding='utf-8')


def read_sources(state):
    rows = [line.split('\t') for line in (state / 'sources.tsv').read_text().splitlines()]
    require([row[0] for row in rows] == list(DEVICES), 'Expected one build per device')
    for branch, before, candidate in rows:
        require(all(re.fullmatch('[0-9a-f]{40}', sha) for sha in (before, candidate)),
                f'{branch}: invalid source commit')
    return rows


def prepare(state, tag):
    public = state / 'release'
    public.mkdir()
    upstream = (state / 'upstream').read_text().strip()
    require(not upstream or re.fullmatch('[0-9a-f]{40}', upstream), 'Invalid upstream commit')
    builds = {}
    for branch, _, candidate in read_sources(state):
        model, board, edition, channel = DEVICES[branch]
        source = state / branch
        manifest = read_json(source / 'build-manifest.json')
        report = read_json(source / 'offline-image-validation.json')
        feed = read_json(source / 'update.json')
        require((manifest['dt_id'], manifest['source_commit'], manifest['edition'])
                == (board, candidate, edition), f'{branch}: wrong board, source or edition')
        require(report['embedded_installer'] == 'passed'
                and report['flash_image_system_matches_update'] is True,
                f'{branch}: image validation missing')
        require((feed['schema'], feed['board_id'], feed['build_id'], feed['edition'],
                 feed['architecture'], feed['version'])
                == (1, board, candidate, edition, ARCH, manifest['version']),
                f'{branch}: update metadata differs from the image')
        require(re.fullmatch(r'22\.0-Piers_(?:devel|nightly)_\d{14}', feed['version']),
                f'{branch}: unsupported build version')

        sums = dict(line.split('  ', 1)[::-1] for line in
                    (source / 'SHA256SUMS').read_text().splitlines())
        files = {}
        for suffix in ('.img.gz', '.tar'):
            filename = model + suffix
            path = source / filename
            require(path.is_file() and not path.is_symlink(), f'{branch}: missing {filename}')
            digest = sha256(path)
            require(digest == sums.get(filename), f'{branch}: {filename} failed SHA-256')
            shutil.copy2(path, public / filename)
            files[filename] = digest

        artifact = feed['artifact']
        package = model + '.tar'
        require((artifact['name'], artifact['sha256'], artifact['size'])
                == (package, files[package], (public / package).stat().st_size),
                f'{branch}: feed does not match its upgrade package')
        artifact['url'] = f'{DOWNLOAD}/{tag}/{package}'
        channel_dir = state / channel
        channel_dir.mkdir()
        write_json(channel_dir / 'update.json', feed)
        builds[model] = {'branch': branch, 'board_id': board, 'source': candidate,
                         'version': feed['version'], 'assets': files}

    write_json(public / 'build-manifest.json', {'upstream': upstream or None, 'devices': builds})
    (public / 'SHA256SUMS').write_text(
        ''.join(f'{sha256(path)}  {path.name}\n' for path in sorted(public.iterdir())),
        encoding='utf-8')
    summary = (f'已合并官方 CoreELEC `coreelec-22`（`{upstream[:12]}`）。' if upstream
               else '本次使用各设备分支现有源码。')
    (state / 'notes.md').write_text(
        summary + f' 适配修复见[项目说明](https://github.com/{REPO}#机型适配)。\n\n'
        '- 按盒子型号选择 `SEI500`、`Jiefu-BU` 或 `Jiefu-NU`。\n'
        '- `.img.gz` 刷写 U 盘或 SD 卡，`.tar` 用于同机型升级。\n'
        '- 下载校验使用 `SHA256SUMS`。\n', encoding='utf-8')


def gh(*args):
    return subprocess.check_output(['gh', *args, '--repo', REPO], text=True)


def check_assets(tag, paths):
    response = gh('release', 'view', tag, '--json', 'assets')
    assets = {asset['name']: asset for asset in json.loads(response)['assets']}
    for path in paths:
        asset = assets.get(path.name)
        require(asset and asset['state'] == 'uploaded' and asset['size'] == path.stat().st_size
                and asset['digest'] == 'sha256:' + sha256(path),
                f'{tag}: GitHub asset integrity check failed for {path.name}')


def update_branches(rows):
    refs = [f'refs/heads/{branch}' for branch, _, _ in rows]
    remote = subprocess.check_output(['git', 'ls-remote', '--heads', 'origin', *refs], text=True)
    tips = {ref: sha for sha, ref in (line.split() for line in remote.splitlines())}
    require(all(tips.get(ref) == before for ref, (_, before, _) in zip(refs, rows)),
            'Device branches advanced during the build. Run the workflow again.')
    leases = []
    pushes = []
    for ref, (_, before, candidate) in zip(refs, rows):
        if before != candidate:
            subprocess.run(['git', 'merge-base', '--is-ancestor', before, candidate], check=True)
            leases.append(f'--force-with-lease={ref}:{before}')
            pushes.append(f'{candidate}:{ref}')
    if pushes:
        subprocess.run(['git', 'push', '--atomic', *leases, 'origin', *pushes], check=True)


def publish(state, tag):
    rows = read_sources(state)
    update_branches(rows)
    assets = sorted((state / 'release').iterdir())
    today = datetime.datetime.now(ZoneInfo('Asia/Shanghai')).strftime('%Y-%m-%d')
    gh('release', 'create', tag, '--target', rows[-1][2], '--draft', '--latest=false',
       '--title', f'CoreELEC 22 海报墙版 · {today}', '--notes-file', str(state / 'notes.md'))
    gh('release', 'upload', tag, *map(str, assets))
    check_assets(tag, assets)
    gh('release', 'edit', tag, '--draft=false', '--prerelease=false', '--latest')
    latest = subprocess.check_output(
        ['gh', 'api', f'repos/{REPO}/releases/latest', '--jq', '.tag_name'], text=True).strip()
    require(latest == tag, 'GitHub Latest does not point to the completed release')

    for branch, _, candidate in rows:
        model, _, _, channel = DEVICES[branch]
        result = subprocess.run(['gh', 'release', 'view', channel, '--repo', REPO, '--json',
                                 'tagName,isDraft,isPrerelease'], capture_output=True, text=True)
        if result.returncode:
            require('release not found' in result.stderr.lower(), result.stderr.strip())
            gh('release', 'create', channel, '--target', candidate, '--prerelease', '--latest=false',
               '--title', f'{model} 更新通道', '--notes', f'{model} 海报墙版自动更新索引。')
        else:
            metadata = json.loads(result.stdout)
            require(not metadata['isDraft'] and metadata['isPrerelease'],
                    f'{channel}: expected a published prerelease for the update channel')
        index = state / channel / 'update.json'
        gh('release', 'upload', channel, str(index), '--clobber')
        check_assets(channel, [index])
    print(f'https://github.com/{REPO}/releases/tag/{tag}')


if __name__ == '__main__':
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument('action', choices=('prepare', 'publish'))
    parser.add_argument('state', type=Path)
    args = parser.parse_args()
    tag = 'poster-' + os.environ['GITHUB_RUN_ID'] + '-' + os.environ['GITHUB_RUN_ATTEMPT']
    globals()[args.action](args.state, tag)
