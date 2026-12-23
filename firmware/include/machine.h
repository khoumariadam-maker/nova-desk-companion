#pragma once
#include <math.h>
#include "behavior.h"

namespace nova {
struct Inputs {
    bool touch = false, imu = false, climate = false;
    float x = 0, y = 0, z = 1;      // acceleration in g
    float degrees = 0, rh = 0;      // Celsius, %RH
};

class Machine {
    Mood mode_ = Mood::IDLE;
    uint32_t entered = 0, active = 0, rawSince = 0, pressedAt = 0;
    uint32_t taps[cfg::angerCount] = {}, peaks[3] = {};
    unsigned tapsSeen = 0, peaksSeen = 0;
    bool raw = false, held = false, longSent = false;
    bool shocked = false, shaking = false;
    int tilt = 0;
    float lean = 0;

    void enter(Mood m, uint32_t now) { mode_ = m; entered = now; }

    // Maintain a sliding window, including across the millis() rollover.
    template<unsigned N>
    static unsigned record(uint32_t (&times)[N], unsigned& size, uint32_t now, uint32_t window) {
        unsigned kept = 0;
        for (unsigned i = 0; i < size; ++i)
            if (now - times[i] <= window && !(size == N && i == 0))
                times[kept++] = times[i];
        times[kept++] = now;
        return size = kept;
    }

public:
    explicit Machine(uint32_t now = 0) : entered(now), active(now) {}
    Mood mood() const { return mode_; }
    float gaze() const { return lean; }
    bool touching() const { return held; }
    void step(uint32_t now, const Inputs& in) {
        using namespace cfg;
        if (in.touch != raw) { raw = in.touch; rawSince = now; }
        if (held != raw && now - rawSince >= debounceMs) {
            held = raw;
            if (held) {
                pressedAt = active = now;
                longSent = false;
                const unsigned n = record(taps, tapsSeen, now, repeatMs);
                enter(n >= angerCount ? Mood::ANGRY : n == 2 ? Mood::EXCITED : Mood::HAPPY, now);
            }
        }
        if (held && !longSent && now - pressedAt >= longPressMs) {
            enter(Mood::SLEEPING, now);
            tapsSeen = 0;
            longSent = true;
        }

        const float mag2 = in.imu ? in.x*in.x + in.y*in.y + in.z*in.z : 1;
        lean += 0.24f * ((in.imu ? in.x : 0) - lean);
        const int direction = lean > tiltG ? 1 : lean < -tiltG ? -1 :
                              fabsf(lean) < tiltG * 0.7f ? 0 : tilt;
        const bool shock = mag2 >= shockG*shockG;
        const bool peak = mag2 >= shakeG*shakeG;
        if (!in.imu) peaksSeen = 0;
        if (!held && in.imu) {
            if (peak && !shaking && record(peaks, peaksSeen, now, 1000) >= 3) {
                enter(Mood::DIZZY, now);
                active = now;
            } else if (shock && !shocked && mode_ != Mood::DIZZY) {
                enter(Mood::SURPRISED, now);
                active = now;
            } else if (direction && direction != tilt && mode_ != Mood::DIZZY &&
                       mode_ != Mood::SURPRISED && mode_ != Mood::SLEEPING) {
                enter(Mood::CURIOUS, now);
                active = now;
            }
        }
        tilt = direction;
        shocked = shock;
        shaking = peak;
        if (mode_ == Mood::SLEEPING) return;
        const uint32_t duration = style(mode_).durationMs;
        if (duration && now - entered < duration) return;
        const bool outside = in.climate && (in.degrees < coldC || in.degrees > hotC ||
                                            in.rh < dryRH || in.rh > wetRH);
        const auto resting = now - active >= sleepMs ? Mood::SLEEPING :
                             now - active >= sleepyMs ? Mood::SLEEPY :
                             outside ? Mood::SAD : Mood::IDLE;
        if (resting != mode_) enter(resting, now);
    }
};
}
