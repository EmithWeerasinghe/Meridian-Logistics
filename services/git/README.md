# Internal git (Gitea)

D2 provisional lean. Hosts internal repositories as realistic dressing. Not
load-bearing in the attack chain (docs/DESIGN.md §12.1 item 5).

Version pinned in `infra/ansible/group_vars/all/versions.yml` (`gitea_version`).
Config template: `app.ini.j2`. Seed repositories go in `repos/` (build phase).
