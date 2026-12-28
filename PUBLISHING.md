# Publishing

Home Assistant has no central store to submit apps to. Users add the URL of a repository, and its apps then
appear in their app store. Publishing means making this repository and its images public.

## What the store needs

| Requirement | Status |
| --- | --- |
| `repository.yaml` in the root | Done |
| Valid `config.yaml`, checked by the app linter | Done, checked in CI |
| `README.md`, `DOCS.md`, `CHANGELOG.md`, `icon.png`, `logo.png`, translations | Done |
| Ingress that only accepts the Supervisor's address | Done, tested |
| Custom AppArmor profile | Done, tested in CI |
| Pre-built images for `aarch64` and `amd64` | Built in CI, pushed once the repository is public |
| Public Git repository | To do |
| Public container package on GHCR | To do |
| Test on a real Home Assistant installation | To do |

The Supervisor pulls the repository and its images without credentials, so both must be public.

## First release

1. Install the app on a real Home Assistant host. See **Development** in `README.md`.
2. Make the repository public in **Settings > General**.
3. Increase `version` in `netdata/config.yaml`, add it to `netdata/CHANGELOG.md`, and push to `main`.
   CI pushes `ghcr.io/elliot/app-netdata` with that version as its tag.
4. Make the `app-netdata`, `amd64-app-netdata` and `aarch64-app-netdata` packages public in their package settings.
5. Add the repository to Home Assistant and install the app from the store.
6. Remove `stage: experimental` when you are happy with it. Until then, the store shows a warning badge.
7. Announce it in the [community forum](https://community.home-assistant.io/c/projects/9).

CI does not push images while the repository is private. Signing an image records the repository's name in
Sigstore's public log.

## Later releases

The `version` in `config.yaml` is both the image tag and what triggers updates for users. Change it, and the
changelog, in every release. Renovate proposes Netdata updates twice a month. See **Dependency updates** in `README.md`.

## Security rating

Home Assistant shows a rating next to each app. This app gets 4 out of 8:

| Setting | Effect |
| --- | --- |
| Base | 5 |
| `ingress` | +2 |
| Custom AppArmor profile | +1 |
| `SYS_ADMIN` and `SYS_PTRACE` | -1 |
| `host_network` | -1 |
| `host_pid` | -2 |

Adding `docker_api` or `full_access` would drop it to 1.
