"""Runs the app container the way the Home Assistant Supervisor does.

Docker flags come from config.yaml, following supervisor/docker/app.py, so a
permission removed from the config is also missing in the tests.
"""

import json
import os
import stat
import subprocess
import time
import uuid
from pathlib import Path

import yaml

APP_DIR = Path(__file__).parent.parent / "netdata"
CONFIG = yaml.safe_load((APP_DIR / "config.yaml").read_text())
IMAGE = "app-netdata:test"
NETWORK = "hassio-test"
GATEWAY = "172.30.32.1"
SUPERVISOR_IP = "172.30.32.2"
OTHER_APP_IP = "172.30.33.5"
APPARMOR_PROFILE = "netdata"


def docker(*args, check=True, stdin=None):
    result = subprocess.run(
        ["docker", *args], input=stdin, capture_output=True, text=True, check=False
    )
    if check and result.returncode:
        raise AssertionError(f"docker {' '.join(args)} failed:\n{result.stderr}")
    return result.stdout.strip()


def wait_for(condition, message, timeout=90, logs=None):
    deadline = time.monotonic() + timeout
    while time.monotonic() < deadline:
        if result := condition():
            return result
        time.sleep(1)
    detail = f"\n{logs()}" if logs else ""
    raise AssertionError(f"timed out waiting for {message}{detail}")


def device_rule(path):
    """Mirrors Policy.get_cgroups_rule in supervisor/hardware/policy.py."""
    info = os.stat(path)
    kind = "b" if stat.S_ISBLK(info.st_mode) else "c"
    return f"{kind} {os.major(info.st_rdev)}:{os.minor(info.st_rdev)} rwm"


class App:
    """One installed app. Its volumes outlive the container, as on a real host."""

    def __init__(self, *, protected, apparmor, options=None):
        self.name = f"app-test-{uuid.uuid4().hex[:8]}"
        self.protected = protected
        self.apparmor = apparmor
        self.volumes = {"/data": f"{self.name}-data"}
        for mapping in CONFIG["map"]:
            self.volumes[mapping["path"]] = f"{self.name}-config"
        self.set_options(options or {})

    def set_options(self, options):
        self.options = CONFIG["options"] | options
        self.write("/data/options.json", json.dumps(self.options))

    def write(self, path, content):
        docker(
            "run", "--rm", "-i", *self._mounts(), "--entrypoint", "tee", IMAGE, path,
            stdin=content,
        )  # fmt: skip

    def _mounts(self):
        # The Supervisor mounts empty host folders, so do not pre-fill them from the image.
        return [f"--volume={v}:{path}:nocopy" for path, v in self.volumes.items()]

    def start(self):
        flags = [f"--cap-add={cap}" for cap in CONFIG.get("privileged", [])]
        if CONFIG.get("init", True):
            flags.append("--init")
        if CONFIG.get("host_network"):
            flags.append("--network=host")
        if CONFIG.get("host_pid") and not self.protected:
            flags.append("--pid=host")
        for key, kind in CONFIG["schema"].items():
            if isinstance(kind, list) and kind[0].startswith("device"):
                flags += [f"--device-cgroup-rule={device_rule(d)}" for d in self.options[key]]
        profile = APPARMOR_PROFILE if self.apparmor else "unconfined"
        docker(
            "run", "--detach", "--name", self.name, "--hostname", "abcd1234-netdata",
            "--security-opt", "seccomp=unconfined", "--security-opt", f"apparmor={profile}",
            "--mount", "type=bind,src=/dev,dst=/dev,readonly,bind-recursive=writable",
            "--tmpfs", "/dev/shm", *flags, *self._mounts(), IMAGE,
        )  # fmt: skip
        wait_for(lambda: self.api("info"), f"{self.name} to answer", logs=self.logs)
        return self

    def stop(self):
        docker("stop", "--time", str(CONFIG["timeout"]), self.name)
        exit_code = docker("inspect", "--format", "{{.State.ExitCode}}", self.name)
        docker("rm", self.name)
        return int(exit_code)

    def remove(self):
        docker("rm", "--force", self.name, check=False)
        docker("volume", "rm", *set(self.volumes.values()), check=False)

    def logs(self):
        result = subprocess.run(
            ["docker", "logs", self.name], capture_output=True, text=True, check=False
        )
        return result.stdout + result.stderr

    def exec(self, *command, check=True):
        return docker("exec", self.name, *command, check=check)

    def api(self, endpoint):
        """Queries Netdata over localhost, as Home Assistant's own integration does."""
        body = self.exec(
            "curl", "-sf", f"http://localhost:{CONFIG['ingress_port']}/api/v1/{endpoint}",
            check=False,
        )  # fmt: skip
        return json.loads(body) if body else None

    def charts(self):
        return self.api("charts")["charts"]

    def wait_for_chart(self, chart):
        wait_for(lambda: chart in self.charts(), f"chart {chart}")
        return wait_for(
            lambda: (self.api(f"data?chart={chart}&after=-5&format=json") or {}).get("data"),
            f"data in {chart}",
        )


def http_status_from(network_flags):
    """HTTP status a client elsewhere on the network gets, or 0 if it is refused."""
    url = f"http://{GATEWAY}:{CONFIG['ingress_port']}/api/v1/info"
    status = docker(
        "run", "--rm", *network_flags, "--entrypoint", "curl", IMAGE,
        "-s", "-m", "5", "-o", "/dev/null", "-w", "%{http_code}", url,
        check=False,
    )  # fmt: skip
    return int(status)


def supervisor_status():
    return http_status_from([f"--network={NETWORK}", f"--ip={SUPERVISOR_IP}"])


def other_app_status():
    return http_status_from([f"--network={NETWORK}", f"--ip={OTHER_APP_IP}"])


def lan_status():
    return http_status_from(["--network=bridge"])
