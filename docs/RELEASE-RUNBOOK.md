# Jira release and rollback runbook

## Before production

1. Confirm the JAR matches the Jira major version and verify it against `SHA256SUMS`.
2. Take the normal Jira database and `JIRA_HOME` backups; record the current app version and license state.
3. Install the candidate on a staging instance with the same Jira/JSM version and app configuration. Confirm the app enables and check Jira logs for OSGi or Spring errors.
4. Exercise roster/rotation, escalation, notification, workflow, and JSM automation paths that the instance uses. For upgrades from an existing Elevator installation, rehearse against a database copy first.
5. Schedule production rollout with an owner and a maintenance window. Keep the current JAR and a tested backup available.

## Rollback

If the app fails to enable or core assignment/escalation behavior regresses, restore the prior compatible JAR and the coordinated Jira database/JIRA_HOME backup according to the site's recovery procedure. Do not downgrade only the JAR after schema upgrades have run on production.

## Evidence boundary

The recorded Jira 11.0.1 test was performed on the unbranded transformed artifact. The current pipeline changes only package metadata and images before normalizing archive metadata; still verify the branded candidate on the target Jira release before production. Jira 9 and Jira 10 production behavior must likewise be checked on the actual deployment versions. Confluence is not included.
