# SPDX-License-Identifier: GPL-2.0-only
import pathlib
import runpy
import subprocess
import tempfile
import unittest

from network_validation import validate_network

ROOT = pathlib.Path(__file__).resolve().parents[3]
BOARD = ROOT / 'projects/Amlogic-ce/packages/s905x2-board'
KODI = BOARD.parent / 'mediacenter/kodi'
WIFI = runpy.run_path(str(BOARD / 'sources/jiefu-wifi.py'))


class NetworkTests(unittest.TestCase):
    def test_portable_profile(self):
        with tempfile.TemporaryDirectory() as folder:
            profile = pathlib.Path(folder) / 'homewifi.config'
            ssid = ' 测试 #5G '
            settings = WIFI['render'](ssid, ' leading\\ #; ')
            WIFI['update'](profile, settings)
            self.assertEqual(profile.stat().st_mode & 0o777, 0o600)
            self.assertEqual(profile.read_text(), settings)
            self.assertIn('SSID=' + ssid.encode().hex(), settings)
            self.assertIn(r'Passphrase=\sleading\\\s#;\s', settings)
            self.assertNotIn('MAC=', settings)
            self.assertNotIn('DeviceName=', settings)
            self.assertIn('IPv4=dhcp\nIPv6=off', settings)
            with self.assertRaises(FileExistsError):
                WIFI['update'](profile, settings)
            WIFI['update'](profile, WIFI['render']('new', 'x' * 63), True)
            self.assertNotIn(ssid.encode().hex(), profile.read_text())
            WIFI['update'](profile, None)
            self.assertEqual(list(profile.parent.iterdir()), [])

    def test_preserve_manual_profile(self):
        with tempfile.TemporaryDirectory() as folder:
            profile = pathlib.Path(folder) / 'homewifi.config'
            profile.write_text('[service_manual]\nType=wifi\n')
            for setting in [None, WIFI['render']('new', 'x' * 8)]:
                with self.assertRaises(ValueError):
                    WIFI['update'](profile, setting, True)
            self.assertEqual(profile.read_text(), '[service_manual]\nType=wifi\n')

    def test_refuse_symlinks(self):
        with tempfile.TemporaryDirectory() as folder:
            profile = pathlib.Path(folder) / 'homewifi.config'
            target = profile.with_name('manual')
            profile.symlink_to(target)
            with self.assertRaises(ValueError):
                WIFI['update'](profile, WIFI['render']('new', 'x' * 8))
            self.assertFalse(target.exists())
            self.assertTrue(profile.is_symlink())

    def test_bad_inputs(self):
        for ssid, key in [('', 'x' * 8), ('中' * 11, 'x' * 8),
                          ('test', 'short'), ('test', 'a\nb' * 5), ('test', 'x' * 64)]:
            with self.assertRaises(ValueError):
                WIFI['render'](ssid, key)

    def test_board_install_and_kodi_boot(self):
        with tempfile.TemporaryDirectory() as folder:
            image = pathlib.Path(folder)
            main = image / 'etc/connman/main.conf'
            wait = image / 'usr/lib/kodi/kodi-waitonnetwork'
            xml = image / 'usr/share/kodi/system/settings/appliance.xml'
            settings = image / 'usr/share/connman/settings'
            for path in [main, wait, xml, settings]:
                path.parent.mkdir(parents=True, exist_ok=True)
            settings.write_bytes((ROOT / 'packages/network/connman/config/settings').read_bytes())
            main.write_text('[General]\nBackgroundScanning = true\n'
                            'UseGatewaysAsTimeservers = false\nFallbackTimeservers = old\n'
                            'PreferredTechnologies = ethernet,wifi,cellular\n'
                            '# AlwaysConnectedTechnologies =\n# OnlineCheckMode = one-shot\n')
            wait.write_bytes((KODI / 'scripts/kodi-waitonnetwork').read_bytes())
            xml.write_bytes((KODI / 'config/appliance.xml').read_bytes())
            subprocess.run(['bash', '-ec',
                            'PKG_DIR="$1"; PKG_BUILD="$1/sources"; INSTALL="$2"; . "$1/package.mk"; '
                            'makeinstall_target; post_install', 'test', BOARD, image], check=True)
            validate_network(image)
            gui = image / 'gui.xml'
            harness = wait.read_text().replace('/storage/.kodi/userdata/guisettings.xml', str(gui))
            harness = harness.replace('/storage/.cache/coreelec/network_wait', str(image / 'legacy'))
            harness = harness.replace('exec /usr/bin/wait-time-sync', 'echo')
            for text, expected in [
                (None, ''), (' default="true">10', ''), ('>0', ''), ('>7', '--timeout 7')
            ]:
                if text:
                    gui.write_text('<setting id="powermanagement.waitfornetwork"' + text + '</setting>')
                result = subprocess.check_output(['sh', '-c', harness], text=True)
                self.assertEqual(result.strip(), expected)
            main.write_text(main.read_text().replace('OnlineCheckMode = none', '# removed'))
            with self.assertRaises(AssertionError):
                validate_network(image)
