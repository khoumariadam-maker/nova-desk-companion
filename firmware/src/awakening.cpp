#ifdef NOVA_AWAKENING
#include <Arduino.h>
#include "hardware.h"
#include "face.h"
#include "gesture.h"
#include "protocol.h"

namespace {
using namespace nova;
Machine brain;
Face face;
Inputs in;
Hardware board;
Protocol link2;
gesture::Window samples;
uint32_t sampled, rendered, reported, beacon, lastIMU, inferenceUs, lastTouch;
Mood visible = Mood::IDLE;
uint16_t touches;
bool delighted;

void receive() {
    // Bound command processing so continuous input cannot starve the sensor loop.
    for (int n=0; n<40 && Serial.available(); ++n) {
        auto result = link2.receive(char(Serial.read()), millis());
        if (result == Protocol::Pending) continue;
        if (result == Protocol::Invalid) {
            Serial.print("{\"v\":2,\"type\":\"error\",\"error\":\"command\"}\n");
            continue;
        }
        if (!link2.learn) { touches = 0; delighted = false; }
        if (link2.mute && !board.muted) board.silence();
        board.muted = link2.mute;
        const char* cmd = result == Protocol::Rate ? "RATE" : result == Protocol::Face ? "FACE" :
                          result == Protocol::Mute ? "MUTE" : "LEARN";
        Serial.printf("{\"v\":2,\"type\":\"ack\",\"cmd\":\"%s\"}\n", cmd);
    }
}

void sendSample(uint32_t now) {
    char line[256];
    // Invalid signals use zero only on the wire. Validity bits take precedence.
    const int flags = in.imu | (in.climate<<1) | (brain.touching()<<2) | (board.displayOK()<<3);
    const int size = snprintf(line, sizeof line,
        "{\"v\":2,\"type\":\"sample\",\"ms\":%lu,\"flags\":%d,\"a\":[%.4f,%.4f,%.4f,%.2f],"
        "\"t\":%.2f,\"rh\":%.2f,\"face\":\"%s\",\"gesture\":\"%s\",\"us\":%lu,\"touches\":%u}\n",
        (unsigned long)now, flags, in.imu ? in.x : 0, in.imu ? in.y : 0, in.imu ? in.z : 0,
        in.imu ? board.yawRate() : 0, in.climate ? in.degrees : 0, in.climate ? in.rh : 0,
        style(visible).name, samples.label < 0 ? "unknown" : gesture::names[samples.label],
        (unsigned long)inferenceUs, unsigned(touches));
    if (size > 0 && size < int(sizeof line) && Serial.availableForWrite() >= size)
        Serial.write(reinterpret_cast<const uint8_t*>(line), size);
}
}

void setup() {
    board.begin();
    Serial.setTxTimeoutMs(1);
    board.express(millis(), visible);
}

void loop() {
    receive();
    const uint32_t now = millis();
    bool fresh = false;
    if (now-sampled >= 10 || (in.imu && now-board.motionAt() >= 20)) {
        sampled = now;
        board.sample(now, in);
        const bool wasDown = brain.touching();
        brain.step(now, in);
        if (link2.learn && !wasDown && brain.touching()) {
            // A familiar, spaced greeting occasionally earns an extra sparkle.
            if (touches < 65535) ++touches;
            delighted = touches >= 8 && touches%4 == 0 && now-lastTouch > 6000;
            lastTouch = now;
        }
        if (!in.imu) {
            samples.reset();
            inferenceUs = 0;
        } else if (lastIMU != board.motionAt()) {
            fresh = true;
            lastIMU = board.motionAt();
            uint32_t start = micros();
            if (samples.push(lastIMU, {in.x,in.y,in.z,board.yawRate()}))
                inferenceUs = micros()-start;
            if (samples.label < 0) inferenceUs = 0;
        }
    }
    auto natural = brain.mood();
    if (delighted && natural == nova::Mood::HAPPY) natural = nova::Mood::EXCITED;
    const auto mood = link2.shown(now, natural);
    if (mood != visible) {
        visible = mood;
        board.express(now, visible);
    }
    if (board.ready() && now-rendered >= (visible == nova::Mood::SLEEPING ? 200u : 40u)) {
        rendered = now;
        board.submit(face.render(now, visible, brain.gaze()));
    }
    board.tick(now);
    if (now-beacon >= 1000 && Serial && Serial.availableForWrite() >= 80) {
        Serial.print("{\"v\":2,\"type\":\"hello\",\"fw\":\"awakening-2.0\"}\n");
        beacon = now;
    }
    if ((link2.rate == 50 && in.imu) ? fresh : now-reported >= 1000/link2.rate) {
        if (Serial) sendSample(now);
        reported = now;
    }
    if (!board.transferring()) vTaskDelay(1);
    else taskYIELD();
}
#endif
