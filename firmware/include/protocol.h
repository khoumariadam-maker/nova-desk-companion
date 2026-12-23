#pragma once
#include <string.h>
#include "behavior.h"

namespace nova {
struct Protocol {
    char line[40] = {};
    unsigned used = 0, rate = 2;
    bool learn = false;
    bool discard = false, mute = true, preview = false;
    uint32_t previewStart = 0;
    Mood manual = Mood::IDLE;
    enum Result { Pending, Invalid, Rate, Mute, Face, Learn };
    Result receive(char c, uint32_t now) {
        if (c != '\n') {
            if (c < ' ' || c > '~' || used >= sizeof(line)-1) discard = true;
            if (!discard) line[used++] = c;
            return Pending;
        }
        line[used] = 0;
        used = 0;
        if (discard) { discard = false; return Invalid; }
        if (!strcmp(line, "N2 RATE 2")) rate = 2;
        else if (!strcmp(line, "N2 RATE 10")) rate = 10;
        else if (!strcmp(line, "N2 RATE 50")) rate = 50;
        else if (!strcmp(line, "N2 MUTE 0")) { mute = false; return Mute; }
        else if (!strcmp(line, "N2 MUTE 1")) { mute = true; return Mute; }
        else if (!strcmp(line, "N2 LEARN 0")) { learn = false; return Learn; }
        else if (!strcmp(line, "N2 LEARN 1")) { learn = true; return Learn; }
        else if (!strncmp(line, "N2 FACE ", 8)) {
            for (unsigned i=0; i<sizeof(styles)/sizeof(styles[0]); ++i)
                if (!strcmp(line+8,styles[i].name)) {
                    manual = Mood(i);
                    preview = true;
                    previewStart = now;
                    return Face;
                }
            return Invalid;
        } else return Invalid;
        return Rate;
    }
    Mood shown(uint32_t now, Mood normal) {
        if (now-previewStart >= 3000) preview = false;
        return preview ? manual : normal;
    }
};
}
