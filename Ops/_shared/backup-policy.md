# One verified backup set

Keep one current verified operational backup set per explicitly defined scope.
The clean architecture template is a reusable seed, not a copy of live projects.

1. Name the source scope, destination and exclusions. Do not recursively include
   backups, restore-test folders, caches, runtimes, downloads or model weights.
   Back up manifests/recovery instructions instead of reproducible installations.
2. Create the replacement separately. Verify hashes, archive readability and an
   isolated restore; check application/database integrity where applicable.
3. Only after those checks pass, atomically promote the replacement and prune
   superseded task-owned backups. A failure preserves the existing recovery copy.
4. Remove generated staging/restore-test folders after checking they are unused.
   Keep small active rollback data only while its change still needs qualification.
5. Record the retained path, checks and retention result without credentials.

One set gives one restore point; choose an off-device destination when protection
against source-device loss is required. This policy deploys no storage or schedule.
Human/ content, credentials and encryption recovery material need explicit scoped
owner instructions and appropriate protection; do not inspect them during cleanup.
