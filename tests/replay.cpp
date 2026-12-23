#include "machine.h"
#include <iostream>
int main(){
    nova::Machine f;
    nova::Inputs v;
    uint32_t ms;
    while(std::cin>>ms>>v.touch>>v.imu>>v.climate>>v.x>>v.y>>v.z>>v.degrees>>v.rh){
        f.step(ms,v);
        std::cout<<nova::style(f.mood()).name<<"\n";
    }
}
