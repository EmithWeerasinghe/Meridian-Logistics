# Offline mode (dataset)

Analyse the recorded attack with no running services — just the flat logs in
`../dataset/` and `grep`/`jq`. Use it for training, for authoring rules against
known-good data, or to work the chain on a laptop with nothing provisioned.

```
cd services/defender
less dataset/MANIFEST.md        # what each file holds
```

`queries.md` gives one `grep`/`jq` per stage that pulls the matching event out of
the dataset — the offline equivalent of each detection rule. Confirm every stage
is present, then validate the deployed detections against these logs and
experiment with tuning or new rules (see `../ATTACK-MAP.md`) before shipping them
to Wazuh.
