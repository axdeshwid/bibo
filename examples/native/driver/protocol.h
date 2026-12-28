/*
 * Shared protocol between the Bibo demo driver, the user-space mock device
 * and the Bibo control tool. The same codes and structure are used by the
 * Linux kernel module, the Windows driver outline and the mock library.
 */
#ifndef BIBO_DEMO_PROTOCOL_H
#define BIBO_DEMO_PROTOCOL_H

#define BIBO_DEMO_VERSION "bibo-demo 1.0"
#define BIBO_DEMO_REGISTERS 8
#define BIBO_DEMO_SERIAL_REGISTER 7
#define BIBO_DEMO_SERIAL_VALUE 0xB1B0u

#define BIBO_IOCTL_GET_VERSION 0x800u
#define BIBO_IOCTL_READ_REG 0x801u
#define BIBO_IOCTL_WRITE_REG 0x802u
#define BIBO_IOCTL_RESET 0x803u

#define BIBO_STATUS_OK 0u
#define BIBO_STATUS_BAD_REGISTER 1u
#define BIBO_STATUS_READ_ONLY 2u

typedef struct {
    unsigned int reg;
    unsigned int value;
    unsigned int status;
    unsigned int count;
} bibo_reg_request;

#endif
