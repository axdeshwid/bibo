/*
 * Bibo C shim template: plain C ABI functions that Bibo can load with the
 * native module. Copy this folder, rename the functions and add your own
 * wrapper around the library or SDK you need, then build a shared library.
 */
#ifndef BIBO_SHIM_H
#define BIBO_SHIM_H

#ifdef _WIN32
#define BIBO_SHIM_API __declspec(dllexport)
#else
#define BIBO_SHIM_API
#endif

typedef struct {
    int x;
    double y;
} bibo_shim_point;

#ifdef __cplusplus
extern "C" {
#endif

BIBO_SHIM_API int bibo_shim_add(int a, int b);
BIBO_SHIM_API double bibo_shim_point_value(const bibo_shim_point *point);
BIBO_SHIM_API const char *bibo_shim_version(void);
BIBO_SHIM_API int bibo_shim_sum(const int *values, int count);
BIBO_SHIM_API int bibo_shim_clamp(int value, int low, int high);

#ifdef __cplusplus
}
#endif

#endif
