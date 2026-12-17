# Host playbook — unconfigured

This clean template grants no administrative or deployment approval. Populate
only the information needed for actual work on the destination device:

- Host identifier, OS and approved filesystem roots.
- The normal unelevated working method and the supported elevation mechanism.
- Canonical external systems and credential-store pointers, never values.
- Owner-approved task scopes with direct human sources, limits and revocation.
- Runtime/tool availability and evidence needed for changes/recovery.

Do not copy another host's policy, sudo grant, account configuration, network
inventory or service definitions. Windows, Linux, macOS and constrained devices
have different controls. If necessary access is absent, report the exact gap;
do not disable UAC, authentication, encryption or other controls to work around it.
