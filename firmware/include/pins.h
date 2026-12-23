#pragma once
#include <stdint.h>

namespace pins {
// Candidate until checked for continuity on a populated NOVA board.
// GPIO19 (D-) and GPIO20 (D+) belong to native USB. Keep boot straps free.
constexpr uint8_t touchPad = 4, sda = 8, scl = 9, data = 16, piezo = 17;
constexpr uint8_t oled = 0x3C, imu = 0x68, environment = 0x76;
#ifdef NOVA_AWAKENING
// Rev B candidates only. No driver configures any of these pins.
constexpr uint8_t pan = 5, tilt = 6;
constexpr uint8_t bclk = 7, ws = 15, audioIn = 18, audioOut = 21;
constexpr uint8_t dvp[8] = {10, 11, 12, 13, 14, 47, 48, 38};
constexpr uint8_t pclk = 39, href = 40, vsync = 41, xclk = 42;
constexpr uint8_t cameraSda = 1, cameraScl = 2;
constexpr uint8_t tof = 0x29, light = 0x23, fuel = 0x36;
#endif
#ifdef NOVA_WOKWI
// Candidate virtual wiring only. These two ADC inputs are unused on NOVA.
constexpr uint8_t temperature = 1, humidity = 2;
#endif
}
