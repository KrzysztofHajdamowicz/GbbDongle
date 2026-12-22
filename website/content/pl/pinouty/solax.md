---
title: "SolaX X3-NEO-LV"
translationKey: pinouts-solax
weight: 50
description: "Gniazdo COM1 w hybrydach SolaX X3-NEO-LV: pin 4 (A), pin 5 (B), pin 3 lub 6 (GND). Piny 1 i 2 to wejście EPO."
---

Rysunki wtyczek są w [konwencji strony]({{< relref "/pinouty" >}}): styki do siebie, zatrzask z tyłu, piny po
lewej, kabel w prawo, pin 1 na dole.

Dotyczy trójfazowych hybryd niskonapięciowych **X3-NEO-5K-LV … X3-NEO-20K-LV**.

## Którego gniazda użyć

Dongle podłączamy do gniazda **COM1**. To gniazdo RJ45 wewnątrz falownika, w bloku ośmiu
gniazd COM1…COM8. Instrukcja opisuje piny 4 i 5 tego gniazda jako linię Modbus RS-485.

![Blok gniazd SolaX X3-NEO-LV od frontu: COM1 w lewym górnym rogu, wszystkie gniazda zatrzaskiem w dół](img/pinouts/solax-x3-neo-lv-com.svg)

Na rysunku w instrukcji COM1…COM4 tworzą górny rząd, a COM5…COM8 dolny. Wszystkie gniazda
mają wycięcie na zatrzask na dole, więc pin 1 jest po lewej.

Nie używaj pozostałych gniazd z liniami RS485:

- **COM2**: piny 1/2 opisane „485B/485A”, ale instrukcja nie podaje, do czego służą. Piny 3/4
  obsługują ładowarkę EV, piny 5/6 to DB_485.
- **COM5** to bateria (BMS), **COM6** to licznik energii i przekładniki CT.
- **COM7/COM8** mają Modbus RS-485 na pinach 7/8, ale służą do pracy równoległej.

## Gniazdo COM1

![SolaX X3-NEO-LV, gniazdo COM1: pin 4 RED-485A, pin 5 RED-485B, piny 3 i 6 GND-COM](img/pinouts/solax-x3-neo-lv-com1.svg)

| Pin | Sygnał (SolaX) | Zacisk dongla | Kolor T568B |
|---|---|---|---|
| 1 | SHUTDOWN1_IN0 (EPO) | – nie podłączaj | biało-pomarańczowy |
| 2 | SHUTDOWN1_IN (EPO) | – nie podłączaj | pomarańczowy |
| 3 | GND-COM | GND (opcjonalnie) | biało-zielony |
| 4 | RED-485A | **A** | niebieski |
| 5 | RED-485B | **B** | biało-niebieski |
| 6 | GND-COM | GND (opcjonalnie) | zielony |
| 7, 8 | NG | – | |

✅ Potwierdzone w instrukcji *X3-NEO-LV User Manual* (V4.0, 2026-07-27, rozdz. 9.1 i tabela
9-6). Ten sam układ (pin 4 = A, pin 5 = B) podaje dokumentacja integracji SolaX Modbus dla
Home Assistanta.

## Uwaga: piny 1 i 2 to awaryjne wyłączenie

Piny **1 i 2** gniazda COM1 to wejście **EPO** (Emergency Power Off): według instrukcji
wyłącza ono cały system falownika. Przewody z tych pinów (para pomarańczowa w kablu T568B)
zostaw po stronie dongla niepodłączone i odizolowane. Nie łącz ich ze sobą ani z żadnym
zaciskiem dongla. Jeśli do COM1 jest już podłączony wyłącznik awaryjny, dzieli on wtyczkę z
donglem: zapytaj instalatora, jak połączyć oba w jednym kablu.

## Dławiki COM 1 i COM 2 to nie gniazda

Na obudowie falownika są dwa dławiki kablowe opisane **COM 1** i **COM 2**. To przepusty, a
nie gniazda o tych numerach: instrukcja prowadzi przez dławik COM 1 kable do gniazd COM5 i
COM6, a przez dławik COM 2 kable do gniazd COM4, COM7 i COM8. Dla gniazda COM1 instrukcja
nie wskazuje dławika. Kabel dongla wprowadź przez wolny otwór w jednym z nich i wepnij do
gniazda **COM1** wewnątrz.

## Ustawienia Modbus

Instrukcja X3-NEO-LV nie podaje adresu Modbus ani prędkości transmisji dla COM1.
Dokumentacja integracji SolaX Modbus dla Home Assistanta podaje dla falowników SolaX
domyślny adres **1** (niektórzy użytkownicy mieli **4**) i radzi sprawdzić prędkość w menu
falownika. Porównaj te wartości z ustawieniami portu w panelu dongla.
⚠️ Niezweryfikowane dla X3-NEO-LV.

## Status obsługi

Czy falownik działa z GbbDongle, zależy od obsługi w GbbOptimizerze. Zapytaj na kanale
GbbDongle na Discordzie, zanim kupisz sprzęt pod SolaX.

## Źródła

- SolaX, *X3-NEO-LV Series User Manual*, V4.0, rozdz. 9.1–9.7: [PDF (solaxpower.com)](https://www.solaxpower.com/uploads/file/x3-neo-lv-series-user-manual-en.pdf)
- Homeassistant SolaX Modbus integration, *Modbus adapter setup*: [dokumentacja (readthedocs.io)](https://homeassistant-solax-modbus.readthedocs.io/en/latest/modbus-adaptor-setup/)
