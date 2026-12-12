// SPDX-License-Identifier: GPL-3.0-only
#include <assert.h>
#include "status_rgb_logic.h"
static void check(status_rgb_color_t c, unsigned r, unsigned g, unsigned b)
{ assert(c.r == r && c.g == g && c.b == b); }
int main(void)
{
    check(status_rgb_color(false,true,true,0),0,0,0);
    check(status_rgb_color(true,false,false,0),0,0,24);
    check(status_rgb_color(true,true,false,0),0,24,0);
    check(status_rgb_color(true,false,true,0),24,24,0);
    check(status_rgb_color(true,true,true,99),24,24,0);
    check(status_rgb_color(true,true,true,100),0,24,0);
    check(status_rgb_color(true,false,true,199),0,0,24);
    check(status_rgb_color(true,false,true,200),24,24,0);
    return 0;
}
