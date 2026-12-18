# Post Install Instructions

This document outlines the manual steps required to configure services after
the Ansible deployment is complete.

## DNS / Email Routing

DNS is managed by the `traefik` role (subtag `dns`). It owns:

- `A @` and `A *` (DNS-only, points at server IP)
- `TXT @` SPF: `v=spf1 include:_spf.mx.cloudflare.net -all`
  (CF Email Routing forwards only; everyone else hard-rejected)
- `TXT _dmarc` (patched in place: enforces `p=reject; sp=reject` + strict
  alignment, preserves CF-generated rua UUID)
- Cloudflare Email Routing enable + catch-all `*@domain` -> `admin_email`

Cloudflare auto-manages MX and DKIM records (the role never touches them).
DMARC Management owns the rua UUID; the role only patches the policy fields
around it. Posture: domain receives mail via CF Routing, sends nothing.

The role preserves unrelated TXT records. If it finds more than one SPF
record at `@` or DMARC record at `_dmarc`, resolve the duplicates and
rerun `make deploy dns HOST=<host>`.

### Required Cloudflare API token scopes

Token at <https://dash.cloudflare.com/profile/api-tokens>:

- Zone    : DNS                     : Edit (LE DNS-01 + A/DMARC records)
- Zone    : Email Routing Rules     : Edit (catch-all rule)
- Account : Email Routing Addresses : Edit (destination state)

## NetBird with Tinyauth

NetBird's embedded identity provider remains the issuer for its dashboard and
clients. Tinyauth is an external login option; creating a Tinyauth OIDC client
alone does not register it with NetBird. Additional apps can use another entry
in `tinyauth_oidc_clients`; Google sign-in remains configured once in Tinyauth.

1. For initial setup, set `netbird_local_auth_disabled: false` in the host inventory.
   Under `tinyauth_oidc_clients.netbird`, set `enabled: true`, choose a `client_id`, and set `redirect_uri` to
   `https://{{ netbird_subdomain }}.{{ server_hostname }}/oauth2/callback`.
   Deploy `traefik`, `tinyauth`, and `netbird` on the target host. Finish
   NetBird's initial owner setup through its dashboard if needed.
2. In NetBird, open **Settings → Identity Providers → Add Identity Provider**.
   Choose **Generic OIDC**. Use name `Tinyauth`, client ID from
   `tinyauth_oidc_clients.netbird.client_id`, issuer
   `https://{{ tinyauth_subdomain }}.{{ server_hostname }}`, and client secret
   stored on the host at
   `{{ tinyauth_data_directory }}/netbird-oidc-client-secret`.
3. If NetBird shows a different callback URL, copy it into
   `tinyauth_oidc_clients.netbird.redirect_uri` and redeploy `tinyauth`.
4. Sign in through Tinyauth once. In the local owner's session, open **Users** and approve the Tinyauth account
   if it is pending. Transfer the **Owner** role to that account and verify **Owner** access in the Tinyauth session.
5. Set `netbird_local_auth_disabled: true` and redeploy `netbird`. This removes email login.
   With one external provider, NetBird redirects directly to Tinyauth.

## Docmost and OpenAI Codex

Docmost Community Edition runs at <https://doc.nnnnn.cfd>. Sign in directly
with `admin_email` and `admin_userldappassword`. Tinyauth is not used for Docmost.
Ansible creates the workspace owner only when the database has no workspace.

To share a page anonymously, open the page, click **Share / globe**, and enable
public sharing. Send the generated public link, not the private workspace URL.
Test it in a private browser window. Unpublished pages still require Docmost
authentication. Disable **Include subpages** unless child pages should be public.

The [official MCP server](https://docmost.com/docs/user-guide/mcp) requires a
Business or Enterprise license. For Community Edition, use
[@wisflux/docmost-local-mcp](https://github.com/wisflux/docmost-local-mcp).
It supports searching, reading, creating, and editing pages through Docmost's
internal API. It runs locally with Node.js 18+ and uses interactive Docmost login.

The local MCP server connects directly over HTTPS. No SSH tunnel is needed;
Docmost's own authentication and permissions apply.

Add this server to your managed Codex configuration, then apply it:

~~~toml
[mcp_servers.docmost]
command = "npx"
args = ["-y", "@wisflux/docmost-local-mcp@0.9.2", "--base-url=https://doc.nnnnn.cfd"]
startup_timeout_sec = 60
tool_timeout_sec = 180
~~~

For unmanaged Codex installations, the equivalent CLI command is:

~~~sh
codex mcp add docmost -- npx -y @wisflux/docmost-local-mcp@0.9.2 \
  --base-url=https://doc.nnnnn.cfd
~~~

Restart Codex. The first tool call opens a local sign-in window; use your
Docmost email and password. Ask: "List my Docmost spaces" or "Create a page
in General from these notes." No OpenAI API key is needed for this MCP bridge.

Set up backups for PostgreSQL (`pg_dump`), `{{ docmost_data_directory }}/storage`,
`app-secret`, and `db-password`.

## OpenCloud

Make sure that Personal space is generated. Things I have to restore:

- Obsidian (also update in docs)
- ejson folder ln
- my-provision folder ln
- Windows Portable apps shortcuts
- Windows - Available offline for Personal space
- Webdav requires token for now. Restore mobiles

## OpenTodo

On the first deployment, read the one-time setup code with `docker logs opentodo`
on the server. Open `https://{{ opentodo_subdomain }}.{{ server_hostname }}`,
enter the code, and create the owner account. Save the login in KeePassXC.

## 3x-ui (Xray)

### 1. Login

Default `admin` / `admin` at
`https://{{ threexui_panel_subdomain }}.{{ server_hostname }}`.

- Change credentials.
- **Subscription -> Reverse Proxy URI:**
  `https://{{ threexui_panel_subdomain }}.{{ server_hostname }}/sub/`.
- To publish a Happ routing profile, open **Settings → Subscription → Happ → Routing**.
  Enable routing and save the profile there. This is a subscription-wide setting.
  Do not list client subscription URLs in Traefik.

### 2. VLESS Reality (TCP/443)

Open **Inbounds → Add Inbound**.

- Protocol `vless`, Security `reality`.
- Transmission `XHTTP`, no flow.
- Listen on port 443 and set target and SNI to `{{ threexui_reality_domain }}`.
- Generate the REALITY key pair and save the inbound.

### 3. Hysteria 2 (UDP/`{{ threexui_hysteria2_port }}`)

Verify dumped certs:

~~~bash
docker exec 3x-ui ls /root/cert/certs /root/cert/private
~~~

Expect `{{ server_hostname }}.crt` in `certs/` and `.key` in `private/`. If
missing: check `docker logs 3x-traefik-certs-dumper` and
`docker logs traefik | grep acme`.

**Inbounds -> Add Inbound** (only if missing on Local or the remote node;
use that server's hostname below):

- Protocol `hysteria2`, Port `{{ threexui_hysteria2_port }}`.
- Stream Settings -> Final Mask -> UDP Masks -> `+` -> Type `salamander`,
  password = random 16+ chars.
- Masquerade `proxy`, URL `https://{{ server_hostname }}`,
  rewriteHost `true`.
- Cert `/root/cert/certs/{{ server_hostname }}.crt`,
  key `/root/cert/private/{{ server_hostname }}.key`,
  SNI `{{ server_hostname }}`.
- Bandwidth: leave default. Don't crank Brutal.
- Save.

On the primary panel, use **Attach Clients To…** to attach the existing VLESS
client to both Hysteria2 inbounds. Refresh its subscription in [Happ](https://www.happ.su/main/).
