#include "hardware.h"
#include "pins.h"
#include <Arduino.h>
#include <Wire.h>
#include <driver/rmt.h>

namespace nova {
namespace {
bool writeBlock(uint8_t address, uint8_t reg, const uint8_t* data, size_t size) {
    Wire.beginTransmission(address);
    Wire.write(reg);
    Wire.write(data, size);
    return Wire.endTransmission() == 0;
}

bool put(uint8_t addr, uint8_t reg, uint8_t data) { return writeBlock(addr, reg, &data, 1); }

bool readBlock(uint8_t address, uint8_t reg, uint8_t* result, size_t size) {
    Wire.beginTransmission(address);
    Wire.write(reg);
    if (Wire.endTransmission(false) != 0 || Wire.requestFrom(address, size, true) != size)
        return false;
    for (size_t i=0; i<size; ++i) result[i] = uint8_t(Wire.read());
    return true;
}

int16_t be(const uint8_t* p) { return int16_t((p[0] << 8) | p[1]); }
constexpr auto ledChannel = RMT_CHANNEL_0;
constexpr uint8_t toneChannel = 0;
}

void Hardware::begin() {
    Serial.begin(115200);
    Wire.begin(pins::sda, pins::scl, 400000);
    Wire.setTimeOut(12);
#ifdef NOVA_WOKWI
    pinMode(pins::touchPad, INPUT_PULLUP);
    analogReadResolution(12);
#endif
    ledcSetup(toneChannel, 1000, 10);
    ledcAttachPin(pins::piezo, toneChannel);
    ledcWrite(toneChannel, 0);
    rmt_config_t config = RMT_DEFAULT_CONFIG_TX(gpio_num_t(pins::data), ledChannel);
    config.clk_div = 4;       // 50 ns steps at 80 MHz APB
    config.mem_block_num = 2; // two S3 memory blocks fit 48 bits plus terminator
    pixels = rmt_config(&config) == ESP_OK &&
             rmt_driver_install(ledChannel, 0, 0) == ESP_OK;
    probe(millis());
}

void Hardware::probe(uint32_t now) {
    lastProbe = now;
    uint8_t id = 0;
    if (!screen) {
        // Display off, clock, multiplex, offset, charge pump, horizontal addressing,
        // segment and COM orientation, contrast, precharge, normal display, on.
        const uint8_t init[] = {0xae,0xd5,0x80,0xa8,63,0xd3,0,0x40,0x8d,0x14,
                                0x20,0,0xa1,0xc8,0xda,0x12,0x81,0x80,0xd9,0xf1,
                                0xdb,0x20,0xa4,0xa6,0xaf};
        screen = writeBlock(pins::oled, 0, init, sizeof init);
        offset = 1024;
    }
    if (!motion) {
        // PLL, DLPF, +/- 4 g, +/- 250 degrees/s
        motion = readBlock(pins::imu, 0x75, &id, 1) && id == 0x68 &&
                 put(pins::imu, 0x6b, 1) && put(pins::imu, 0x1a, 3) &&
                 put(pins::imu, 0x1c, 8) && put(pins::imu, 0x1b, 0);
        lastMotion = now;
    }
#ifdef NOVA_WOKWI
    ambient = true;
#else
    if (!ambient) {
        uint8_t t[6], h[7], a1;
        // Configure while asleep. Set humidity before ctrl_meas. Skip pressure.
        ambient = readBlock(pins::environment, 0xd0, &id, 1) && id == 0x60 &&
                  readBlock(pins::environment, 0x88, t, 6) &&
                  readBlock(pins::environment, 0xa1, &a1, 1) &&
                  readBlock(pins::environment, 0xe1, h, 7) && trim.decode(t, a1, h) &&
                  put(pins::environment, 0xf4, 0) && put(pins::environment, 0xf5, 0x80) &&
                  put(pins::environment, 0xf2, 1) && put(pins::environment, 0xf4, 0x23);
        lastAmbient = now;
    }
#endif
}

bool Hardware::readTouch() {
#ifdef NOVA_WOKWI
    rawTouch = digitalRead(pins::touchPad) == LOW;
    return rawTouch;
#else
    // S3 touch counts rise on contact. Allow a hands-off settling period.
    rawTouch = touchRead(pins::touchPad);
    if (!rawTouch) return false;
    if (warmup < 80) {
        baseline += (rawTouch - baseline) / (++warmup);
        return false;
    }
    constexpr float ratio = 1.18f; // candidate threshold, tune with final overlay
    if (rawTouch > baseline * ratio) return true;
    baseline += (rawTouch - baseline) * 0.003f;
    return false;
#endif
}

bool Hardware::readMotion(Inputs& in) {
    uint8_t data[14];
    if (!readBlock(pins::imu, 0x3b, data, sizeof data)) return false;
    in.x = be(data)/8192.f;
    in.y = be(data+2)/8192.f;
    in.z = be(data+4)/8192.f;
    gyroZ = be(data+12)/131.f;
    return true;
}

bool Hardware::readAmbient(Inputs& in) {
    float c, rh;
#ifdef NOVA_WOKWI
    c = 45.f * analogRead(pins::temperature)/4095;
    rh = 100.f * analogRead(pins::humidity)/4095;
#else
    uint8_t raw[5];
    if (!readBlock(pins::environment, 0xfa, raw, 5) || !trim.convert(raw, c, rh))
        return false;
#endif
    const float weight = in.climate ? 0.35f : 1;
    in.degrees += weight*(c - in.degrees);
    in.rh += weight*(rh - in.rh);
    return true;
}

void Hardware::sample(uint32_t now, Inputs& in) {
    if ((!ambient || !motion || !screen) && now - lastProbe >= 3000) probe(now);
    in.touch = readTouch();
    if (motion && now - lastMotion >= 20) {
        lastMotion = now;
        in.imu = motion = readMotion(in);
    }
    if (ambient && now - lastAmbient >= 500) {
        lastAmbient = now;
        in.climate = ambient = readAmbient(in);
    }
}

void Hardware::cheeks(const Style& s) {
    if (!pixels || rmt_wait_tx_done(ledChannel, 0) != ESP_OK) return;
    static rmt_item32_t bits[48];
    // Color ratios come from behavior.json. Limit the physical LED code to 1/8.
    const uint8_t grb[] = {uint8_t(s.rgb[1]/8), uint8_t(s.rgb[0]/8), uint8_t(s.rgb[2]/8)};
    for (int i=0; i<48; ++i) {
        const bool high = grb[(i/8)%3] & (0x80 >> (i%8));
        bits[i].level0 = 1;
        bits[i].duration0 = high ? 16 : 7;
        bits[i].level1 = 0;
        bits[i].duration1 = high ? 9 : 18;
    }
    pixels = rmt_write_items(ledChannel, bits, 48, false) == ESP_OK;
}

void Hardware::express(uint32_t now, Mood m) {
    const auto& s = style(m);
    cheeks(s);
#ifdef NOVA_AWAKENING
    pitch = muted ? 0 : s.hz;
#else
    pitch = s.hz;
#endif
    noteAt = now;
    phase = pitch ? 1 : 0;
    ledcWriteTone(toneChannel, pitch);
#ifndef NOVA_AWAKENING
    Serial.printf("[%lu] mood=%s\n", static_cast<unsigned long>(now), s.name);
#endif
}

#ifdef NOVA_AWAKENING
void Hardware::silence() {
    phase = 0;
    ledcWriteTone(toneChannel, 0);
}
#endif

void Hardware::submit(const uint8_t* buffer) {
    const uint8_t bounds[] = {0x21,0,127,0x22,0,7};
    screen = writeBlock(pins::oled, 0, bounds, sizeof bounds);
    pending = buffer;
    offset = 0;
}

void Hardware::tick(uint32_t now) {
    // Interleave 64-byte bursts with sensor service instead of blocking for a whole frame.
    if (screen && offset < 1024) {
        screen = writeBlock(pins::oled, 0x40, pending + offset, 64);
        offset += 64;
    }
    const auto elapsed = now - noteAt;
    if (phase == 1 && elapsed >= 60) {
        ledcWriteTone(toneChannel, 0);
        phase = 2;
    } else if (phase == 2 && elapsed >= 85) {
        ledcWriteTone(toneChannel, pitch > 500 ? pitch*1.5 : pitch*0.75);
        phase = 3;
    } else if (phase == 3 && elapsed >= 160) {
        ledcWriteTone(toneChannel, 0);
        phase = 0;
    }
}

void Hardware::report(uint32_t now, const Inputs& in, Mood m) {
    if (now - lastReport < 1000) return;
    lastReport = now;
    Serial.printf("[%lu] %s touch=%d raw=%lu base=%.0f oled=%d led=%d imu=%d a=%.2f,%.2f,%.2f gz=%.1f env=%d T=%.1f RH=%.1f\n",
                  static_cast<unsigned long>(now), style(m).name, in.touch, static_cast<unsigned long>(rawTouch), baseline,
                  screen, pixels, in.imu, in.x, in.y, in.z, gyroZ, in.climate, in.degrees, in.rh);
}
}
