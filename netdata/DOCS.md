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
| `cloud_claim_token` | empty | Connects the host to your Netdata Cloud space. |
| `cloud_claim_rooms` | empty | Netdata Cloud rooms to add the host to, separated by commas. |

## Changing the Netdata configuration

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
- `host_network` lets it read the host's network interfaces.

With protection mode off, this is close to full control of the host for anyone who takes over the app's root
processes. Netdata itself runs as an unprivileged user, and only its collector plugins and a small naming
script run as root.

The app does not ask for Docker API access or full hardware access. An AppArmor profile stops it from mounting
file systems anywhere except at `/sys/fs/cgroup`, where it needs a view of the host's control groups.

## Limitations

- SMART disk health is not available, because it needs full hardware access.
- Docker health status is not available, because it needs the Docker API.
- The NetFlow and sFlow collector is off, because it would accept traffic from the whole network.

## License

The packaging is licensed under Apache-2.0. Netdata is licensed under GPL-3.0-or-later, and its dashboard under
the Netdata Cloud UI License.
