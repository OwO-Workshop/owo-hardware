#ifndef OWO_PAD_QMK_STUB_HAL_H
#define OWO_PAD_QMK_STUB_HAL_H

/* Minimal ChibiOS HAL USB driver stub for host-compiled QMK integration tests. */
typedef struct {
    int unused;
} USBDriver;

extern USBDriver USBD1;

void usbConnectBus(USBDriver *usbp);
void usbDisconnectBus(USBDriver *usbp);

#endif /* OWO_PAD_QMK_STUB_HAL_H */
