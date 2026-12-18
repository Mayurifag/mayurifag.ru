# Ansible playbook for provisioning my servers

[![Linters](https://github.com/Mayurifag/mayurifag.ru/actions/workflows/lint.yml/badge.svg)](https://github.com/Mayurifag/mayurifag.ru/actions/workflows/lint.yml)

## Requirements

On VPS - Debian 12+.
On VPS provider - opened ports: SSH (`server_ssh_port`), `80/tcp`, `443/tcp`,
`443/udp`, and role-specific public ports such as 3x-ui Hysteria2 UDP.
On Cloudflare - token (DNS propagated during setup)
On Linux/macOS - Ansible, GNU Make, and `git-crypt` for the encrypted inventory.

## Instructions

### Initial setup

~~~sh
git clone https://github.com/Mayurifag/mayurifag.ru.git
cd mayurifag.ru
make install-deps
~~~

For the existing production inventory, run `git-crypt unlock`. For a separate local inventory, copy the sample
once and replace its hosts and placeholders:

~~~sh
test ! -e inventories/private && cp -R inventories/sample inventories/private
~~~

To use this local inventory, set `INVENTORY = inventories/private/inventory` in the ignored `makefiles/private.mk`.
Remote deployment requires a Git-visible inventory.

### Production deployment

#### First deployment on a new VPS

Run `bootstrap` to clear stale local host keys. Follow its SSH instructions and verify the provider's host key
before continuing.

~~~sh
make bootstrap HOST='<host>'
~~~

Run `sshconfig` once while the provider's SSH login still works. Then provision the server.

~~~sh
make sshconfig HOST='<host>'
make deploy-all HOST='<host>'
~~~

#### Existing VPS

Omit `HOST` to use the default production server. Separate multiple tags with commas.

~~~sh
make deploy traefik,mus HOST='<host>'
~~~

#### Remote deployment (Windows)

Windows needs Git, OpenSSH, GNU Make and Python 3.11+. Use a trusted Linux SSH controller with Python 3.11+,
GNU Make, Ansible and the dependencies from `make install-deps`.

Create the ignored `makefiles/private.mk`:

~~~make
DEPLOY_REMOTE = <controller-ssh-destination>
# Only if the trusted controller needs your SSH agent:
# DEPLOY_FORWARD_AGENT = yes
~~~

~~~sh
make deploy <role> HOST='<production-host>'
make remote-sync # sync only
make remote-ci   # sync and run checks; requires the controller's CI tools
~~~

Unlock git-crypt locally first. Sync includes uncommitted and nonignored files and retains decrypted secrets under
`~/.cache/mayurifag-deploy/` on the controller. Agent forwarding is off by default. Bootstrap and secret-sync targets
remain local; Linux/macOS deployment stays local unless `DEPLOY_REMOTE` is set.

#### Optional steps

* Enroll this workstation in NetBird's `remote-admins` group from a host with
  NetBird enabled:

~~~sh
make deploy netbird_enroll HOST='<netbird-host>'
~~~

* Optional `tssh` over KCP requires the same UDP port in `~/.ssh/config`, UFW, and the provider firewall.
  The default UFW rules do not open this port. OpenSSH ignores the `#!!` directives.

~~~sh
# ~/.ssh/config
Host change_that_provider change_that_website.com
    HostName change.that
    User admin_user # Change user
    Port 2222 # change port
    #!! UdpMode KCP
    #!! TsshdPort 12345 # change this
~~~

## VPS Applications

This list changed a lot through years, I'm trying to remove things I do not use.

<!-- markdownlint-disable line-length -->

| Name                | Subdomain    | Auth | Watchtower | UFW ports                                   |
| :------------------ | :----------- | ---- | ---------- | ------------------------------------------- |
| 3x-ui               | `3x`         | app  | +          | `36500/udp` (Hysteria2)                     |
| BentoPDF            | `pdf`        | ldap | +          |                                             |
| Beszel              | `beszel`     | app  | +          |                                             |
| ConvertX            | `convert`    | ldap | +          |                                             |
| Docmost             | `doc`        | app  |            |                                             |
| EchoIP              | `ip`         | none | +          |                                             |
| Dynacat             | `rss`        | ldap | +          |                                             |
| Excalidraw          | `draw`       | none |            |                                             |
| Mini-QR             | `qr`         | ldap | +          |                                             |
| mayurifag.github.io |              | none | +          |                                             |
| mus                 | `mus`        | ldap | +          |                                             |
| Navidrome           | `navidrome`  | app  | +          |                                             |
| lldap               | `ldap`       | ldap | +          |                                             |
| MailFlow            | `mail`       | app  |            |                                             |
| NetBird             | `netbird`    | OIDC |            | `3478/udp` (STUN)                           |
| OpenCloud           | `cloud`      | ldap |            |                                             |
| OpenTodo            | `todo`       | app  |            |                                             |
| Portainer           | `portainer`  | app  | +          |                                             |
| SnapOtter           | `images`     | ldap | +          |                                             |
| TG AI Manager       | `tg`         | ldap | +          |                                             |
| Traefik / Crowdsec  | `traefik`    | ldap |            | `80/tcp`, `443/tcp`, `443/udp` (http3)      |
| Tinyauth            | `auth`       | OIDC | +          |                                             |
| Watchtower HTTP API | `watchtower` | app  | +          |                                             |

<!-- markdownlint-enable line-length -->

Refer to [POST_INSTALL.md](./POST_INSTALL.md) for after deployment info.

## Homelab

Proxmox, Home Assistant, Immich, HomeKit, Qwen, private DNS, and HTTPS are
documented in [HOMELAB.md](./HOMELAB.md) (git-crypt; unlock locally). `homelab.yml` separates the Proxmox
host and photo guest from VPS provisioning. Deploy with explicit inventory hosts
and tags.

Personal notes and `homelab/home-assistant/` configuration are git-crypt protected.

Notes:

* `ufw` also allows ssh tcp port
* `traefik` is not autoupdated because they add breaking changes on patch versions
* `opencloud` is not autoupdated because requires running migration scripts

### TODO

* [ ] **High priority:** Deploy SearXNG and configure it as web search for the local AI agent.
* [ ] **High priority:** Migrate remaining infrastructure to post-quantum keys. Public Traefik and the active
  VLESS/REALITY inbound already require hybrid key exchange. VPS SSH negotiates hybrid key exchange but still uses
  classical signatures for login and host identity.
  * [ ] **Hysteria2:** Require hybrid TLS 1.3 key exchange in 3x-ui, one VPS at a time. Verify authenticated
    connections from the clients in use.
  * [ ] **NetBird:** Upgrade the required peers, enable [native ML-KEM](https://docs.netbird.io/client/post-quantum-key-exchange)
    in permissive mode, and verify protection per peer before requiring it.
  * [ ] **Homelab HTTPS:** Upgrade the separate Traefik instance. Test Home Assistant, Immich, and Proxmox before
    requiring hybrid TLS. Test the proxy-to-Proxmox HTTPS connection separately.
  * [ ] **Encrypted Git history:** Plan a migration away from the classical `git-crypt` recipient envelope. Rewrapping
    the key will not protect old repository copies. Rotate any credentials that remain valid in those copies.
  * [ ] **SSH signatures:** Wait for a supported Debian package with
    [hybrid ML-DSA-44 + Ed25519](https://www.openssh.org/txt/release-10.4). Add login, Ansible peer, and host keys
    alongside the old keys. Verify manual SSH, Ansible, and trusted host-key distribution before retiring the old keys.
* [ ] Deploy LiteLLM on the VPS as a shared OpenAI-compatible gateway and migrate existing LLM clients.
  * [ ] Add an Ansible role for LiteLLM and PostgreSQL behind Traefik. Manage providers and model aliases in the
    [admin UI](https://docs.litellm.ai/docs/proxy/configuration/ui). Give each app its own key and model allowlist.
  * [ ] Connect the [ChatGPT subscription](https://docs.litellm.ai/docs/providers/chatgpt) via device login on the VPS.
    Keep `auth.json` writable across restarts, verify token refresh and replace the default Codex coding instructions
    with neutral instructions. Test `summarize` with GPT-6 Luna at normal (`medium`) reasoning.
  * [ ] Map the chezmoi `aiModels` roles (`fast`, `usual`, `smart`, `ultrathink`) to gateway aliases. Update
    `.chezmoidata.toml` and client templates, apply them and migrate apps configured directly on the computer.
    Verify each client and its fallbacks before removing old provider settings.
  * [ ] Point AIO Extension at the gateway using its URL, key and `summarize` alias. Verify streamed inline answers
    and follow-ups for articles and YouTube transcripts, with timestamps and SponsorBlock filtering. Omit video
    descriptions. Use the toolbar only, without a local helper, browser OAuth or ChatGPT website automation.
* [ ] Homelab follow-up: bare-metal network bootstrap. See [HOMELAB.md](./HOMELAB.md).
* [ ] 3x-ui: first add the Russian inbound to existing subscriptions; preserve Italian profiles and URLs.
  * [ ] Later test a Russia → Italy cascade and client migration; consider removing the Italian profile, not the server.

### On hold

* [ ] <https://github.com/pranshuparmar/witr> - wait debian 14 update
* [ ] Bandwhich - will require downloading binary to root - wait for deb repo
* [ ] When Tinyauth will be an OIDC provider
  * [ ] make it work for opencloud
  * [ ] Portainer - setup automatic LDAP
* [ ] zerobyte - webapp for restic backups - wait until developed stable version

### Thinking if I need it / probably wont do - ideas / notes

* [ ] Crowdsec - for several countries or specific shit first text into telegram to ban or not with a reason. Opencloud issue with PROPFIND perhaps needed to be whitelisted idk
* [ ] motd ideas
  * [ ] maybe also show taken ports?
* [ ] try <https://dockhand.pro/manual/> for possible portainer alternative
  * [ ] For now i think no need until replaces watchtower API
* [ ] try <https://github.com/stalwartlabs/stalwart> for email
  * [ ] Extract dns into another role?
* [ ] Add simple secret sharing app
  * [ ] Hemmelig - too much things, analytics and so on
  * [ ] also maybe url shorten like <https://github.com/anhostfr/nah.pet>
  * [ ] I also might need to share files
  * [ ] <https://github.com/Luzifer/ots> seems fine
* [ ] Watchtowerrr
  * [ ] use config.json for auth to dockerhub to prevent limits
* [ ] VPS security
  * [ ] Kernel params to have less /var/log/syslog noise - add to crowdsec btw
  * [ ] <https://madaidans-insecurities.github.io/guides/linux-hardening.html>
  * [ ] (wait for update) <https://github.com/docker/docker-bench-security>
  * [ ] (not sure) <https://github.com/quay/clair>
  * [ ] Make connection to docker through [proxy](https://github.com/wollomatic/socket-proxy)
  * [ ] <https://github.com/imthenachoman/How-To-Secure-A-Linux-Server>
* [ ] SSH tunnel/bastion
  * [ ] Cloudflare + tailscale ips only.
  * [ ] Is it compatible with ansible deployment then?
  * [ ] 443 traffic might be gone through cloudflare proxy then
  * [ ] Whitelist for cf/tailscale, more enforcing rules for spammers
  * [ ] cf rules for spammers?
  * [ ] proxies-cfg will work fine? ssh with proxies?
* [ ] Grimmory - for Kindle KOReader - sync progress and books download
* [ ] Grafana/Prometheus stack
* [ ] Track finances selfhosted
  * [ ] Has to support auto import crypto, ibkr, russian brokers, banks, georgian banks - no way today
  * [ ] Save data to opencloud
  * [ ] <https://github.com/we-promise/sure>
* [ ] ufw-docker integration
  * [ ] Maybe use <https://github.com/shinebayar-g/ufw-docker-automated>
  * [ ] Problem for docker is that on server reboot or else address of docker container is changing so rules have to be
        updated
  * [ ] Block everything. There are a lot of exceptions: ssh/web/dns/dhcp/ntp
  * [ ] open port if needed in each ansible role
  * [ ] IP Masquerading ?
  * [ ] research <https://github.com/capnspacehook/whalewall> (not updated though)
