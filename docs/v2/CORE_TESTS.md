# Studio core verification · 20 December 2026

Run `node tests/awakening.cjs` from NOVA. The [test source](../../tests/awakening.cjs) imports the shipped [personality](../../studio/brain.js) and [motion](../../studio/motion.js) modules directly, using Node's built-in test runner and an in-memory substitute for browser storage. No browser, hardware or package installation is needed. The checks cover **software behavior**. Physical movement, power draw and sensor performance are unverified.

## Design of the checks

- Replay 210 simulated seconds with fixed event times. Compare the decisions, battery, logs, emotional history and memory at seed 42, then check that seed 400 changes the trace. Check the ten emotional dimensions stay bounded.
- Verify retention, malformed records, quota failures, inaccessible storage, an interrupted primary record, recovery from the prior generation, privacy and reset. Exercise the rollover from hour 23 to hour 0.
- Compare a familiar gesture with a first contact. Exercise rapid taps, a calming stroke, absence, exhausted reactions, dream timing, slow wake, automatic rest, 25-minute focus completion and dance cooldown.
- Step distance inside and outside the presence thresholds, time target loss and check the gaze returns close to center. Inject camera, workload, microphone, I²C, sensor, frozen-reading and supply faults separately. Exercise recovery and unaffected channels.
- Compare the eight power modes to their model parameters. Integrate one minute of simulated active discharge from full capacity. Check the result against 5.92 Wh at 85% efficiency, then double capacity and verify estimated duration doubles. Check charging, saturation, low and critical thresholds and transition to modeled deep sleep.
- Sample every bundled motion sequence and an out-of-range trajectory at 1 ms intervals. Estimate velocity and acceleration from first and second differences on both axes. Verify travel, speed, acceleration, completion, mid-flight calibration rejection, a latched stop, nonfinite input rejection, editor snapshot isolation and the small-target deadband. A commanded 20° change over 300 ms takes at least √(5.78 × 20 / 280) seconds under the default acceleration constraint.

## Faults found during development

The initial 11 groups returned 6 passes and 5 failures. An extra field in a recent event survived validation. Petting immediately after a rapid sequence added irritation. Three trajectory tests raised `ReferenceError: clamp is not defined` when importing motion alone in Node. A diagnostic run providing the missing function then exposed nonfinite motion propagation. The implementation now validates the event shape, gives petting its own response, bounds targets locally and rejects malformed motion data. The final suite also checks the exact prior generation on recovery and adds the hour-rollover and editor isolation cases.

## Recheck

Node 20.20.2, exit 0. Selected TAP output

```text
ok 1 - same seed and timed inputs replay the same decisions, history and energy
ok 2 - memory round-trip, retention, backup recovery and rejection of bad structures
ok 3 - quota denial, inaccessible storage, privacy, no retained events, factory reset
ok 4 - touch response reflects rapid repetition, contact type, energy and absence
ok 5 - sleep, dream, wake transition, inactivity and focus interval
ok 6 - distance hysteresis, target decay, camera loss and recovery
ok 7 - failure isolation, environment and supply recovery
ok 8 - eight power estimates, elapsed energy, capacity scaling, charge and reserve
ok 9 - all supplied keyframes respect travel, velocity and acceleration at 1 ms resolution
ok 10 - calibration rejects invalid/in-flight settings, supports travel limits and latches halt
ok 11 - malformed trajectories cannot propagate NaN
ok 12 - hour buckets roll over, history stays bounded and preference changes the response
ok 13 - queued motion is independent of editor mutations, tiny gaze inputs stay at rest
1..13
# tests 13
# suites 0
# pass 13
# fail 0
# cancelled 0
# skipped 0
# todo 0
# duration_ms 573.7862
```
