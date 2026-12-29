import uuid

import pytest
from supervisor import (
    CONFIG,
    IMAGE,
    docker,
    lan_status,
    other_app_status,
    supervisor_status,
    wait_for,
)

OPT_OUT_MARKER = "/etc/netdata/.opt-out-from-anonymous-statistics"


@pytest.fixture
def neighbour(image):
    """Another app container. Yields a function that starts it."""
    hostname = f"neighbour-{uuid.uuid4().hex[:8]}"

    def start():
        docker(
            "run", "--detach", "--name", hostname, "--hostname", hostname,
            "--entrypoint", "sleep", IMAGE, "600",
        )  # fmt: skip
        return hostname

    yield start
    docker("rm", "--force", hostname, check=False)


def host_cgroup_mount():
    mounts = docker(
        "run", "--rm", "--privileged", "--pid=host", "--entrypoint", "cat", IMAGE,
        "/proc/1/mountinfo",
    )  # fmt: skip
    return [line for line in mounts.splitlines() if " - cgroup2 " in line]


def listening_ports(app):
    """Ports netdata's user holds open on non-loopback addresses."""
    uid = app.exec("id", "-u", "netdata")
    ports = set()
    for protocol in ("tcp", "udp"):
        for line in app.exec("cat", f"/proc/net/{protocol}").splitlines()[1:]:
            fields = line.split()
            address, port = fields[1].split(":")
            listening = protocol == "udp" or fields[3] == "0A"
            if listening and fields[7] == uid and address != "0100007F":
                ports.add(int(port, 16))
    return ports


def test_monitors_containers_by_name(make_app, neighbour):
    existing = neighbour()
    app = make_app().start()

    app.wait_for_chart(f"cgroup_{existing}.cpu")
    app.wait_for_chart(f"cgroup_{existing}.net_eth0")


def test_names_containers_started_later(make_app, neighbour):
    app = make_app().start()
    app.wait_for_chart("system.cpu")

    app.wait_for_chart(f"cgroup_{neighbour()}.cpu")


def test_monitors_host_system_and_processes(make_app):
    app = make_app().start()

    app.wait_for_chart("system.cpu")
    app.wait_for_chart("disk_space./data")
    # dockerd runs outside the app, so it is only visible with host PIDs.
    wait_for(
        lambda: [c for c in app.charts() if c.startswith("app.") and "containerd" in c],
        "a chart for the host's containerd process",
    )


def test_leaves_host_cgroup_mount_unchanged(make_app):
    before = host_cgroup_mount()
    app = make_app().start()
    during = host_cgroup_mount()
    app.stop()

    assert before
    assert during == before
    assert host_cgroup_mount() == before


def test_cannot_write_to_host_cgroups(make_app):
    app = make_app().start()

    name = f"app-test-{uuid.uuid4().hex[:8]}"

    app.exec("mkdir", f"/sys/fs/cgroup/{name}", check=False)

    assert name not in app.exec("ls", "/sys/fs/cgroup").splitlines()


def test_apparmor_blocks_other_mounts(make_app, apparmor):
    if not apparmor:
        pytest.skip("needs --apparmor")
    app = make_app().start()

    app.exec("mount", "-t", "tmpfs", "tmpfs", "/mnt", check=False)

    assert " /mnt " not in app.exec("cat", "/proc/self/mountinfo")


def test_protection_mode_still_monitors_the_system(make_app):
    app = make_app(protected=True).start()

    app.wait_for_chart("system.cpu")
    assert "protection mode is on" in app.logs()
    assert app.api("info")["mirrored_hosts"] == ["homeassistant"]


def test_only_home_assistant_can_connect_by_default(make_app):
    make_app().start()

    assert supervisor_status() == 200
    assert other_app_status() == 0
    assert lan_status() == 0


def test_lan_access_can_be_enabled(make_app):
    make_app(options={"lan_access": True}).start()

    assert supervisor_status() == 200
    assert lan_status() == 200


def test_opens_no_other_ports_on_the_network(make_app):
    app = make_app().start()
    app.wait_for_chart("system.cpu")

    assert listening_ports(app) <= {CONFIG["ingress_port"]}


def test_history_and_identity_survive_an_update(make_app):
    app = make_app().start()
    app.wait_for_chart("system.cpu")
    identity = app.api("info")["uid"]
    first_entry = app.api("chart?chart=system.cpu")["first_entry"]
    assert app.stop() == 0

    app.start()

    app.wait_for_chart("system.cpu")
    assert app.api("info")["uid"] == identity
    assert app.api("chart?chart=system.cpu")["first_entry"] <= first_entry


def test_user_configuration_is_applied(make_app):
    app = make_app()
    app.write("/etc/netdata/netdata.conf", "[db]\n  update every = 3\n")

    app.start()

    app.wait_for_chart("system.cpu")
    assert app.api("chart?chart=system.cpu")["update_every"] == 3


def test_finds_every_configuration_folder_it_watches(make_app):
    app = make_app().start()
    wait_for(
        lambda: app.exec("pidof", "scripts.d.plugin", check=False),
        "the scripts.d plugin",
        logs=app.logs,
    )
    app.wait_for_chart("system.cpu")

    assert "start watching '/etc/netdata" not in app.logs()


def test_hostname_option(make_app):
    app = make_app(options={"hostname": "attic-pi"}).start()

    assert app.api("info")["mirrored_hosts"] == ["attic-pi"]


def test_telemetry_follows_the_option(make_app):
    app = make_app().start()
    app.exec("test", "-e", OPT_OUT_MARKER)
    app.stop()

    app.set_options({"telemetry": True})
    app.start()

    app.exec("test", "!", "-e", OPT_OUT_MARKER)


def test_claim_token_reaches_netdata_and_not_the_log(make_app):
    token = "not-a-real-token-" + uuid.uuid4().hex
    app = make_app(options={"cloud_claim_token": token}).start()

    environment = app.exec("bash", "-c", "tr '\\0' '\\n' < /proc/$(pidof -s netdata)/environ")

    assert f"NETDATA_CLAIM_TOKEN={token}" in environment.splitlines()
    assert token not in app.logs()
