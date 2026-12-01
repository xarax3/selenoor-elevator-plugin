# Selenoor Elevator for Jira — initial compatibility release

This release packages the licensed Elevator app with Selenoor branding. The plugin key and upstream app versions are preserved so existing license behavior remains unchanged.

| File | Plugin version | Jira compatibility evidence |
|---|---:|---|
| `selenoor-elevator-jira9.jar` | 3.11.5 | Upstream descriptor range: Jira 9.7–9.16.1; verify the exact deployment type against the target instance. |
| `selenoor-elevator-jira10.jar` | 4.0.0 | Upstream Data Center range: Jira 10.0–10.5.1. |
| `selenoor-elevator-jira11.jar` | 4.0.0 | Jakarta-transformed from 4.0.0; runtime installation was previously verified on Jira 11.0.1. |

The Jira 11 artifact is not an upstream vendor release. Compatibility outside the recorded versions, JSM automation, workflow post-functions, custom fields, notification channels, and real-data migration are not claimed as verified by this release. Review `elevator-analysis.md` and `ELEVATOR-JIRA11.md` before production rollout.

This project does not ship a Confluence app. The original source is unavailable; `recovered-source/` contains decompiler output and is not a buildable source tree.
