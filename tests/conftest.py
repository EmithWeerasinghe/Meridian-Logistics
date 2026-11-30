"""Shared fixtures: host addresses from the Ansible inventory."""
from pathlib import Path

import pytest
import yaml

INVENTORY = Path(__file__).parents[1] / "infra" / "ansible" / "inventory" / "hosts.yml"


@pytest.fixture(scope="session")
def hosts() -> dict:
    data = yaml.safe_load(INVENTORY.read_text(encoding="utf-8"))
    groups = data["all"]["children"]
    out = {}
    for group, spec in groups.items():
        for name, hostvars in spec["hosts"].items():
            out[group] = hostvars["ansible_host"]
    return out
