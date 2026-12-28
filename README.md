# Netdata for Home Assistant

Home Assistant app repository for [Netdata](https://www.netdata.cloud/), a real-time monitoring agent.

[![Add this repository to your Home Assistant instance.](https://my.home-assistant.io/badges/supervisor_store.svg)](https://my.home-assistant.io/redirect/supervisor_store/?repository_url=https%3A%2F%2Fgithub.com%2Felliot%2Fhome-assistant-netdata)

- [Using the app](netdata/DOCS.md)
- [Publishing the app](PUBLISHING.md)

## Dependency updates

[Renovate](https://docs.renovatebot.com/) runs from GitHub Actions every Monday. It raises updates on the first and
third Monday of the month. A Netdata update also raises the app version, and you add the changelog entry before you merge.

It needs a repository secret named `RENOVATE_TOKEN`, because the built-in token cannot change workflow files.
Create a [fine-grained token](https://github.com/settings/personal-access-tokens/new) for this repository with read and
write access to **Commit statuses**, **Contents**, **Issues**, **Pull requests** and **Workflows**, and read access to
**Dependabot alerts**.

To raise updates straight away, run the **Renovate** workflow by hand and select **Raise updates now**.

## Development

You need Docker and [uv](https://docs.astral.sh/uv/).

```shell
uv run pytest
```

The tests build the image and run it with the flags the Supervisor would derive from `netdata/config.yaml`,
on a copy of the Supervisor's network. On Linux with AppArmor, add `--apparmor` to also enforce
`netdata/apparmor.txt`. CI always does this.

The tests do not run the Supervisor itself. To try the app in Home Assistant, copy the `netdata` directory to
`/local_apps` on your host and comment out `image` in its `config.yaml`, so that the host builds it.
You can also open this repository in its devcontainer, run `supervisor_run`, and then install the app with
`ha apps install local_netdata`.

> [!NOTE]
> This is an unofficial package. It is not affiliated with Netdata Inc.
