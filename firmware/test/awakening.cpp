#include <assert.h>
#include <stdio.h>
#include <chrono>
#include <vector>
#include "gesture.h"
#include "protocol.h"
#include "pins.h"

using namespace nova;

static void testParser() {
    Protocol p;
    auto command = [&](const char* cmd) {
        while (*cmd) assert(p.receive(*cmd++, 0) == Protocol::Pending);
        return p.receive('\n', 0xfffffff0u);
    };
    assert(p.rate == 2 && p.mute && !p.learn);
    for (auto cmd : {"N2 RATE 15","N2 FACE TEST","N2 FACE HAPPY ","N1 FACE HAPPY",
                     "N2 RATE 2\r", "N2 MUTE -1", "N2 LEARN 2", "N2 MOTOR ON",""})
        assert(command(cmd) == Protocol::Invalid);
    for (int i=0; i<100; ++i) p.receive('z',0);
    assert(command("N2 RATE 50") == Protocol::Invalid && p.rate == 2);
    p.receive('\0',0);
    assert(command("N2 MUTE 0") == Protocol::Invalid && p.mute);
    assert(command("N2 RATE 50") == Protocol::Rate && p.rate == 50);
    assert(command("N2 RATE 10") == Protocol::Rate && p.rate == 10);
    assert(command("N2 RATE 2") == Protocol::Rate && p.rate == 2);
    assert(command("N2 MUTE 0") == Protocol::Mute && !p.mute);
    assert(command("N2 MUTE 1") == Protocol::Mute && p.mute);
    assert(command("N2 LEARN 1") == Protocol::Learn && p.learn);
    assert(command("N2 LEARN 0") == Protocol::Learn && !p.learn);
    assert(command("N2 FACE HAPPY") == Protocol::Face);
    assert(p.shown(2983, Mood::SAD) == Mood::HAPPY);
    assert(p.shown(2984, Mood::SAD) == Mood::SAD);
    puts("PASS protocol version, malformed and oversized fields, mute, rate, opt-in, wrap");
}

static void testPins() {
    using namespace pins;
    bool seen[49] = {};
    for (int n : {0,3,19,20,26,27,28,29,30,31,32,33,34,35,36,37,45,46}) seen[n] = true;
    for (auto n : {touchPad,sda,scl,data,piezo,pan,tilt,bclk,ws,audioIn,audioOut,pclk,href,vsync,
                   xclk,cameraSda,cameraScl,dvp[0],dvp[1],dvp[2],dvp[3],dvp[4],dvp[5],dvp[6],dvp[7]}) {
        assert(n < 49 && !seen[n]);
        seen[n] = true;
    }
    puts("PASS candidate GPIO uniqueness and reserved pad exclusion");
}

int main() {
    testParser();
    testPins();
    std::vector<gesture::Window> windows;
    uint32_t now = 0xffffff00u;
    int expected;
    while (scanf("%d",&expected) == 1) {
        gesture::Window w;
        for (int i=0; i<32; ++i) {
            gesture::Sample s;
            assert(scanf("%f %f %f %f",&s.x,&s.y,&s.z,&s.gz) == 4);
            assert(w.push(now, s) == (i==31));
            now += 20;
        }
        assert(w.label == expected && w.size == 0);
        windows.push_back(w);
        assert(!w.push(now+100, {0,0,1,0}) && w.label == -1 && w.size == 1);
    }
    assert(windows.size()==420);
    const auto start = std::chrono::steady_clock::now();
    volatile unsigned sum = 0;
    for (int i=0; i<400; ++i)
        for (const auto& w : windows) sum += w.classify();
    const auto elapsed = std::chrono::steady_clock::now()-start;
    printf("PASS %u C++ labels. Host average %.3f us across 168000 windows, checksum %u.\n",
           unsigned(windows.size()),std::chrono::duration<double,std::micro>(elapsed).count()/168000,sum);
    printf("C++ window state %u bytes. Float tables %u bytes.\n",
           unsigned(sizeof(gesture::Window)),unsigned(sizeof(gesture::scales)+sizeof(gesture::centers)));
}
