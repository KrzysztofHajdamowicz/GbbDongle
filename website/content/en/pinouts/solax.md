---
title: "SolaX X3-NEO-LV"
translationKey: pinouts-solax
weight: 50
description: "SolaX X3-NEO-LV: COM7 port, pin 8 (A) and pin 7 (B), as advised by SolaX support. Alternative from the manual: COM1, pins 4 (A) and 5 (B)."
---

Plug drawings follow the [site convention]({{< relref "/pinouts" >}}): contacts facing you, latch at the back,
pins on the left, cable to the right, pin 1 at the bottom.

Covers the three-phase low-voltage hybrids **X3-NEO-5K-LV … X3-NEO-20K-LV**.

## Which port

Connect the dongle to the **COM7** port, pins **7 and 8**. SolaX support advised this in
December 2026. The manual describes these pins as the Modbus RS-485 line of the parallel
ports COM7/COM8.

The manual also names a second Modbus RS-485 port: pins 4 and 5 of **COM1**. It is described
below as an alternative.

![SolaX X3-NEO-LV socket block from the front: COM7 in the bottom row, COM1 at the top left, every socket latch slot down](img/pinouts/solax-x3-neo-lv-com.svg)

Both are in a block of eight RJ45 sockets inside the inverter. In the manual's drawing
COM1…COM4 form the top row and COM5…COM8 the bottom row. Every socket has its latch slot at
the bottom, so pin 1 is on the left.

Do not use the other sockets that carry RS485 lines:

- **COM2**: pins 1/2 are labelled "485B/485A", but the manual does not say what they are
  for. Pins 3/4 serve the EV charger, pins 5/6 are DB_485.
- **COM5** is the battery (BMS), **COM6** the energy meter and CTs.

## COM7 port (advised by SolaX)

![SolaX X3-NEO-LV COM7 port: pin 7 RESERVED_485B, pin 8 RESERVED_485A](img/pinouts/solax-x3-neo-lv-com7.svg)

| Pin | Signal (SolaX) | Dongle terminal | T568B colour |
|---|---|---|---|
| 1, 2 | PARALLEL_CANH, PARALLEL_CANL | – | |
| 3, 4, 5 | SYC-RX1, SYC-RX2, SYC-RX3 | – | |
| 6 | GND-COM | – | |
| 7 | RESERVED_485B | **B** | white-brown |
| 8 | RESERVED_485A | **A** | brown |

✅ Advised by SolaX support (December 2026): A to pin 8, B to pin 7, no GND. This matches the
*X3-NEO-LV User Manual* (V4.0, sections 9.1 and 9.7.1), which describes pins 7 and 8 of
COM7/COM8 as Modbus RS-485.

Pins 1–6 are the parallel-operation bus. Leave them unconnected in the dongle cable.

Pass the COM7 cable through the **COM 2** gland on the enclosure: the manual routes the
cables for COM7 and COM8 that way. The labels on the glands (**COM 1**, **COM 2**) do not
mean the sockets with those numbers.

⚠️ Not verified: with several inverters in parallel, COM7/COM8 carry the parallel cables. Ask
on Discord how to connect the dongle in that case.

## Alternative: COM1 port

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
(pin 4 = A, pin 5 = B). SolaX support pointed to COM7, though, so treat COM1 as a fallback.

Pins **1 and 2** of COM1 are the **EPO** (Emergency Power Off) input: according to the
manual it shuts down the entire inverter system. Leave the wires from these pins (the orange
pair in a T568B cable) unconnected and insulated at the dongle end. Do not join them to each
other or to any dongle terminal. If an emergency stop switch is already wired to COM1, it
shares the plug with the dongle: ask your installer how to combine both in one cable.

The manual names no gland for socket COM1. Pass the cable through a free hole in the COM 1
or COM 2 gland.

## Modbus settings

The X3-NEO-LV manual gives neither the Modbus address nor the baud rate. The documentation
of the SolaX Modbus integration for Home Assistant gives address **1** as the SolaX default
(some users had **4**) and advises checking the baud rate in the inverter's menu. Compare
these values with the port settings in the dongle's web panel.
⚠️ Not verified for the X3-NEO-LV.

## Support status

Whether the inverter works with GbbDongle depends on support in GbbOptimizer. Ask on the
GbbDongle Discord channel before you buy hardware for a SolaX.

## Sources

- SolaX support, reply to an RS485 wiring question (December 2026).
- SolaX, *X3-NEO-LV Series User Manual*, V4.0, sections 9.1–9.7: [PDF (solaxpower.com)](https://www.solaxpower.com/uploads/file/x3-neo-lv-series-user-manual-en.pdf)
- Homeassistant SolaX Modbus integration, *Modbus adapter setup*: [documentation (readthedocs.io)](https://homeassistant-solax-modbus.readthedocs.io/en/latest/modbus-adaptor-setup/)
