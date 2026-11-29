---
status: accepted
---

# PC-Powered USB Hub Topology and Buttonless Auto-Reset

UWU-terminal is powered exclusively by a host PC/Mac USB-C port (never a wall adapter) through an internal `Microchip USB2514B` 4-port USB 2.0 hub, and has **zero external buttons**. Hub Port 1 passes protected power and data to the docked UwU Stealth (`TI TPS2553` + `ST USBLC6-2SC6`), Port 2 connects to `ESP32-S3` native USB (CDC/WebSerial/JTAG), and Port 3 drives a dedicated `Silicon Labs CP2102N` wired to `UART0` with `DTR`/`RTS` hardware **Unbrickable Auto-Reset**.

## Considered Options

- **ESP32-S3 native USB only (no `CP2102N`):** Rejected because buggy firmware or corrupted flash can wedge native USB CDC/DFU, leaving a buttonless enclosure bricked unless disassembled.
- **External physical reset/boot buttons or rear power switch:** Rejected to preserve clean CNC industrial design and true plug-and-play behavior (plugged in or not).
- **Separate wall power brick or dual cables to host:** Rejected because a desktop companion paired with a 3-key keypad should require exactly one cable to the computer.

## Consequences

- Flashing firmware and running a **Factory Wipe** are 100% recoverable over the single USB-C cable regardless of firmware state.
- Three hidden internal **Recovery Pads** (`GND`, `EN`, `GPIO0`) remain on the PCB strictly for bench bring-up.
- Total system draw (UwU Stealth RGB + ESP32-S3 + AMOLED + MAX98357A Foley peaks) must stay within standard USB-C host 5V power limits using current limiting (`TPS2553`) and local bulk capacitance.
