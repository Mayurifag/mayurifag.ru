import argparse
import json
import re
import shutil
import subprocess
import sys
from pathlib import Path

SERVICES = {
    "Mayurifag/mayurifag.github.io": "mayurifag_github_io",
    "Mayurifag/mus": "mus",
    "Mayurifag/tg-ai-manager": "tg-ai-manager",
}


def parse_args():
    parser = argparse.ArgumentParser()
    parser.add_argument("--inventory", default="inventories/my-provision/inventory")
    return parser.parse_args()


def fail(message):
    print(message, file=sys.stderr)
    raise SystemExit(1)


def run(args, input_text=None):
    completed = subprocess.run(
        args,
        input=input_text.encode() if input_text is not None else None,
        capture_output=True,
        check=False,
    )

    if completed.returncode != 0:
        fail(f"{args[0]} failed with exit code {completed.returncode}")

    return completed.stdout.decode()


def inventory_hosts(inventory):
    output = run(["ansible-inventory", "-i", inventory, "--list"])
    try:
        data = json.loads(output)
    except json.JSONDecodeError as error:
        fail(f"Failed to parse ansible-inventory output: {error}")

    return {
        host: data["_meta"]["hostvars"][host]
        for host in data.get("sample", {}).get("hosts", [])
    }


def watchtower_host(host, data):
    enabled = data.get("watchtower_enabled", False)
    if not isinstance(enabled, bool):
        fail(f"{host} watchtower_enabled must be a boolean")
    if not enabled:
        print(f"Skipping {host}: watchtower_enabled is false")
        return None

    server_hostname = data.get("server_hostname")
    watchtower_subdomain = data.get("watchtower_subdomain")
    watchtower_http_api_token = data.get("watchtower_http_api_token")
    ssh_host = str(data.get("ansible_host") or host)
    ssh_user = str(data.get("ansible_user", ""))
    ssh_port = str(data.get("server_ssh_port", ""))
    values = {
        "server_hostname": server_hostname,
        "watchtower_subdomain": watchtower_subdomain,
        "watchtower_http_api_token": watchtower_http_api_token,
        "ssh_host": ssh_host,
    }
    missing = [
        name
        for name, value in values.items()
        if not isinstance(value, str) or not value
    ]

    if missing:
        fail(f"{host} is missing vars: {', '.join(missing)}")

    domain = f"{watchtower_subdomain}.{server_hostname}"
    if not re.fullmatch(r"[\w-]+(?:\.[\w-]+)+\.?", domain):
        fail(f"{host} must have a literal Watchtower hostname")
    if any(char.isspace() for char in watchtower_http_api_token):
        fail(f"{host} watchtower_http_api_token must not contain whitespace")

    return {
        "ssh_target": f"{ssh_user}@{ssh_host}" if ssh_user else ssh_host,
        "ssh_port": ssh_port,
        "base_url": f"https://{domain}/v1/update",
        "token": watchtower_http_api_token,
    }


def watched_containers(host):
    ssh_args = ["ssh", "-o", "RemoteCommand=none"]

    if host["ssh_port"]:
        ssh_args.extend(["-p", host["ssh_port"]])

    output = run(
        ssh_args
        + [
            "--",
            host["ssh_target"],
            "docker",
            "ps",
            "--format",
            "{{.Names}}",
            "--filter",
            "label=com.centurylinklabs.watchtower.enable=true",
        ]
    )
    return set(output.split())


def set_secret(repo, name, value):
    run(["gh", "secret", "set", name, "--repo", repo], input_text=value)


def main():
    args = parse_args()

    for command in ("ansible-inventory", "gh", "ssh"):
        if shutil.which(command) is None:
            fail(f"Missing required command: {command}")

    if not Path(args.inventory).is_file():
        fail(f"Inventory not found: {args.inventory}")

    hosts = inventory_hosts(args.inventory)

    if not hosts:
        fail("No Watchtower hosts found")

    targets = {repo: [] for repo in SERVICES}

    for host, data in hosts.items():
        endpoint = watchtower_host(host, data)

        if endpoint is None:
            continue

        containers = watched_containers(endpoint)
        found = []

        for repo, container in SERVICES.items():
            if container in containers:
                targets[repo].append(
                    {
                        # All app images are intentionally expected in GHCR, not Docker Hub.
                        "url": f"{endpoint['base_url']}?image=ghcr.io/{repo.lower()}:latest",
                        "token": endpoint["token"],
                    }
                )
                found.append(container)

        print(f"{host}: {', '.join(found) if found else 'no configured services'}")

    for repo, endpoints in targets.items():
        if not endpoints:
            fail(f"No running Watchtower-labelled container found for {repo}")

    print(f"Syncing Watchtower secrets for {len(SERVICES)} GitHub repo(s)")

    for repo, endpoints in targets.items():
        urls_secret = " ".join(endpoint["url"] for endpoint in endpoints)
        tokens = [endpoint["token"] for endpoint in endpoints]
        tokens_secret = (
            tokens[0]
            if all(token == tokens[0] for token in tokens)
            else " ".join(tokens)
        )

        print(f"Syncing {repo}: {len(endpoints)} endpoint(s)")
        set_secret(repo, "WATCHTOWER_TARGETS", f"{urls_secret}\n{tokens_secret}")

    print("Done")


if __name__ == "__main__":
    main()
