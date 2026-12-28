/*
 * Bibo C shim template. Build a shared library from this file:
 *
 *   Linux:   cc -shared -fPIC -O2 -o libbibo_shim.so bibo_shim.c
 *   macOS:   cc -shared -fPIC -O2 -o libbibo_shim.dylib bibo_shim.c
 *   Windows: cl /LD /O2 /Fe:bibo_shim.dll bibo_shim.c
 *   MinGW:   gcc -shared -O2 -o bibo_shim.dll bibo_shim.c
 *
 * Then run: bibo run shim_demo.bibo path/to/library
 */
#include "bibo_shim.h"

#include <stddef.h>

int bibo_shim_add(int a, int b) {
    return a + b;
}

double bibo_shim_point_value(const bibo_shim_point *point) {
    if (point == NULL) {
        return 0.0;
    }
    return (double)point->x + point->y;
}

const char *bibo_shim_version(void) {
    return "bibo-shim 1.0";
}

int bibo_shim_sum(const int *values, int count) {
    int total = 0;
    int i;
    if (values == NULL || count <= 0) {
        return 0;
    }
    for (i = 0; i < count; i++) {
        total += values[i];
    }
    return total;
}

int bibo_shim_clamp(int value, int low, int high) {
    if (value < low) {
        return low;
    }
    if (value > high) {
        return high;
    }
    return value;
}
