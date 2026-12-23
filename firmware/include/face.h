#pragma once
#include <math.h>
#include <string.h>
#include "behavior.h"

namespace nova {
// One page-ordered SSD1306 framebuffer. No dependency on Arduino, I2C or a clock.
class Face {
    struct Shape {
        float width, height, slope, arch, hole, shear, y, lid, spiral;
        void approach(const Shape& target, float f) {
            width += f * (target.width - width);
            height += f * (target.height - height);
            slope += f * (target.slope - slope);
            arch += f * (target.arch - arch);
            hole += f * (target.hole - hole);
            shear += f * (target.shear - shear);
            y += f * (target.y - y);
            lid += f * (target.lid - lid);
            spiral += f * (target.spiral - spiral);
        }
    };

    static Shape pose(Mood m, bool right) {
        switch (m) {
            case Mood::HAPPY:     return {18, 4, 0, 14, 0, 0, -6, 0, 0};
            case Mood::SAD:       return {17, 7, -0.37f, 0, 0, 0, 3, 0, 0};
            case Mood::ANGRY:     return {17, 11, 0.45f, 0, 0, 0, 3, 0.20f, 0};
            case Mood::SLEEPY:    return {18, 10, 0, 0, 0, 0, 2, 0.85f, 0};
            case Mood::SLEEPING:  return {17, 2, 0, 0, 0, 0, 4, 0, 0};
            case Mood::SURPRISED: return {13, 20, 0, 0, 1, 0, 0, 0, 0};
            case Mood::DIZZY:     return {15, 15, 0, 0, 0, 0, right ? 4.f : -3.f, 0, 1};
            case Mood::CURIOUS:   if (right) return {13, 9, 0, 0, 0, 0, 2, 0.72f, 0};
                                   return {12, 19, 0, 0, 0, 0, -1, 0, 0};
            case Mood::EXCITED:   return {11, 17, 0, 0, 0, 0.19f, 0, 0, 0};
            default:              return {11, 16, 0, 0, 0, 0, 0, 0, 0};
        }
    }

    Shape eye[2] = {pose(Mood::IDLE, false), pose(Mood::IDLE, true)};
    float look[2] = {};
    uint8_t frame[1024] = {};
    uint32_t previous = 0;

    void pixel(int x, int y) {
        if (unsigned(x) < 128 && unsigned(y) < 64)
            frame[128 * (y >> 3) + x] |= uint8_t(1u << (y & 7));
    }

    void draw(int i, float blink, float t) {
        const Shape& s = eye[i];
        const int sign = i ? -1 : 1;
        const int cx = int((i ? 90 : 37) + look[i] + 0.5f);
        const int cy = int(32 + s.y + 1.6f * sinf(t * 2.1f + i * 0.22f));
        const float h = fmaxf(1.5f, s.height * blink);
        const float r = fminf(h, fminf(7, s.width));
        // Invert each deformation at the output pixel. Forward mapping would
        // leave pinholes when the angry brow stretches the outer eye.
        for (int row = -24; row <= 24; ++row) {
            for (int col = -21; col <= 21; ++col) {
                const float x = col - sign*s.shear*row;
                const float u = x * sign;
                const float slope = s.slope * u * blink;
                const float arch = s.arch * u*u / (s.width*s.width) * blink;
                const float y = s.slope > 0 ?
                    (row - arch - slope*0.55f) / fmaxf(0.25f, 1 - slope*0.55f/h) :
                    row - arch - slope;
                const float dx = fabsf(u) - (s.width - r);
                const float dy = fabsf(float(y)) - (h - r);
                if (dx > r || dy > r || (dx > 0 && dy > 0 && dx*dx + dy*dy > r*r)) continue;
                if (y < -h + s.lid * h) continue;
                if (s.hole > 0.05f && fabsf(x - look[i]*0.35f) < 5*s.hole &&
                    fabsf(float(y)) < 10*s.hole*blink) continue;
                if (s.spiral > 0.15f) {
                    const float distance = sqrtf(float(x*x + y*y));
                    const float angle = atan2f(float(y), u);
                    if (distance > 2 && cosf(distance*0.76f - angle + t*5) < 1.06f*s.spiral - 1)
                        continue;
                }
                pixel(cx + col, cy + row);
            }
        }
    }

public:
    const uint8_t* render(uint32_t now, Mood m, float gaze) {
        const float t = (now % 60000u) * 0.001f;
        const float blend = 1.0f - expf(-float(now - previous)/80);
        previous = now;
        memset(frame, 0, sizeof frame);
        const float drift = m == Mood::IDLE ? sinf(t*1.45f) * 2.2f : 0;
        const float target = m == Mood::SLEEPING ? 0 : fmaxf(-10, fminf(10, gaze * 12 + drift));
        for (int i = 0; i < 2; ++i) {
            eye[i].approach(pose(m, i != 0), blend);
            look[i] += (target - look[i]) * blend * (i ? 0.73f : 1);
            const float phase = float((now + i*12u) % 3700u);
            const bool canBlink = m != Mood::SLEEPING && m != Mood::DIZZY;
            draw(i, canBlink ? fminf(1, fabsf(phase-2650)/95) : 1, t);
        }
        if (m == Mood::EXCITED) {
            const int size = int(4 + 1.8f*sinf(t*10));
            for (int j = -size; j <= size; ++j)
                for (int k = -1; k <= 1; ++k) {
                    pixel(118+j, 9+k);
                    pixel(118+k, 9+j);
                }
        }
        return frame;
    }
};
}
