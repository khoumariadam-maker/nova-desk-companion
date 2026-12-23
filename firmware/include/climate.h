#pragma once
#include <stdint.h>
#include <math.h>

namespace nova {
// BME280 temperature and relative humidity only. Bosch BST-BME280-DS001,
// sections 4.2.2 and 8.1. H4/H5 share a byte and require sign extension.
struct Calibration {
    uint16_t t1;
    int16_t t2, t3, h2, h4, h5;
    uint8_t h1, h3;
    int8_t h6;

    static uint16_t le(const uint8_t* p) { return p[0] | (p[1] << 8); }
    bool decode(const uint8_t* t, uint8_t a1, const uint8_t* h) {
        t1 = le(t);
        t2 = int16_t(le(t+2));
        t3 = int16_t(le(t+4));
        h1 = a1;
        h2 = int16_t(le(h));
        h3 = h[2];
        h4 = int8_t(h[3])*16 + (h[4] & 15);
        h5 = int8_t(h[5])*16 + (h[4] >> 4);
        h6 = int8_t(h[6]);
        return t1 && t1 != 0xffff && t2 && h2;
    }
    bool convert(const uint8_t* fa, float& c, float& rh) const {
        const int rawT = (fa[0] << 12) | (fa[1] << 4) | (fa[2] >> 4);
        const int rawH = (fa[3] << 8) | fa[4];
        if (rawT == 0x80000 || rawH == 0x8000) return false;
        const float d = rawT/16384.f - t1/1024.f;
        const float fine = d * (t2 + d*t3/64);
        c = fine/5120;
        const float offset = fine - 76800;
        const float baseline = h4*64 + offset*h5/16384;
        const float gain = h2/65536.f * (1 + offset*h6/67108864 * (1 + offset*h3/67108864));
        const float humidity = (rawH - baseline) * gain;
        rh = fmaxf(0, fminf(100, humidity * (1 - h1*humidity/524288)));
        return c >= -40 && c <= 85;
    }
};
}
