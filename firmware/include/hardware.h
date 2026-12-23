#pragma once
#include "machine.h"
#include "climate.h"

namespace nova {
class Hardware {
    bool screen = false, motion = false, ambient = false, pixels = false;
    uint32_t lastProbe = 0, lastAmbient = 0, lastMotion = 0, noteAt = 0, lastReport = 0;
    uint16_t offset = 1024, pitch = 0;
    uint8_t phase = 0;
    const uint8_t* pending = nullptr;
    Calibration trim = {};
    float baseline = 0;
    uint32_t rawTouch = 0;
    uint8_t warmup = 0;
    float gyroZ = 0;

    void probe(uint32_t now);
    bool readTouch();
    bool readMotion(Inputs& in);
    bool readAmbient(Inputs& in);
    void cheeks(const Style& s);
public:
#ifdef NOVA_AWAKENING
    bool muted = true;
    void silence();
    bool displayOK() const { return screen; }
    uint32_t motionAt() const { return lastMotion; }
    float yawRate() const { return gyroZ; }
#endif
    void begin();
    void sample(uint32_t now, Inputs& in);
    void express(uint32_t now, Mood m);
    void tick(uint32_t now);
    bool ready() const { return screen && offset == 1024; }
    bool transferring() const { return screen && offset < 1024; }
    void submit(const uint8_t* buffer);
    void report(uint32_t now, const Inputs& in, Mood m);
};
}
