import subprocess
from pathlib import Path

import pytest
from supervisor import APP_DIR, GATEWAY, IMAGE, NETWORK, App, docker


def pytest_addoption(parser):
    parser.addoption(
        "--apparmor",
        action="store_true",
        help="load apparmor.txt and run the app under it (Linux, needs sudo)",
    )

    parser.addoption("--smart-disk", help="drive to test smart_disks with, such as /dev/sda")
    parser.addoption("--nvme-drive", help="drive to test nvme_drives with, such as /dev/nvme0")


@pytest.fixture
def smart_disk(request):
    return request.config.getoption("--smart-disk") or pytest.skip("needs --smart-disk")


@pytest.fixture
def nvme_drive(request):
    return request.config.getoption("--nvme-drive") or pytest.skip("needs --nvme-drive")


@pytest.fixture(scope="session")
def apparmor(request):
    if not request.config.getoption("--apparmor"):
        return False
    enabled = Path("/sys/module/apparmor/parameters/enabled")
    assert enabled.read_text().strip() == "Y", "AppArmor is not enabled on this host"
    subprocess.run(
        ["sudo", "apparmor_parser", "--replace", str(APP_DIR / "apparmor.txt")], check=True
    )
    return True


@pytest.fixture(scope="session")
def image():
    docker("build", "--tag", IMAGE, str(APP_DIR))


@pytest.fixture(scope="session")
def supervisor_network():
    docker("network", "rm", NETWORK, check=False)
    docker(
        "network", "create", "--subnet=172.30.32.0/23", "--ip-range=172.30.33.0/24",
        f"--gateway={GATEWAY}", NETWORK,
    )  # fmt: skip
    yield
    docker("network", "rm", NETWORK, check=False)


@pytest.fixture
def make_app(image, supervisor_network, apparmor):
    apps = []

    def make(*, protected=False, options=None):
        app = App(protected=protected, apparmor=apparmor, options=options)
        apps.append(app)
        return app

    yield make
    for app in apps:
        app.remove()
