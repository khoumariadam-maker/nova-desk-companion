# Rev A review · 20 December 2026
The rover repository had an unborn main branch and untracked files. No prior Git history could establish provenance. The local NOVA repository covers only the original project tree. The reference PNG and journal remain outside it.

| Subsystem | Reusable evidence | Limits and debt |
|---|---|---|
| firmware | [10 ms sampling, asynchronous OLED driver](../../firmware/src/main.cpp), Arduino S3 on PlatformIO, host-testable Machine, generated behavior.h, climate compensation and monochrome Face, USB, piezo and RGB | Candidate pins only. N8 build has no PSRAM. No V1 learned policy, persistence or closed-loop movement. Polling performance needs a scope |
| simulation | [Six views](../../simulator/README.md), inline offline data, touch timing, hold, tilt, environment, local sound, PCB selection, BOM and drawing navigation | Independent JS policy tests selected outcomes, no physical stream. CSS product view enlarges OLED. Heuristic power and motion. Renderer and control logic share globals |
| electronics | [Electrical](../ELECTRICAL.md), [PCB](../PCB.md), [checks](../SCHEMATIC_CHECKS.md), KiCad 10 source, generated netlist, manifests, plots, CAM and visual assets | Final hash-matched review supersedes failed early routing. Two antenna silk warnings. 537 mA stress allowance, LDO heat, inrush, antenna and USB margins unresolved. Scripts can overwrite manual edits |
| mechanics | [Rev A](../../mechanical/README.md) 80 × 68 × 24 mm tray, cradle, bezel, STL generation and exploded drawing | No fit validation. No moving joint, battery or qualified display stack |
| QA | [Prior evidence](../TESTS.md), [environment](../../ENVIRONMENT_REPORT.md), Wokwi wiring, EN transient, replay, Playwright and package verification | Static signatures do not demonstrate Wokwi execution. No NOVA bench data. Rover experiments cannot validate this hardware |

Retain the dark graphite workbench, chartreuse highlights, white shell, glossy face, paired pixel eyes, cheek lights and the ten original silhouettes. Keep the old profiles and simulator reachable. Separate unverified design changes and generated data by revision.
