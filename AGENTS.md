# Instructions

## General Repo Rules

Assume the latest stable OS and application versions. Do not add compatibility branches for older releases.

`POST_INSTALL.md` is for fresh installations. Include a step only if it applies after the first deployment on a new host.
Keep upgrade and migration instructions out of this guide. Do not add a scope reminder to the guide itself.

Do not add or keep one-time migration or cleanup tasks for retired state once cleanup is complete on all managed hosts.
Remove the task and its dedicated tags.

Docker-published ports must bind to loopback with `127.0.0.1:host:container` unless intentionally public. Public
exceptions require a matching UFW allow rule; current baseline public ports are SSH, Traefik `80/tcp`, `443/tcp`,
`443/udp`, and 3x-ui Hysteria2 UDP.

Add `no_log: true` to Ansible tasks that include API tokens, passwords, bearer tokens, private keys, or generated
secrets in module arguments.

After provisioning an app with its own login, save its credentials in the user's KeePassXC database. Follow
`~/airules/passwords.md`; look up the app's exact URL first to avoid duplicate entries.

Use Tinyauth for private apps without native authentication. Apps with proper native login should use their own
authentication by default; do not add a second login gate unless explicitly requested. Preserve public share links and
API/MCP access while verifying that private content still requires authentication.

For an app already protected by Tinyauth, lack of native authentication is intentional. Do not flag it or recheck its
access controls during routine log reviews unless authentication or routing changed, or there is evidence of a bypass.

`debug on <name>` = read-only ssh inspection on host reachable via `ssh <name>`. Run diagnostic commands only (logs,
status, configs). Never mutate server state. For changes, edit ansible files in repo and deploy via
`make deploy <role>`. You maybe need to override `RemoteCommand=none`.

Do not expose real SSH host aliases in instructions, skills, docs, or examples. Use placeholders like `<host>` or
`<production-host>`; discover concrete aliases from inventory only when executing commands.

The default `HOST` in `makefiles/config.mk` intentionally targets a production server. Keep it as the deployment default.

`inventories/sample/group_vars/all.yml` and `inventories/my-provision/group_vars/all.yml` must stay structurally
identical (same keys, order, comments). Only values differ: sample uses `change_this`/placeholders, my-provision holds
real production values. When editing one, mirror the change in the other and dont forget to encrypt file back.

Use lazy loading for detailed repo-specific rules. When a task matches one of the references below, read only the
relevant file before acting. Treat loaded rules as mandatory repo instructions.

Load these files only when relevant. Unlock git-crypt-protected files locally.

- OpenCloud config, POSIX storage, NATS state -> `./airules/opencloud.md`
- Docker daemon options, live restore -> `./airules/docker.md`
- Traefik CrowdSec plugin and Traefik startup warnings -> `./airules/traefik.md`
- Homelab, home router/LAN, router SSH keys, Proxmox, Home Assistant, Immich, private DNS/TLS -> `./HOMELAB.md`
- GL.iNet Beryl AX travel router -> `./TRAVEL-ROUTER.md`
- Home Assistant configuration, HomeKit, dashboards, vacuum -> `./airules/home-assistant.md`

If several areas apply, load all matching files. Do not preemptively load unrelated rule files.

## sshconfig bootstrap general VPS server to needed state

`make sshconfig` is first-bootstrap only for hosts still on provider SSH. Never run it on a ready host; use the
inventory SSH port and a narrowly scoped Ansible deploy for ready-host SSH changes. It is meant to only run once per
server as first ansible setup run.

Do not edit `sshconfig.yml` unless the user explicitly asks. It must stay minimal: only enough setup to make the main
Ansible provisioning applicable.
