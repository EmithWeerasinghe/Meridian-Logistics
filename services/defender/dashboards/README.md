# Dashboards

Optional, for a host running OpenSearch Dashboards. Lite mode omits the Wazuh
web dashboard to fit its memory budget, so review there uses the Wazuh CLI/API
and `alerts.json`; on a larger host that adds OpenSearch Dashboards, import
`meridian-soc.ndjson`
(**Stack Management → Saved Objects → Import**). It defines an index pattern over
the Wazuh alerts and the **Meridian SOC** dashboard.

Panels:

1. **Kill-chain timeline**: alert count over time, split by `rule.groups`
   (`meridian_stage1` … `meridian_stage8`), so the eight stages appear in order.
2. **ATT&CK coverage**: alerts grouped by `rule.mitre.id`, showing which
   techniques fired across all eight stages.
3. **Top sources**: `data.srcip` for the web and SSH stages (operator vs. DMZ).
4. **Host-correlation stages**: a saved search over the host-correlated stages
   (2, 3, 6, 7), for validation and rule tuning.

The NDJSON is a minimal, importable starting point; extend the panels in the UI
and re-export. Field names assume the Wazuh alerts index (`wazuh-alerts-*`) and
the Wazuh + Suricata decoders.
