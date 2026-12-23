#ifndef NOVA_AWAKENING
#include <Arduino.h>
#include "hardware.h"
#include "face.h"

namespace {
nova::Machine brain;
nova::Face face;
nova::Inputs inputs;
nova::Hardware board;
uint32_t sampled = 0, rendered = 0;
}

void setup() {
    board.begin();
    board.express(millis(), brain.mood());
}

void loop() {
    const uint32_t now = millis();
    if (now - sampled >= 10) {
        sampled = now;
        board.sample(now, inputs);
        const auto prior = brain.mood();
        brain.step(now, inputs);
        if (brain.mood() != prior) board.express(now, brain.mood());
    }
    const uint32_t interval = brain.mood() == nova::Mood::SLEEPING ? 200 : 40;
    if (board.ready() && now - rendered >= interval) {
        rendered = now;
        board.submit(face.render(now, brain.mood(), brain.gaze()));
    }
    board.tick(now);
    board.report(now, inputs, brain.mood());
    if (!board.transferring()) vTaskDelay(1); // idle or missing OLED
    else taskYIELD();
}
#endif
