---
title: "SolaX X3-NEO-LV"
translationKey: pinouts-solax
weight: 50
description: "COM1 port on SolaX X3-NEO-LV hybrids: pin 4 (A), pin 5 (B), pin 3 or 6 (GND). Pins 1 and 2 are the EPO input."
---

Plug drawings follow the [site convention]({{< relref "/pinouts" >}}): contacts facing you, latch at the back,
pins on the left, cable to the right, pin 1 at the bottom.

Covers the three-phase low-voltage hybrids **X3-NEO-5K-LV … X3-NEO-20K-LV**.

## Which port

Connect the dongle to the **COM1** port. It is an RJ45 socket inside the inverter, in a block
of eight sockets COM1…COM8. The manual describes pins 4 and 5 of this socket as the Modbus
RS-485 line.

![SolaX X3-NEO-LV socket block from the front: COM1 at the top left, every socket latch slot down](img/pinouts/solax-x3-neo-lv-com.svg)

In the manual's drawing COM1…COM4 form the top row and COM5…COM8 the bottom row. Every
socket has its latch slot at the bottom, so pin 1 is on the left.

Do not use the other sockets that carry RS485 lines:

- **COM2**: pins 1/2 are labelled "485B/485A", but the manual does not say what they are
  for. Pins 3/4 serve the EV charger, pins 5/6 are DB_485.
- **COM5** is the battery (BMS), **COM6** the energy meter and CTs.
- **COM7/COM8** carry Modbus RS-485 on pins 7/8, but they are for parallel operation.

## COM1 port

![SolaX X3-NEO-LV COM1 port: pin 4 RED-485A, pin 5 RED-485B, pins 3 and 6 GND-COM](img/pinouts/solax-x3-neo-lv-com1.svg)

| Pin | Signal (SolaX) | Dongle terminal | T568B colour |
|---|---|---|---|
| 1 | SHUTDOWN1_IN0 (EPO) | – do not connect | white-orange |
| 2 | SHUTDOWN1_IN (EPO) | – do not connect | orange |
| 3 | GND-COM | GND (optional) | white-green |
| 4 | RED-485A | **A** | blue |
| 5 | RED-485B | **B** | white-blue |
| 6 | GND-COM | GND (optional) | green |
| 7, 8 | NG | – | |

✅ Confirmed in the *X3-NEO-LV User Manual* (V4.0, 2026-07-27, section 9.1 and table 9-6).
The documentation of the SolaX Modbus integration for Home Assistant gives the same layout
(pin 4 = A, pin 5 = B).

## Caution: pins 1 and 2 are the emergency shutdown

Pins **1 and 2** of COM1 are the **EPO** (Emergency Power Off) input: according to the
manual it shuts down the entire inverter system. Leave the wires from these pins (the orange
pair in a T568B cable) unconnected and insulated at the dongle end. Do not join them to each
other or to any dongle terminal. If an emergency stop switch is already wired to COM1, it shares
the plug with the dongle: ask your installer how to combine both in one cable.

## The COM 1 and COM 2 glands are not the ports

The inverter enclosure has two cable glands labelled **COM 1** and **COM 2**. They are
cable entries, not the sockets of the same number: the manual routes the cables for
sockets COM5 and COM6 through the COM 1 gland, and those for COM4, COM7 and COM8 through
the COM 2 gland. It names no gland for socket COM1. Pass the dongle cable through a free hole
in either gland and plug it into the **COM1** socket inside.

## Modbus settings

The X3-NEO-LV manual gives neither the Modbus address nor the baud rate for COM1. The
documentation of the SolaX Modbus integration for Home Assistant gives address **1** as the
SolaX default (some users had **4**) and advises checking the baud rate in the inverter's
menu. Compare these values with the port settings in the dongle's web panel.
⚠️ Not verified for the X3-NEO-LV.

## Support status

Whether the inverter works with GbbDongle depends on support in GbbOptimizer. Ask on the
GbbDongle Discord channel before you buy hardware for a SolaX.

## Sources

- SolaX, *X3-NEO-LV Series User Manual*, V4.0, sections 9.1–9.7: [PDF (solaxpower.com)](https://www.solaxpower.com/uploads/file/x3-neo-lv-series-user-manual-en.pdf)
- Homeassistant SolaX Modbus integration, *Modbus adapter setup*: [documentation (readthedocs.io)](https://homeassistant-solax-modbus.readthedocs.io/en/latest/modbus-adaptor-setup/)
