# Dashboards

Import `meridian-soc.ndjson` into Wazuh / OpenSearch Dashboards
(**Stack Management → Saved Objects → Import**). It defines an index pattern over
the Wazuh alerts and the **Meridian SOC** dashboard.

Panels:

1. **Kill-chain timeline** — alert count over time, split by `rule.groups`
   (`meridian_stage1` … `meridian_stage8`), so the eight stages appear in order.
2. **ATT&CK coverage** — alerts grouped by `rule.mitre.id`, showing which
   techniques fired and which are still dark (the four authoring gaps).
3. **Top sources** — `data.srcip` for the web and SSH stages (operator vs. DMZ).
4. **Open gaps** — a saved search over the stages with no built rule, as a
   reminder of what to author.

The NDJSON is a minimal, importable starting point; extend the panels in the UI
and re-export. Field names assume the Wazuh alerts index (`wazuh-alerts-*`) and
the Wazuh + Suricata decoders.
