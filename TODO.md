# Maintenance and handoff checklist

This is an index of existing frozen M0–M8 work, not a new roadmap. See ROADMAP.md and docs/DEVICE-VALIDATION.md. Stable v0.1.1 is published and the owner's actual distribution and managed lifecycle evidence is recorded. No outstanding defect presently requires a new release.

- [x] Published 0.1.1 and immutable artifact digests verified.
- [x] Functional font precedence/isolation candidate: 12 disposable Android16 lifecycle checks.
- [x] Stable distribution: 36 owned files, isolated manager/consumer, production update and resource preservation.
- [ ] Existing M7/M8 evidence limitations: Android15, explicit physical disconnection, complete actual consumer rendering/filter acceptance. Scope evidence accurately; do not repeat unchanged verified paths.
- [ ] Source-wide licensing decision remains owner-only; no new distribution rights implied.
- [ ] If downstream concrete resolver/resource defect occurs: reproduce with isolated fixture, fix only owned layer, verify backward compatibility and update evidence. Do not add VidSem-specific features here.

Current consumer pins: FSWidgets 0.2.0 and VidSem use GUI Config 0.1.1. See AGENTS.md for exact artifacts and resume protocol.
