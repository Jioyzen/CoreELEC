# SPDX-License-Identifier: GPL-2.0-only
from configparser import ConfigParser
import xml.etree.ElementTree as ET


def validate_network(system):
    config = ConfigParser(interpolation=None)
    config.optionxform = str
    config.read_string((system / 'etc/connman/main.conf').read_text())
    config.read_string((system / 'usr/share/connman/settings').read_text())
    assert config.get('WiFi', 'Enable') == 'true'
    assert config.get('global', 'OfflineMode') == 'false'
    for key, expected in {
        'BackgroundScanning': 'true',
        'UseGatewaysAsTimeservers': 'true',
        'FallbackTimeservers': 'ntp.aliyun.com,cn.pool.ntp.org,0.pool.ntp.org',
        'PreferredTechnologies': 'ethernet,wifi,cellular',
        'AlwaysConnectedTechnologies': 'wifi',
        'OnlineCheckMode': 'none',
    }.items():
        assert config['General'].get(key) == expected, f'Unexpected SEI500 ConnMan setting: {key}'
    helper = system / 'usr/bin/jiefu-wifi'
    assert helper.is_file() and helper.stat().st_mode & 0o111
    assert not list(system.rglob('homewifi.config')), 'Never package a personal Wi-Fi profile'
    wait = (system / 'usr/lib/kodi/kodi-waitonnetwork').read_text().splitlines()
    assert [line for line in wait if line.startswith('DEFAULT_WAIT=')] == ['DEFAULT_WAIT=0']
    xml = ET.parse(system / 'usr/share/kodi/system/settings/appliance.xml')
    path = './/setting[@id="powermanagement.waitfornetwork"]/default'
    assert [node.text for node in xml.findall(path)] == ['0']
