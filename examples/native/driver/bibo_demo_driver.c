/*
 * Bibo demo kernel driver (Linux misc device skeleton).
 *
 * This file shows the kernel side of the documented workflow: a real driver
 * is written in C (or Rust) with kernel headers, signed and loaded with
 * privileged rights, and a Bibo user-space tool controls it through ioctl
 * and the native module.
 *
 * Build (with matching kernel headers installed):
 *   make -C /lib/modules/$(uname -r)/build M=$(pwd) modules
 * Load:
 *   sudo insmod bibo_demo_driver.ko
 *   sudo chown "$USER" /dev/bibo_demo0
 * Run the control tool:
 *   bibo run device_control.bibo --device /dev/bibo_demo0 demo
 * Unload:
 *   sudo rmmod bibo_demo_driver
 *
 * Secure Boot systems need a signed module or MOK enrollment. This template
 * is educational and has no hardware access; add your device I/O in the
 * register read/write branches.
 */
#include <linux/fs.h>
#include <linux/miscdevice.h>
#include <linux/module.h>
#include <linux/mutex.h>
#include <linux/string.h>
#include <linux/uaccess.h>

#include "protocol.h"

static unsigned int bibo_registers[BIBO_DEMO_REGISTERS];
static DEFINE_MUTEX(bibo_lock);

static void bibo_reset_registers(void) {
    memset(bibo_registers, 0, sizeof(bibo_registers));
    bibo_registers[BIBO_DEMO_SERIAL_REGISTER] = BIBO_DEMO_SERIAL_VALUE;
}

static long bibo_ioctl(struct file *file, unsigned int command, unsigned long argument) {
    bibo_reg_request request;
    char version[32];
    long result = 0;

    if (mutex_lock_interruptible(&bibo_lock)) {
        return -ERESTARTSYS;
    }

    switch (command) {
    case BIBO_IOCTL_GET_VERSION:
        memset(version, 0, sizeof(version));
        snprintf(version, sizeof(version), "%s", BIBO_DEMO_VERSION);
        if (copy_to_user((void __user *)argument, version, sizeof(version))) {
            result = -EFAULT;
        }
        break;
    case BIBO_IOCTL_READ_REG:
        if (copy_from_user(&request, (void __user *)argument, sizeof(request))) {
            result = -EFAULT;
            break;
        }
        if (request.reg >= BIBO_DEMO_REGISTERS) {
            request.status = BIBO_STATUS_BAD_REGISTER;
            request.value = 0;
        } else {
            /* Replace with a device read for real hardware. */
            request.status = BIBO_STATUS_OK;
            request.value = bibo_registers[request.reg];
        }
        request.count = BIBO_DEMO_REGISTERS;
        if (copy_to_user((void __user *)argument, &request, sizeof(request))) {
            result = -EFAULT;
        }
        break;
    case BIBO_IOCTL_WRITE_REG:
        if (copy_from_user(&request, (void __user *)argument, sizeof(request))) {
            result = -EFAULT;
            break;
        }
        if (request.reg >= BIBO_DEMO_REGISTERS) {
            request.status = BIBO_STATUS_BAD_REGISTER;
        } else if (request.reg == BIBO_DEMO_SERIAL_REGISTER) {
            request.status = BIBO_STATUS_READ_ONLY;
        } else {
            /* Replace with a device write for real hardware. */
            bibo_registers[request.reg] = request.value;
            request.status = BIBO_STATUS_OK;
        }
        if (copy_to_user((void __user *)argument, &request, sizeof(request))) {
            result = -EFAULT;
        }
        break;
    case BIBO_IOCTL_RESET:
        bibo_reset_registers();
        break;
    default:
        result = -ENOTTY;
        break;
    }

    mutex_unlock(&bibo_lock);
    return result;
}

static const struct file_operations bibo_fops = {
    .owner = THIS_MODULE,
    .unlocked_ioctl = bibo_ioctl,
};

static struct miscdevice bibo_misc_device = {
    .minor = MISC_DYNAMIC_MINOR,
    .name = "bibo_demo0",
    .fops = &bibo_fops,
    .mode = 0660,
};

static int __init bibo_demo_init(void) {
    bibo_reset_registers();
    return misc_register(&bibo_misc_device);
}

static void __exit bibo_demo_exit(void) {
    misc_deregister(&bibo_misc_device);
}

module_init(bibo_demo_init);
module_exit(bibo_demo_exit);

MODULE_LICENSE("GPL");
MODULE_DESCRIPTION("Bibo demo misc device for the native control tool example");
