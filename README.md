# Selenoor Elevator for Jira

Selenoor-branded distribution of the licensed Elevator app for Jira. It provides on-call rosters, issue escalation, work distribution, and notifications.

## Jira packages

| Jira line | Package version | Evidence |
|---|---:|---|
| Jira 9 | 3.11.5 | Upstream descriptor advertises 9.7–9.16.1. |
| Jira 10 | 4.0.0 | Upstream Data Center package advertises 10.0–10.5.1. |
| Jira 11 | 4.0.0 | Transformed Jakarta package; previously runtime-tested on Jira 11.0.1. |

Use the matching JAR from the GitHub Release. Do not install the Jira 10 `javax.*` JAR on Jira 11. Keep the existing app key and version to preserve the app's UPM license behavior.

## Build and verification

The upstream JARs are the inputs because original source and build metadata are not available. The release workflow checks their recorded SHA-256 values, applies the canonical Selenoor logo and vendor metadata, transforms the Jira 10 package for Jira 11, and validates all three outputs. Decompiled Java under `recovered-source/` is for inspection only; it is not the source of the release build.

Run the local checks:

```bash
python3 -m unittest discover -s tests -v
sha256sum --check SOURCE-SHA256SUMS
```

Release builds also require Java and network access to Maven Central for Eclipse Transformer 1.0.0.

## Scope and limits

- Jira only. Confluence is out of scope unless a Confluence-specific product is requested.
- Jira 11 is a transformed binary, not a separately compiled upstream release.
- The Jira 11 runtime evidence is limited to 11.0.1; verify the exact target before production rollout.
- JSM automation, workflow functions, notification channels, and migration from populated Jira data need separate regression checks.
- The Selenoor website must not link to these JARs directly. Installer requests go through the website contact route.
