HOST ?= nnnnn
INVENTORY = inventories/my-provision/inventory
ARGS = $(filter-out $@,$(MAKECMDGOALS))
require_host = $(if $(strip $(HOST)),,$(error HOST must not be empty))
require_host_only = $(if $(ARGS),$(error $@ takes no arguments),$(require_host))
ifeq ($(OS),Windows_NT)
PYTHON ?= cmd /c python3
else
PYTHON ?= python3
endif
EDITORCONFIG_CHECKER ?= editorconfig-checker

-include makefiles/private.mk
