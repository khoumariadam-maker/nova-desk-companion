# The motion experiment · synthetic data only

**Decision.** Keep the existing autonomous reactions. The trained model runs in the advisory telemetry path. On this deliberately narrow fixture even a simple threshold baseline was competitive. Generalization to a real desk is unknown.

## Reproduce

From NOVA, `python ml/train.py` rebuilds [420 synthetic windows](../../ml/synthetic.jsonl), the [evaluation](../../ml/metrics.json), [browser weights](../../ml/model.js) and [C++ constants](../../firmware/include/gesture_model.h). `python ml/verify.py` checks provenance, generated tables, labels, portable C++, browser features, classification and the USB adapter. Tested with Python 3.14, NumPy 2.5.2, Node 20.20.2 and MSYS2 UCRT g++ 16.2.0. No training service or inference runtime required.

The [generator and trainer](../../ml/train.py) use seed 20261220. Ten synthetic sessions vary bias and amplitude. Each contains six examples per class. Analytic traces add hand-chosen impact pulses, rotation, oscillation and noise. The upright +Z convention requires confirmation with the actual IMU mount. Train on sim0–sim7, reserve sim8–sim9 in their entirety. Shared assumptions across these sessions make high scores unsurprising. Thresholds encode the same physical assumptions. The threshold comparison is a separate seven-way classifier and differs from NOVA's original event state machine.

A window has 32 successive [MPU-6050 samples](https://invensense.tdk.com/wp-content/uploads/2015/02/MPU-6000-Register-Map.pdf) at nominal 50 Hz. Each row holds three acceleration components in g and angular velocity about Z in degrees per second. At ±4 g and ±250 °/s, divide signed register values by 8192 and 131 respectively. The time between first and last sample is nominally 620 ms. Non-overlapping windows update at most once per 640 ms.

1. Extract min and max acceleration magnitude, RMS deviation from 1 g, average horizontal magnitude, mean and peak absolute yaw rate, mean and peak acceleration step norm, first and last eight-sample means of Z, then the corresponding absolute yaw means. The two “jerk” fields are differences in g per sample, without time normalization.
2. Divide each feature by its training standard deviation with a floor of 0.0001. Common centering cancels in differences.
3. Run two-center k-means within each labeled class, initializing with the point farthest from the mean then the point farthest from that first point. Stop at unchanged assignments or after 16 iterations. Export 14 prototypes and 12 scales.
4. [Embedded inference](../../firmware/include/gesture.h) chooses the nearest prototype by squared Euclidean distance. [Browser inference](../../ml/infer.js) additionally displays normalized relative weights proportional to exp(−d²/2) for each class's nearest prototype. These weights have no probability calibration. An out-of-distribution gesture still receives a label.

## Held-out synthetic evaluation

| Method | Correct / 84 | Accuracy | Macro precision | Macro recall | Macro F1 |
|---|---:|---:|---:|---:|---:|
| Rules | 84 | 1.0000 | 1.0000 | 1.0000 | 1.0000 |
| Learned prototypes | 82 | 0.9762 | 0.9796 | 0.9762 | 0.9760 |

Rows are true labels and columns are predictions in the order below. The rule matrix has 12 on every diagonal entry and zeros elsewhere. The learned matrix is

```text
stationary    12  0  0  0  0  0  0
picked_up      0 12  0  0  0  0  0
shaken         0  0 12  0  0  0  0
tilted         0  0  0 12  0  0  0
tapped         0  0  0  0 12  0  0
placed_down    0  0  0  0  0 12  0
carried        2  0  0  0  0  0 10
```

The two missed carrying events suggest collecting slow walks, low-motion holds and quiet desk negatives. First add true negatives and a rejection class or distance threshold on a separate calibration set. Never use these synthetic results as real accuracy.

## Verification · 20 December 2026

`python ml/verify.py` exited successfully. Selected output

```text
PASS regenerated synthetic data, export parity, provenance, bounds and grouped split
PASS protocol version, malformed and oversized fields, mute, rate, opt-in, wrap
PASS candidate GPIO uniqueness and reserved pad exclusion
PASS 420 C++ labels. Host average 2.679 us across 168000 windows, checksum 481600.
C++ window state 524 bytes. Float tables 720 bytes.
PASS all 420 JS feature vectors, rules, learned labels, scores and JSONL round trips
PASS mock, schema validation, identity gating, partial and oversized frames, TX, reconnect and loss
```

The first JS serialization comparison distinguished −0 and 0 after JSON normalization. The corrected check round-trips the expected JSON through the same serialization convention. The numeric feature and independent classification comparisons remain unchanged. The timing is a CPU host average for feature extraction and classification. It excludes sensor readout, buffering and USB. The static model requires 720 bytes of float coefficients before names and code. The host state occupies 524 bytes plus a 48-byte feature array and compiler-dependent stack. See [whole-image measurements](FIRMWARE.md). On hardware collect `us`, heap and stack high-water marks, then compare elapsed energy over matched classifier-enabled and disabled runs. With incremental power ΔP and measured inference time t, extra mean power ≈ ΔP × t / 0.64 s. No target latency or energy measurement exists.

## Collect independently labeled sessions

Only after separate hardware authorization, select a verified device and 50 Hz in the [local link](PROTOCOL.md). Retain 32 consecutive valid samples of one independently observed gesture. Reject gaps, repeated timestamps, restarts, clipping and windows straddling two labels. Use multiple performers, mounting orientations and days. Rotate to an upright +Z frame consistently before training and inference if needed. Record a short random session ID per participant/day, without names. Keep all windows from one session in the same partition.

`NovaML.capture(label,samples,session)` accepts 32 consecutive decoded NovaLink events and supplies the source from the adapter. It checks version, timestamps (18–30 ms intervals including rollover), IMU validity, bounds and consistent provenance. The timing guard allows jitter, so inspect raw intervals and reject poor acquisition sessions as well. The lower-level `NovaML.record(label,rows,session,source)` returns one JSONL line containing `v=1`, `hz=50`, label, source, session and rows. Use `device` only for physical samples. Other allowed sources are `mock`, `simulation` and `synthetic`. Store data locally with consent. Train outside the checked-in fixture directory, for example

```powershell
python ml/train.py --input sessionA.jsonl sessionB.jsonl sessionC.jsonl --test C --output private-run
```

The example assumes session IDs A, B and C. Use at least two training examples and one held-out example **per class**. Mixed provenance is rejected. The separate export contains no raw examples. Keep the default fixtures for regression. Review the resulting header, replay new labels independently and cross-compile an isolated profile before considering deployment. Transfer only with separate authorization.
