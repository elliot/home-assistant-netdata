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
| Pre-built images for `aarch64` and `amd64` | Published by CI to `ghcr.io/elliot/app-netdata`, private for now |
| Public Git repository | To do |
| Public container package on GHCR | To do |
| Test on a real Home Assistant installation | To do |

The Supervisor pulls the repository and its images without credentials, so both must be public.

## Making it public

1. Install the app on a real Home Assistant host. See **Development** in `README.md`.
2. Make the repository public in **Settings > General**.
3. Release a new version to publish the first signed images. See **Releases**.
4. Make the `app-netdata`, `amd64-app-netdata` and `aarch64-app-netdata` packages public in their package settings.
5. Turn on **Private vulnerability reporting**, **Secret scanning** and **Push protection** in **Settings > Advanced
   Security**. In **Settings > Actions > General**, require approval for all external contributors.
6. Add the repository to Home Assistant and install the app from the store.
7. Remove `stage: experimental` when you are happy with it. Until then, the store shows a warning badge.
8. Announce it in the [community forum](https://community.home-assistant.io/c/projects/9).

## Releases

Releases are automatic. Every push to `main` with a `fix:` or `feat:` commit that changes files in `netdata/` starts one:

1. CI runs the tests.
2. [release-please](https://github.com/googleapis/release-please) opens a pull request with the new version and
   changelog, and CI merges it. `fix:` raises the patch version. `feat:` or a breaking change raises the minor version.
3. CI runs the tests again, publishes the images to GHCR, and then creates the tag and GitHub release.

The changelog comes from the commit messages, so write them for users. Published versions are never overwritten.
If step 3 fails, users see an update that they cannot install yet. Rerun the failed jobs, or push a fix.

To release without such a commit, push an empty one:
`git commit --allow-empty -m "chore: release 0.2.0" -m "Release-As: 0.2.0"`.

Images are not signed while the repository is private, because signing records its name in Sigstore's public log.

## CI security

GitHub only runs actions that are pinned to a commit SHA and on the allowlist in **Settings > Actions > General**.
If you use an action from a new author, add it there first.

[Socket Firewall](https://github.com/SocketDev/sfw-free) blocks known malicious Python packages while CI installs them.

## Security rating

Home Assistant shows a rating next to each app. This app gets 4 out of 8:

| Setting | Effect |
| --- | --- |
| Base | 5 |
| `ingress` | +2 |
| Custom AppArmor profile | +1 |
| `SYS_ADMIN`, `SYS_PTRACE` and `SYS_RAWIO` | -1 |
| `host_network` | -1 |
| `host_pid` | -2 |

Adding `docker_api` or `full_access` would drop it to 1.
