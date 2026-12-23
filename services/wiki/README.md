# Internal wiki (DokuWiki)

Seeded with internal documentation as realistic dressing. Not part of the attack
chain (docs/DESIGN.md §7); it provides context the player reads while pivoting.

Version pinned in `infra/ansible/group_vars/all/versions.yml` (`dokuwiki_version`).
Seed content is in `content/` and is deployed to the wiki by the `internal_wiki` role.
