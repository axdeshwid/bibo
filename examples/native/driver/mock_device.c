/*
 * User-space mock of the Bibo demo driver protocol. It implements the same
 * ioctl codes and register behaviour as bibo_demo_driver.c so the Bibo
 * control tool and tests can run without loading a kernel module.
 *
 *   Linux:   cc -shared -fPIC -O2 -o libbibo_mock_device.so mock_device.c
 *   macOS:   cc -shared -fPIC -O2 -o libbibo_mock_device.dylib mock_device.c
 *   Windows: cl /LD /O2 /Fe:bibo_mock_device.dll mock_device.c
 */
#include "protocol.h"

#include <stdlib.h>
#include <string.h>

#ifdef _WIN32
#define BIBO_DRIVER_API __declspec(dllexport)
#else
#define BIBO_DRIVER_API
#endif

typedef struct {
    unsigned int registers[BIBO_DEMO_REGISTERS];
} mock_device;

static void reset_registers(mock_device *device) {
    memset(device->registers, 0, sizeof(device->registers));
    device->registers[BIBO_DEMO_SERIAL_REGISTER] = BIBO_DEMO_SERIAL_VALUE;
}

BIBO_DRIVER_API void *mock_device_open(void) {
    mock_device *device = (mock_device *)calloc(1, sizeof(mock_device));
    if (device == NULL) {
        return NULL;
    }
    reset_registers(device);
    return (void *)device;
}

BIBO_DRIVER_API void mock_device_close(void *handle) {
    free(handle);
}

BIBO_DRIVER_API int mock_device_ioctl(void *handle, unsigned int code, void *in_buffer,
                                      unsigned int in_size, void *out_buffer,
                                      unsigned int out_size, unsigned int *returned) {
    mock_device *device = (mock_device *)handle;
    bibo_reg_request request;
    if (device == NULL) {
        return -1;
    }
    if (returned != NULL) {
        *returned = 0;
    }
    switch (code) {
    case BIBO_IOCTL_GET_VERSION:
        if (out_buffer == NULL || out_size < 32) {
            return -2;
        }
        memset(out_buffer, 0, out_size);
        strncpy((char *)out_buffer, BIBO_DEMO_VERSION, out_size - 1);
        if (returned != NULL) {
            *returned = (unsigned int)strlen((char *)out_buffer) + 1;
        }
        return 0;
    case BIBO_IOCTL_READ_REG:
        if (in_buffer == NULL || out_buffer == NULL || in_size < sizeof(request) ||
            out_size < sizeof(request)) {
            return -2;
        }
        memcpy(&request, in_buffer, sizeof(request));
        if (request.reg >= BIBO_DEMO_REGISTERS) {
            request.status = BIBO_STATUS_BAD_REGISTER;
            request.value = 0;
        } else {
            request.status = BIBO_STATUS_OK;
            request.value = device->registers[request.reg];
        }
        request.count = BIBO_DEMO_REGISTERS;
        memcpy(out_buffer, &request, sizeof(request));
        if (returned != NULL) {
            *returned = (unsigned int)sizeof(request);
        }
        return 0;
    case BIBO_IOCTL_WRITE_REG:
        if (in_buffer == NULL || in_size < sizeof(request)) {
            return -2;
        }
        memcpy(&request, in_buffer, sizeof(request));
        if (request.reg >= BIBO_DEMO_REGISTERS) {
            request.status = BIBO_STATUS_BAD_REGISTER;
        } else if (request.reg == BIBO_DEMO_SERIAL_REGISTER) {
            request.status = BIBO_STATUS_READ_ONLY;
        } else {
            device->registers[request.reg] = request.value;
            request.status = BIBO_STATUS_OK;
        }
        if (out_buffer != NULL && out_size >= sizeof(request)) {
            memcpy(out_buffer, &request, sizeof(request));
            if (returned != NULL) {
                *returned = (unsigned int)sizeof(request);
            }
        }
        return 0;
    case BIBO_IOCTL_RESET:
        reset_registers(device);
        return 0;
    default:
        return -3;
    }
}
