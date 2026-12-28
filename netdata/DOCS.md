# Home Assistant App: Netdata

## Getting started

1. Install the app.
2. Turn off **Protection mode** on the app page.
3. Start the app and select **Open web UI**.
4. If Netdata asks you to sign in, choose to skip and use the dashboard anonymously.

With protection mode on, the app still starts, but it only shows system-wide metrics. Processes and containers are missing.

## Options

| Option | Default | Description |
| --- | --- | --- |
| `hostname` | name of the host | Name shown in Netdata. |
| `lan_access` | `false` | Lets any device that can reach the host open port 19999, without a login. When off, only Home Assistant can connect. |
| `telemetry` | `false` | Sends anonymous usage statistics to Netdata Inc. |
| `smart_disks` | none | SATA, SAS and USB drives to read SMART health from. |
| `nvme_drives` | none | NVMe drives to read health from. |
| `cloud_claim_token` | empty | Connects the host to your Netdata Cloud space. |
| `cloud_claim_rooms` | empty | Netdata Cloud rooms to add the host to, separated by commas. |

## Monitoring drive health

- For SATA, SAS and USB drives, add the whole drive to `smart_disks`, not a partition.
  Home Assistant OS does not give apps access to the drive it runs from, so that drive cannot be monitored this way.
- For NVMe drives, add entries like `/dev/nvme0` to `nvme_drives`. The list shows every device on the host.
  If you add one NVMe drive, add them all. Netdata tries each one and logs an error for those it cannot read.

Drives in standby are not woken up. This works with protection mode on or off.

Choosing a drive gives the app raw read and write access to it. For NVMe, that includes commands that can erase the
drive, even if Home Assistant runs from it. Netdata only reads from it.

 configuration

Netdata's configuration directory is the folder that ends in `_netdata` inside `/app_configs`.
Restart the app after you change a file there. The options above take precedence over `netdata.conf`.

Netdata keeps up to 1 GB of history in each of its three storage tiers. To use less space, add this to `netdata.conf`:

```ini
[db]
  dbengine tier 0 retention size = 256MiB
  dbengine tier 1 retention size = 128MiB
  dbengine tier 2 retention size = 64MiB
```

Backups include the configuration and the identity of the host, but not the metrics history.

## Using it with the Netdata integration

The [Netdata integration](https://www.home-assistant.io/integrations/netdata/) works with its default host and port.

## Security

The app needs broad access to the host to monitor it:

- `host_pid`, `SYS_PTRACE` and `SYS_ADMIN` let it inspect processes and containers.
- `SYS_RAWIO` lets it query the drives you choose. It cannot open any other drive.
- `host_network` lets it read the host's network interfaces.

With protection mode off, this is close to full control of the host for anyone who takes over the app's root
processes. Netdata itself runs as an unprivileged user, and only its collector plugins and a small naming
script run as root.

The app does not ask for Docker API access or full hardware access. An AppArmor profile stops it from mounting
file systems anywhere except at `/sys/fs/cgroup`, where it needs a view of the host's control groups.

### Verifying the image

Each image comes with signed proof of the commit and the CI run that built it. To check it, use the
[GitHub CLI](https://cli.github.com/) with the version you have installed:

```shell
gh attestation verify oci://ghcr.io/elliot/app-netdata:0.1.3 \
  --repo elliot/home-assistant-netdata --source-ref refs/heads/main
```

Images before 0.1.3 do not have this. Home Assistant does not check it for you.

## Limitations

- Docker health status is not available, because it needs the Docker API.
- The NetFlow and sFlow collector is off, because it would accept traffic from the whole network.

## License

The packaging is licensed under Apache-2.0. Netdata is licensed under GPL-3.0-or-later, and its dashboard under
the Netdata Cloud UI License.
