# Meridian Logistics — build and lifecycle for the three-VM CTF range.
# Pipeline: Packer builds a pinned Debian base box -> Vagrant brings up the
# three VMs on an isolated VMware network -> Ansible provisions them.

SHELL := /bin/bash
.DEFAULT_GOAL := help

include versions.env
export

PROFILE      ?= lite
PACKER_DIR   := infra/packer
VAGRANT_DIR  := infra/vagrant
ANSIBLE_DIR  := infra/ansible
ARTIFACT_DIR := artifacts
SCRIPTS_DIR  := infra/scripts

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
	vagrant box add --force --name meridian/debian12 \
		$(PACKER_DIR)/output/meridian-debian12.box

artifacts:
	$(MAKE) -C $(ARTIFACT_DIR) all

start-lite: build artifacts
	cd $(VAGRANT_DIR) && MERIDIAN_PROFILE=lite vagrant up

start-full: build artifacts
	cd $(VAGRANT_DIR) && MERIDIAN_PROFILE=full vagrant up

reset:
	cd $(VAGRANT_DIR) && vagrant destroy -f || true
	rm -rf $(VAGRANT_DIR)/.vagrant

test:
	cd tests && python -m pytest -q
	cd tests && python solve_all.py

replay:
	cd $(VAGRANT_DIR) && vagrant ssh meridian-defender -c "sudo /opt/meridian/replay/replay.sh"

offline:
	@echo "Offline dataset: services/defender/dataset/"
	@echo "Queries:         services/defender/offline/queries.md"

validate: preflight
	cd $(PACKER_DIR) && packer validate debian12.pkr.hcl
	cd $(ANSIBLE_DIR) && ansible-lint site.yml

clean:
	$(MAKE) -C $(ARTIFACT_DIR) clean
	rm -rf $(PACKER_DIR)/output $(PACKER_DIR)/*.box
