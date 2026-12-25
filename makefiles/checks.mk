.PHONY: ci
ci:
	$(EDITORCONFIG_CHECKER)
	ansible-playbook -i inventories/sample/inventory --syntax-check provisioning.yml clean_hosts.yml sshconfig.yml
	ansible-lint --offline
	yamllint .
	markdownlint-cli2
