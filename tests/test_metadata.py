"""Store requirements that the official app linter does not check."""

import re
import struct

import yaml
from supervisor import APP_DIR, CONFIG


def png_size(path):
    header = path.read_bytes()[:24]
    assert header[:8] == b"\x89PNG\r\n\x1a\n"
    return struct.unpack(">II", header[16:24])


def test_slug_matches_directory():
    assert CONFIG["slug"] == APP_DIR.name


def test_changelog_starts_with_the_current_version():
    headings = re.findall(
        r"^###? \[?(\d[\d.]*)", (APP_DIR / "CHANGELOG.md").read_text(), re.MULTILINE
    )
    assert headings[0] == CONFIG["version"]


def test_every_option_is_described():
    translations = yaml.safe_load((APP_DIR / "translations" / "en.yaml").read_text())
    assert translations["configuration"].keys() == CONFIG["schema"].keys()


def test_images_have_the_recommended_shape():
    assert png_size(APP_DIR / "icon.png") == (128, 128)
    assert png_size(APP_DIR / "logo.png") == (250, 100)


def test_apparmor_file_declares_one_profile():
    # The Supervisor rejects files where this pattern does not match exactly once.
    profile = (APP_DIR / "apparmor.txt").read_text()
    profiles = re.findall(r"^profile ([^ ]+).*$", profile, re.MULTILINE)
    assert profiles == [CONFIG["slug"]]
