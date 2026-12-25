.PHONY: bootstrap
bootstrap:
	$(require_host_only)
	@echo "==> Target host: [$(HOST)]"
	ansible-playbook -i "$(INVENTORY)" clean_hosts.yml --limit "$(HOST)"

.PHONY: sshconfig
sshconfig:
	$(require_host_only)
	@echo "==> Target host: [$(HOST)]"
	ansible-playbook -i "$(INVENTORY)" sshconfig.yml --limit "$(HOST)"
