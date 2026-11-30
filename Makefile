# Meridian Logistics — build and lifecycle for the three-VM CTF range.
# Pipeline: Packer builds a pinned Debian base box -> Vagrant brings up the
# three VMs on an isolated VMware network -> Ansible provisions them.

SHELL := /bin/bash
.DEFAULT_GOAL := help

include versions.env
export

# Disable Vagrant's startup version-check ("checkpoint"); on an isolated/filtered
# network it hangs vagrant for minutes. Keeps builds non-interactive and fast.
export VAGRANT_CHECKPOINT_DISABLE := 1

PROFILE      ?= lite
PACKER_DIR   := infra/packer
VAGRANT_DIR  := infra/vagrant
ANSIBLE_DIR  := infra/ansible
ARTIFACT_DIR := artifacts
SCRIPTS_DIR  := infra/scripts
# Large build output goes to MERIDIAN_BUILD_ROOT (off C:) when set, else ./output.
BOX_OUT      := $(if $(MERIDIAN_BUILD_ROOT),$(MERIDIAN_BUILD_ROOT)/packer-output,$(PACKER_DIR)/output)

.PHONY: help preflight build artifacts start-lite start-full reset test validate clean replay offline

help:
	@echo "Meridian Logistics range"
	@echo "  make build        Build the pinned Debian base box with Packer"
	@echo "  make start-lite   Bring the range up in Lite mode (16 GB laptop)"
	@echo "  make start-full   Bring the range up in Full mode"
	@echo "  make reset        Destroy all VMs and clear local state"
	@echo "  make test         Run chain and control tests against the range"
	@echo "  make validate     Validate Packer/Ansible config and version pins"
	@echo "  make artifacts    (Re)generate CTF artifacts into artifacts/out/"
	@echo "  make replay       Defender-only: replay the recorded attack into the SIEM"
	@echo "  make offline      Point at the offline log dataset (no running services)"
	@echo "  make clean        Remove generated artifacts and build output"

preflight:
	@bash $(SCRIPTS_DIR)/preflight.sh

build: preflight
	cd $(PACKER_DIR) && packer init . && packer build debian12.pkr.hcl
	bash $(PACKER_DIR)/retag-box.sh "$(BOX_OUT)/meridian-debian12.box" meridian/debian12

artifacts:
	$(MAKE) -C $(ARTIFACT_DIR) all

# Artifacts are generated in-guest by the Vagrant gen-artifacts provisioner
# (infra/vagrant/gen-artifacts.sh), so the range needs only the base box here.
# `make artifacts` still generates them host-side when a Unix build host is used.
start-lite: build
	cd $(VAGRANT_DIR) && MERIDIAN_PROFILE=lite vagrant up

start-full: build
	cd $(VAGRANT_DIR) && MERIDIAN_PROFILE=full vagrant up

reset:
	cd $(VAGRANT_DIR) && vagrant destroy -f || true
	rm -rf $(VAGRANT_DIR)/.vagrant

test:
	cd tests && python -m pytest -q
	cd tests && python solve_all.py

replay:
	cd $(VAGRANT_DIR) && vagrant ssh meridian-defender -c "sudo /opt/range/replay/replay.sh"

offline:
	@echo "Offline dataset: services/defender/dataset/"
	@echo "Queries:         services/defender/offline/queries.md"

validate: preflight
	cd $(PACKER_DIR) && packer validate debian12.pkr.hcl
	cd $(ANSIBLE_DIR) && ansible-lint site.yml

clean:
	$(MAKE) -C $(ARTIFACT_DIR) clean
	rm -rf $(PACKER_DIR)/output $(PACKER_DIR)/*.box
