# Internal git (Gitea)

Hosts internal repositories, including `meridian-infra`, whose history carries
the Stage 6 material (docs/DESIGN.md §7.3).

Version pinned in `infra/ansible/group_vars/all/versions.yml` (`gitea_version`).
Config template: `app.ini.j2`. The `meridian-infra` repository is generated
from the build seed by `artifacts/git/make_repo.py` and deployed by the
`internal_git` role.
