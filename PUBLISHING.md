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
| Pre-built images for `aarch64` and `amd64` | Published by CI to `ghcr.io/elliot/app-netdata` |
| Public Git repository | Done |
| Public container package on GHCR | Done |
| Test on a real Home Assistant installation | To do |

The Supervisor pulls the repository and its images without credentials, so both must be public.

## Still to do

1. Install the app from the store on a real Home Assistant host.
2. Make the `amd64-app-netdata` and `aarch64-app-netdata` packages public in their package settings. Home Assistant
   does not need them, but they let anyone check the images that make up `app-netdata`.
3. Remove `stage: experimental` when you are happy with it. Until then, the store shows a warning badge.
4. Announce it in the [community forum](https://community.home-assistant.io/c/projects/9).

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

From 0.1.3, images are signed with Cosign and have a signed GitHub attestation of the commit and CI run that built them.
CI verifies the attestation before it creates the tag and release.

## Who can publish

- Publishing needs a push or merge to `main`, and only the publish jobs get write access to the packages.
- Commits on `main` must be signed. GitHub signs the ones it creates when you squash or merge a pull request.
- `main` cannot be force-pushed or deleted. Version tags cannot be moved or deleted, and releases cannot be changed.
- Anyone with write access to the repository can still publish, and so can apps like Renovate. Give it to as few as
  possible.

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
