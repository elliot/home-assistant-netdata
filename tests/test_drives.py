from pathlib import Path

from supervisor import wait_for


def drive_charts(app, collector):
    return [c for c in app.charts().values() if c["context"].startswith(f"{collector}.")]


def can_open(app, device):
    command = f"exec 3<{device}"
    return app.exec("bash", "-c", f"{command} && echo opened", check=False) == "opened"


def test_reports_smart_health_of_chosen_disk(make_app, smart_disk):
    app = make_app(options={"smart_disks": [smart_disk]}).start()

    charts = wait_for(lambda: drive_charts(app, "smartctl"), "SMART charts", logs=app.logs)

    assert "smartctl.device_smart_status" in {c["context"] for c in charts}
    name = Path(smart_disk).name
    assert all(name in c["id"] for c in charts)


def test_reports_nvme_health_of_chosen_drive(make_app, nvme_drive):
    app = make_app(options={"nvme_drives": [nvme_drive]}).start()

    charts = wait_for(lambda: drive_charts(app, "nvme"), "NVMe charts", logs=app.logs)

    contexts = {c["context"] for c in charts}
    assert "nvme.device_estimated_endurance_perc" in contexts
    assert "nvme.device_composite_temperature" in contexts


def test_can_open_chosen_disk_only(make_app, smart_disk, nvme_drive):
    app = make_app(options={"smart_disks": [smart_disk]}).start()

    assert can_open(app, smart_disk)
    assert not can_open(app, nvme_drive)


def test_can_open_chosen_nvme_drive_only(make_app, smart_disk, nvme_drive):
    app = make_app(options={"nvme_drives": [nvme_drive]}).start()

    assert can_open(app, nvme_drive)
    assert not can_open(app, smart_disk)


def test_drive_health_works_in_protection_mode(make_app, smart_disk):
    app = make_app(protected=True, options={"smart_disks": [smart_disk]}).start()

    wait_for(lambda: drive_charts(app, "smartctl"), "SMART charts", logs=app.logs)
