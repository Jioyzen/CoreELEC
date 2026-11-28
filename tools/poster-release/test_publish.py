# SPDX-License-Identifier: GPL-2.0-only
"""Check that the assembled release cannot send another board's update."""
import json
import tempfile
import unittest
from pathlib import Path

from publish import ARCH, DEVICES, DOWNLOAD, prepare, read_json, sha256, write_json

TAG = 'poster-1-1'
VERSION = '22.0-Piers_devel_20261128150000'


class ReleaseTests(unittest.TestCase):
    def setUp(self):
        temporary = tempfile.TemporaryDirectory()
        self.addCleanup(temporary.cleanup)
        self.state = Path(temporary.name)
        (self.state / 'upstream').write_text('')
        sources = []
        for index, (branch, (model, board, edition, _)) in enumerate(DEVICES.items(), 1):
            commit = str(index) * 40
            sources.append(f'{branch}\t{commit}\t{commit}\n')
            device = self.state / branch
            device.mkdir()
            image = device / (model + '.img.gz')
            image.write_bytes(f'image for {board}'.encode())
            package = device / (model + '.tar')
            package.write_bytes(f'update for {board}'.encode())
            build = {'dt_id': board, 'source_commit': commit, 'edition': edition,
                     'version': VERSION}
            write_json(device / 'build-manifest.json', build)
            write_json(device / 'offline-image-validation.json',
                       {'embedded_installer': 'passed', 'flash_image_system_matches_update': True})
            write_json(device / 'update.json',
                       {'schema': 1, 'board_id': board, 'build_id': commit, 'edition': edition,
                        'version': VERSION, 'architecture': ARCH,
                        'artifact': {'name': package.name, 'size': package.stat().st_size,
                                     'sha256': sha256(package)}})
            (device / 'SHA256SUMS').write_text(
                ''.join(f'{sha256(path)}  {path.name}\n' for path in (image, package)))
        (self.state / 'sources.tsv').write_text(''.join(sources))

    def test_each_channel_targets_its_package_in_the_shared_release(self):
        prepare(self.state, TAG)
        for model, board, _, channel in DEVICES.values():
            feed = read_json(self.state / channel / 'update.json')
            package = self.state / 'release' / f'{model}.tar'
            self.assertEqual(feed['board_id'], board)
            self.assertEqual(feed['artifact']['url'], f'{DOWNLOAD}/{TAG}/{package.name}')
            self.assertEqual(feed['artifact']['sha256'], sha256(package))
        self.assertEqual(len(list((self.state / 'release').glob('*.tar'))), 3)
        self.assertFalse((self.state / 'release' / 'update.json').exists())

    def test_refuses_a_mixed_device_feed(self):
        incoming = self.state / 'jiefu-bu-8822cs' / 'update.json'
        feed = json.loads(incoming.read_text())
        feed['board_id'] = DEVICES['jiefu-nu-8822bs'][1]
        write_json(incoming, feed)
        with self.assertRaisesRegex(ValueError, 'update metadata differs'):
            prepare(self.state, TAG)

    def test_refuses_damaged_package(self):
        (self.state / 'sei500-8822cs' / 'SEI500.tar').write_bytes(b'damaged')
        with self.assertRaisesRegex(ValueError, 'failed SHA-256'):
            prepare(self.state, TAG)


if __name__ == '__main__':
    unittest.main()
