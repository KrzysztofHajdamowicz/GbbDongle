---
title: "SolaX X3-NEO-LV"
translationKey: pinouts-solax
weight: 50
description: "SolaX X3-NEO-LV: gniazdo COM7, pin 8 (A) i pin 7 (B), według supportu SolaX. Alternatywa z instrukcji: COM1, piny 4 (A) i 5 (B)."
---

Rysunki wtyczek są w [konwencji strony]({{< relref "/pinouty" >}}): styki do siebie, zatrzask z tyłu, piny po
lewej, kabel w prawo, pin 1 na dole.

Dotyczy trójfazowych hybryd niskonapięciowych **X3-NEO-5K-LV … X3-NEO-20K-LV**.

## Którego gniazda użyć

Dongle podłączamy do gniazda **COM7**, piny **7 i 8**. Tak zalecił support SolaX w
grudniu 2026. Instrukcja opisuje te piny jako linię Modbus RS-485 gniazd równoległych
COM7/COM8.

Instrukcja wskazuje też drugi port Modbus RS-485: piny 4 i 5 gniazda **COM1**. Opisujemy go
niżej jako alternatywę.

![Blok gniazd SolaX X3-NEO-LV od frontu: COM7 w dolnym rzędzie, COM1 w lewym górnym rogu, wszystkie gniazda zatrzaskiem w dół](img/pinouts/solax-x3-neo-lv-com.svg)

Oba gniazda są w bloku ośmiu gniazd RJ45 wewnątrz falownika. Na rysunku w instrukcji
COM1…COM4 tworzą górny rząd, a COM5…COM8 dolny. Wszystkie gniazda mają wycięcie na zatrzask
na dole, więc pin 1 jest po lewej.

Nie używaj pozostałych gniazd z liniami RS485:

- **COM2**: piny 1/2 opisane „485B/485A”, ale instrukcja nie podaje, do czego służą. Piny 3/4
  obsługują ładowarkę EV, piny 5/6 to DB_485.
- **COM5** to bateria (BMS), **COM6** to licznik energii i przekładniki CT.

## Gniazdo COM7 (zalecane przez SolaX)

![SolaX X3-NEO-LV, gniazdo COM7: pin 7 RESERVED_485B, pin 8 RESERVED_485A](img/pinouts/solax-x3-neo-lv-com7.svg)

| Pin | Sygnał (SolaX) | Zacisk dongla | Kolor T568B |
|---|---|---|---|
| 1, 2 | PARALLEL_CANH, PARALLEL_CANL | – | |
| 3, 4, 5 | SYC-RX1, SYC-RX2, SYC-RX3 | – | |
| 6 | GND-COM | – | |
| 7 | RESERVED_485B | **B** | biało-brązowy |
| 8 | RESERVED_485A | **A** | brązowy |

✅ Zalecenie supportu SolaX (grudzień 2026): A na pin 8, B na pin 7, bez GND. Zgodne z
instrukcją *X3-NEO-LV User Manual* (V4.0, rozdz. 9.1 i 9.7.1), która opisuje piny 7 i 8
gniazd COM7/COM8 jako Modbus RS-485.

Piny 1–6 to magistrala pracy równoległej. W kablu dongla zostaw je niepodłączone.

Kabel do COM7 wprowadź przez dławik **COM 2** na obudowie: tą drogą instrukcja prowadzi
kable do gniazd COM7 i COM8. Napisy na dławikach (**COM 1**, **COM 2**) nie oznaczają gniazd
o tych numerach.

⚠️ Niezweryfikowane: przy kilku falownikach pracujących równolegle gniazda COM7/COM8 zajmują
kable równoległe. Jak wtedy podłączyć dongle, zapytaj na Discordzie.

## Alternatywa: gniazdo COM1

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
Home Assistanta. Support SolaX wskazał jednak COM7, więc COM1 traktuj jako zapasowe.

Piny **1 i 2** gniazda COM1 to wejście **EPO** (Emergency Power Off): według instrukcji
wyłącza ono cały system falownika. Przewody z tych pinów (para pomarańczowa w kablu T568B)
zostaw po stronie dongla niepodłączone i odizolowane. Nie łącz ich ze sobą ani z żadnym
zaciskiem dongla. Jeśli do COM1 jest już podłączony wyłącznik awaryjny, dzieli on wtyczkę z
donglem: zapytaj instalatora, jak połączyć oba w jednym kablu.

Instrukcja nie wskazuje dławika dla gniazda COM1. Kabel wprowadź przez wolny otwór w
dławiku COM 1 albo COM 2.

## Ustawienia Modbus

Instrukcja X3-NEO-LV nie podaje adresu Modbus ani prędkości transmisji. Dokumentacja
integracji SolaX Modbus dla Home Assistanta podaje dla falowników SolaX domyślny adres **1**
(niektórzy użytkownicy mieli **4**) i radzi sprawdzić prędkość w menu falownika. Porównaj te
wartości z ustawieniami portu w panelu dongla.
⚠️ Niezweryfikowane dla X3-NEO-LV.

## Status obsługi

Czy falownik działa z GbbDongle, zależy od obsługi w GbbOptimizerze. Zapytaj na kanale
GbbDongle na Discordzie, zanim kupisz sprzęt pod SolaX.

## Źródła

- Support SolaX, odpowiedź na zapytanie o podłączenie RS485 (grudzień 2026).
- SolaX, *X3-NEO-LV Series User Manual*, V4.0, rozdz. 9.1–9.7: [PDF (solaxpower.com)](https://www.solaxpower.com/uploads/file/x3-neo-lv-series-user-manual-en.pdf)
- Homeassistant SolaX Modbus integration, *Modbus adapter setup*: [dokumentacja (readthedocs.io)](https://homeassistant-solax-modbus.readthedocs.io/en/latest/modbus-adaptor-setup/)
