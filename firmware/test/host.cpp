#include <assert.h>
#include <stdio.h>
#include <string.h>
#include "machine.h"
#include "face.h"
#include "climate.h"

using namespace nova;

static void touch(Machine& m, uint32_t at, bool value) {
    Inputs in;
    in.touch = value;
    m.step(at, in);
    m.step(at + cfg::debounceMs, in);
}

static void gestures() {
    Machine m;
    Inputs in;
    in.touch = true;
    m.step(1, in);
    m.step(cfg::debounceMs, in);
    assert(m.mood() == Mood::IDLE);
    m.step(1 + cfg::debounceMs, in);
    assert(m.mood() == Mood::HAPPY);
    touch(m, 80, false);
    touch(m, 160, true);
    assert(m.mood() == Mood::EXCITED);
    touch(m, 240, false);
    touch(m, 320, true);
    assert(m.mood() == Mood::ANGRY);
    m.step(320 + cfg::debounceMs + cfg::longPressMs, in);
    assert(m.mood() == Mood::SLEEPING);
    touch(m, 1700, false);
    assert(m.mood() == Mood::SLEEPING);
    touch(m, 1800, true);
    assert(m.mood() == Mood::HAPPY);
    touch(m, 1900, false);
    m.step(1800 + cfg::debounceMs + style(Mood::HAPPY).durationMs, Inputs());
    assert(m.mood() == Mood::IDLE);
    touch(m, 5200, true);
    assert(m.mood() == Mood::HAPPY);
    puts("PASS touch debounce, tap count, hold, wake, expiry, repeat reset");
}

static void environment() {
    const uint32_t start = 0xfffffc00;
    Machine m(start);
    Inputs in;
    in.climate = true;
    in.degrees = 10;
    in.rh = 50;
    m.step(start, in);
    assert(m.mood() == Mood::SAD);
    in.degrees = 23;
    m.step(start + 100, in);
    assert(m.mood() == Mood::IDLE);
    in.rh = 80;
    m.step(start + 200, in);
    assert(m.mood() == Mood::SAD);
    in.climate = false;
    m.step(start + 300, in);
    assert(m.mood() == Mood::IDLE);
    m.step(start + cfg::sleepyMs, in);
    assert(m.mood() == Mood::SLEEPY);
    m.step(start + cfg::sleepMs, in);
    assert(m.mood() == Mood::SLEEPING);
    puts("PASS temperature, humidity, fault recovery, inactivity and millis wrap");
}

static void motion() {
    Machine m;
    Inputs in;
    in.imu = true;
    in.x = 0.8f;
    in.z = 0.6f;
    for (unsigned i=0; i<100; i+=10) m.step(i, in);
    assert(m.mood() == Mood::CURIOUS && m.gaze() > 0.5f);
    in.x = 0;
    in.z = 2;
    m.step(100, in);
    assert(m.mood() == Mood::SURPRISED);
    for (unsigned i=110; i<500; i+=10) m.step(i, in);
    assert(m.mood() != Mood::DIZZY); // sustained acceleration counts once
    in.z = 1;
    m.step(500, in);
    in.z = 2;
    m.step(550, in);
    in.z = 1;
    m.step(600, in);
    in.z = 2;
    m.step(650, in);
    assert(m.mood() == Mood::DIZZY);
    in.imu = false;
    for (unsigned i=660; i<6000; i+=10) m.step(i, in);
    assert(m.mood() == Mood::IDLE && fabsf(m.gaze()) < 0.01f);
    puts("PASS tilt, shock, distinct shake peaks, IMU loss and expiry");
}

static void compensation() {
    // Synthetic trims and raw values with analytically known outputs.
    const uint8_t t[] = {0, 0x60, 0, 0x50, 0, 0};
    const uint8_t h[] = {0, 1, 0, 0xff, 0x21, 0xfe, 0};
    Calibration cal;
    assert(cal.decode(t, 0, h));
    assert(cal.h4 == -15 && cal.h5 == -30);
    cal.h4 = cal.h5 = 0;
    const uint8_t raw[] = {0x75,0,0,0x32,0};
    float c, rh;
    assert(cal.convert(raw, c, rh));
    assert(c == 21 && rh == 50);
    const uint8_t skip[] = {0x80,0,0,0,0};
    assert(!cal.convert(skip, c, rh));
    puts("PASS BME280 signed trim decoding, synthetic compensation and skipped data");
}

static void render() {
    static uint8_t samples[10][1024];
    static_assert(sizeof(styles)/sizeof(Style) == 10, "Update face sample count");
    static_assert(sizeof(Face) < 1200, "Face exceeded memory budget");
    for (int i=0; i<10; ++i) {
        Face f;
        const auto m = static_cast<Mood>(i);
        memcpy(samples[i], f.render(1000, m, 0), 1024);
        unsigned lit = 0;
        for (auto b : samples[i]) for (; b; b >>= 1) lit += b & 1;
        assert(lit > 50 && lit < 3000);
        for (int k=0; k<i; ++k) assert(memcmp(samples[k], samples[i], 1024));
        for (unsigned t=1040; t<=3600; t+=40) f.render(t, m, sinf(t/100.f));
    }
    FILE *out = fopen(".pio/frames.bin", "wb");
    assert(out);
    assert(fwrite(samples, 1, sizeof samples, out) == sizeof samples);
    fclose(out);
    Face blink;
    const uint8_t* closed = blink.render(2650, Mood::IDLE, 0);
    unsigned lit = 0;
    for (int i=0; i<1024; ++i) for (auto b = closed[i]; b; b >>= 1) lit += b & 1;
    assert(lit > 0 && lit < 280);
    printf("PASS ten unique nonempty eye frames, blink and motion. Face memory %u bytes\n",
           unsigned(sizeof(Face)));
}

int main() {
    gestures();
    environment();
    motion();
    compensation();
    render();
}
