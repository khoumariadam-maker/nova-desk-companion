#pragma once
#include <math.h>
#include <stdint.h>
#include "gesture_model.h"

namespace nova { namespace gesture {
struct Sample { float x, y, z, gz; };

struct Window {
    Sample data[32] = {};
    uint32_t last = 0;
    unsigned size = 0;
    int label = -1;
    void reset() { size = 0; label = -1; }
    int classify() const {
        float f[12] = {100};
        for (int i=0; i<32; ++i) {
            const auto &s = data[i];
            const float xy2 = s.x*s.x + s.y*s.y;
            const float a = sqrtf(xy2 + s.z*s.z);
            const float g = fabsf(s.gz);
            f[0] = fminf(f[0],a);
            f[1] = fmaxf(f[1],a);
            f[2] += (a-1)*(a-1)/32;
            f[3] += sqrtf(xy2)/32;
            f[4] += g/32;
            f[5] = fmaxf(f[5],g);
            if (i) {
                const Sample& p = data[i-1];
                const float dx=s.x-p.x, dy=s.y-p.y, dz=s.z-p.z;
                const float j=sqrtf(dx*dx+dy*dy+dz*dz);
                f[6] += j/31;
                f[7] = fmaxf(f[7],j);
            }
            if (i < 8) { f[8] += s.z/8; f[10] += g/8; }
            if (i >= 24) { f[9] += s.z/8; f[11] += g/8; }
        }
        f[2] = sqrtf(f[2]);
        for (int k=0; k<12; ++k) f[k] *= scales[k];
        int best = -1;
        float minDist = INFINITY;
        for (int i=0; i<14; ++i) {
            float dist = 0;
            for (int k=0; k<12; ++k) {
                const float diff = centers[i][k]-f[k];
                dist += diff*diff;
            }
            if (dist < minDist) { minDist = dist; best = i/2; }
        }
        return best;
    }
    bool push(uint32_t now, Sample s) {
        if (now-last > 30) reset();
        last = now;
        data[size++] = s;
        if (size < 32) return false;
        label = classify();
        size = 0;
        return true;
    }
};
}}
