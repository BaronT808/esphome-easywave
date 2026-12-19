<p align="center"><img src="assets/icon.svg" alt="ESPHome Easywave" width="160"></p>

# ESPHome Easywave

[![Install in the browser](https://img.shields.io/badge/Install%20in%20the%20browser-ESP%20Web%20Tools-1F3A5F?logo=esphome&logoColor=white)](https://baront808.github.io/esphome-easywave/)

**[English](#english) · [Deutsch](#deutsch)**

---

## English

Switch **Eldat Easywave** actuators (868.3 MHz) from Home Assistant and receive Easywave hand
transmitters and wall switches – with an **ESP32** and a cheap **CC1101** radio module, no Eldat USB
stick needed.

> ⚠️ **Early version.** Tested with an ESP32-C3 Super Mini, a green CC1101 "868MHz" module, two Eldat
> RCJ01 flush-mounted receivers and an RX09 hand transmitter. The classic ESP32 is not tested on
> hardware yet. Other Easywave devices (blinds, dimmers) should work the same way but are untested.

### 1. About this project

I am not a programmer. The code and this repository were created by **Claude (Anthropic's AI
assistant)** in conversation with me. I test on my own devices and decide what goes in. I can report
problems and test, but I cannot review the code myself like a developer would.

The radio protocol was worked out with the help of [easywave-tool](https://github.com/whitewhidow/easywave-tool)
by **whitewhidow** – see section 11.

### 2. What it can do

- **Send:** up to 16 own channels. Each channel is a virtual transmitter with its own address. You
  teach it to an actuator once, then it appears in Home Assistant as a switch, a blind (open / close,
  optionally stop) or a push button – whatever fits the actuator's operating mode.
- **Receive:** every Easywave transmitter is recognised automatically. Each button press shows up as
  sensor "Last received" (e.g. `3e2e50 A`) and as event `esphome.easywave` for automations.
- **Calibrate:** cheap CC1101 modules are often 50–100 kHz off. One button press plus holding a
  transmitter button for 10 seconds finds the right frequency and stores it.
- **Your existing transmitters keep working.** Every actuator stores up to 32 transmitters.

> ℹ️ Easywave is one-way: actuators do not report their state. Switches and blinds in Home Assistant show
> the last command sent from Home Assistant, not what someone did with a hand transmitter.

> 💡 **Optional: Home Assistant integration.** If you prefer clicking over YAML, the companion integration
> [ha-easywave-esp](https://github.com/BaronT808/ha-easywave-esp) uses this ESP as radio and adds a teach-in
> assistant in Home Assistant (choose operating mode, press the program button, confirm the LED – done).
> This component keeps working on its own; use whichever you like.

### 3. What you need

- An **ESP32-C3** (e.g. ESP32-C3 Super Mini) or a classic **ESP32** board
- A **CC1101 module for 868 MHz** (often green, 8 pins, with a small spring antenna). Modules for
  433 MHz do not work.
- 8 jumper wires
- Home Assistant with the **ESPHome** integration

**Optional: enclosure and carrier board.** For a tidy device there is a 3D-printable snap-fit enclosure
(three variants, no screws, no supports) and a small carrier board you can order at JLCPCB for a few
euros. Both are tested. Files, pictures and instructions: **[hardware/](hardware/README.md)**.

<p align="center"><a href="hardware/README.md"><img src="hardware/images/enclosure-pcb-exploded.png" alt="Enclosure with carrier board" width="420"></a></p>

### 4. Wiring

| CC1101 | ESP32-C3 | ESP32 |
|---|---|---|
| 3.3V (VCC) | 3.3 | 3V3 |
| GND | G | GND |
| SI (MOSI) | GPIO6 | GPIO23 |
| SCLK | GPIO4 | GPIO18 |
| SO (MISO) | GPIO5 | GPIO19 |
| GDO2 (receive) | GPIO1 | GPIO16 |
| GDO0 (send) | GPIO3 | GPIO17 |
| CSN | GPIO7 | GPIO5 |

> ⚠️ The CC1101 runs on **3.3 V only**. Pin order differs between module makers – check the pin
> labels of your module. On the ESP32-C3 avoid GPIO2, 8 and 9 (boot pins).

### 5. Installation step by step

**Option A – web installer (easiest)**
1. Wire the module as in section 4.
2. Open the [web installer](https://baront808.github.io/esphome-easywave/) in Chrome or Edge, connect
   the ESP via USB, click **Connect** and **Install**.
3. Enter your Wi-Fi. Home Assistant finds the device (**Settings → Devices & services**).
4. Continue with section 7 (calibration).

**Option B – your own ESPHome configuration**
1. Create a new device in the ESPHome Device Builder.
2. Below `ota:` add the content of [examples/easywave-esp32c3.yaml](examples/easywave-esp32c3.yaml)
   (or [easywave-esp32.yaml](examples/easywave-esp32.yaml)) from `external_components:` on.
3. Click **Install**.

Events (button presses) reach Home Assistant without any extra setting. The option **"Allow the device
to perform Home Assistant actions"** is not needed; leave it off unless your own YAML uses
`homeassistant.action`.

> 🔒 **Security:** The firmware from the web installer has no fixed key. When you add it to Home
> Assistant, Home Assistant creates an own encryption key for this device automatically (needs Home
> Assistant 2025.8 or newer). Updates over Wi-Fi (OTA) stay open until you take the device over in the
> ESPHome Device Builder ("Take control"). Then check that `api:` → `encryption:` has a `key:` and add an
> empty `encryption:` under `ota:` → `- platform: esphome` (new Device Builder devices have this already):
> updates are then only accepted encrypted with the same key.
> With option B, the Device Builder sets up both (key and OTA encryption) for you.

### 6. Configuration

```yaml
easywave:
  tx_pin: GPIO3              # CC1101 GDO0
  frequency_correction: 0    # start value in kHz before the first calibration
  repeats: 10                # telegrams per command
  on_receive:                # optional: variables address (e.g. "3e2e50") and button ("A", "B", "C", "D")
    - homeassistant.event:
        event: esphome.easywave
        data:
          address: !lambda "return address;"
          button: !lambda "return button;"
  on_release:                # optional: button released, same variables
    - homeassistant.event:
        event: esphome.easywave_release
        data:
          address: !lambda "return address;"
          button: !lambda "return button;"
```

| Platform | Entities |
|---|---|
| `switch` | `channel: 1..16` or `address:` of an existing transmitter – ON/OFF: A = on, B = off. Optional `listen:` (see below), `repeat_interval:` (heating, see below) |
| `cover` | `channel:` or `address:`, `mode: up_down` (A = open, B = close) or `mode: up_stop_down` (plus C = stop). Optional `listen:` |
| `button` | `type: press` with `channel:` and `button:` (A, B, C, D; default A) – one button press, for IMPULSE or UNIVERSAL mode; `type: learn` with `channel:` – teach a channel; `type: calibrate` – start calibration |
| `event` | `address:` of a transmitter – one entity per transmitter, event types A, B, C, D; `release: true` adds "released" |
| `number` | frequency correction in kHz (stored on the device) |
| `text_sensor` | `type: last_received` – last button press; `type: calibration` – calibration result; `type: learn` – guides you through teaching |

#### Which entity for which actuator?

Each channel is one virtual transmitter. Give it the entity type that matches the operating mode the
actuator is (or will be) taught in. The button assignment is the same as in Eldat's own Home Assistant
integration:

| Operating mode of the actuator | Entity in this component | Buttons sent |
|---|---|---|
| IMPULSE (1 button) | `button`, `type: press` | A |
| ON / OFF (2 buttons) | `switch` | A = on, B = off |
| UP / DOWN (2 buttons) | `cover`, `mode: up_down` | A = open, B = close |
| UP / STOP / DOWN (3 buttons) | `cover`, `mode: up_stop_down` | A = open, B = close, C = stop |
| UNIVERSAL (4 buttons) | four `button`s, `type: press`, `button: A` / `B` / `C` / `D` | one each |
| ON / OFF heating | `switch` with `repeat_interval: 4h` | A = on, B = off, repeated |

```yaml
cover:
  - platform: easywave
    channel: 5
    mode: up_stop_down
    name: "Living room blind"

button:
  - platform: easywave
    type: press
    channel: 6
    button: A
    name: "Garage door impulse"
```

Use each channel for only one entity type (except UNIVERSAL, which needs several buttons on the same
channel). The firmware from the web installer has 16 switches; after "Take control" in the ESPHome
Device Builder you can change single channels to `cover` or `button`. The addresses stay the same, so
taught actuators keep working.

#### Keeping the state right when a hand transmitter is used

Easywave actuators do not report back. If the same actuator is also switched by a hand transmitter,
list that transmitter under `listen:`. The switch or blind in Home Assistant then follows its buttons
(A = on / open, B = off / close, C = stop). This also works when the ESP itself sends with that
address via `easywave.send`:

```yaml
switch:
  - platform: easywave
    channel: 1
    name: "Terrace light"
    listen: [0x3e2e50]   # address as shown in "Last received"
```

#### Acting as an existing hand transmitter

Instead of `channel:` a switch or blind can take the `address:` of a transmitter that is already taught
to the actuator. Then nothing needs to be taught: the ESP sends as that transmitter, and the entity
follows the real transmitter's buttons automatically.

```yaml
switch:
  - platform: easywave
    address: 0x3e2e50
    name: "Terrace light"
```

#### Heating actuators

For heating (Eldat operating mode ON/OFF heating) add `repeat_interval: 4h`: the last state is sent
again every 4 hours, so a lost telegram does not leave the heating in the wrong state. Together with
`restore_mode: RESTORE_DEFAULT_OFF` the state is also sent again after a restart of the ESP.

#### Sending any telegram

From Home Assistant: the component brings its own action **`esphome.<device>_easywave_send`** (e.g.
`esphome.easywave_gateway_easywave_send`) with `address` (number, e.g. `4075088` for 0x3e2e50), `key`
(A, B, C or D) and `repeats` (0 = default, at most 300 ≈ 11 s). Invalid values are rejected and logged, nothing is sent. Nothing needs to be added to the YAML. Switch it off with
`api_action: false` under `easywave:`.

Send any Easywave telegram from an ESPHome automation, e.g. to imitate your existing hand transmitter:

```yaml
- easywave.send:
    address: 0x3e2e50
    button: A        # A = on, B = off
```

The `cc1101:` settings in the examples (2-FSK, 4.76 kHz deviation, 135 kHz bandwidth) must stay as
they are. Do **not** set `gdo0_pin` there: the easywave component drives GDO0 itself.

### 7. Calibration

1. In Home Assistant press **Calibrate**.
2. Right away press and **hold a button of any Easywave transmitter for about 10 seconds**.
3. The sensor **Calibration** shows e.g. `Done: +73 kHz (heard +50 to +100 kHz, 19 telegrams)`. The
   value is stored and survives updates.

How it works: the ESP sweeps from −150 to +150 kHz. The further it is off, the longer the "high" parts
of the signal get compared to the "low" parts (about 5 µs per kHz). A straight line through all
measurements gives the point where both are equal. You can also type a value into **Frequency
correction** yourself.

### 8. Teaching an actuator (channels)

Teaching works the same way as with Eldat's own Home Assistant integration: the actuator waits in
program mode, Home Assistant sends button A once.

1. Decide on the operating mode (table in section 6) and give the channel the matching entity type.
2. Put the actuator into program mode **for this operating mode** – see its manual. On an Eldat RCJ01
   (ON/OFF): press the program button briefly (< 1.6 s), the LED blinks.
3. In Home Assistant press **Channel 1 learn**. The ESP sends button A for about 3 seconds. The sensor
   **Learn status** shows what is happening and what to check next.
4. **Check:** did the actuator's LED light steadily for about 4 seconds (or did the actuator confirm
   in another way, see its manual)? Then the channel is stored. If not: back to step 2, move the ESP
   closer or calibrate again.
5. Make sure the actuator has left program mode – the LED must no longer blink (RCJ01: press the
   program button briefly several times).
6. **Channel 1** now controls this actuator. Rename it in Home Assistant, e.g. to "Terrace light".

Channel addresses are derived from the ESP's MAC address, so two gateways in the neighbourhood never
share an address. If you replace the ESP, teach the channels again. The firmware from the web
installer has 16 channels; channels 5–16 are disabled at first (enable them under the device's
entities).

> ⚠️ An actuator can only be taught at its program button. Plan access to actuators in ceilings or
> outdoor boxes.

### 9. Using transmitters in automations

Trigger type **Event**, event type `esphome.easywave`, event data e.g.:

```yaml
address: 3e2e50
button: A
```

**Easier: one entity per transmitter.** An `event` entity shows the last button pressed and offers the
buttons as a list in the automation editor (trigger **Entity** → **Event**, event type A, B, C or D):

```yaml
event:
  - platform: easywave
    address: 0x3e2e50
    release: true      # optional: event type "released" when the button is let go
    name: "Hand transmitter hallway"
```

Every Easywave transmitter works: each channel of a transmitter has one address with up to four
buttons (A, B, C, D). A transmitter with several channels has several addresses – add one `event` per
address. Events come only from real button presses, not from what the ESP sends itself.

The address of a transmitter is shown in **Last received** as soon as you press one of its buttons.
Each press is reported once, also when the button is held. With `on_release` (section 6) you also get
event `esphome.easywave_release` when the button is let go (0.4 s after the last telegram) – for
"long press" or dimming automations: start on `esphome.easywave`, stop on `esphome.easywave_release`.

### 10. Troubleshooting

| Problem | Solution |
|---|---|
| Nothing is received | Calibrate (section 7). Check wiring, especially GDO2 and CSN. Log shows `Chip ID: 0x0004`? Then SPI is fine. |
| Received, but actuator does not switch | Was the channel taught? Calibrate again. Move the ESP closer for a test. |
| Calibration: "Failed: only 0 telegrams heard" | Start holding the transmitter button right after pressing Calibrate and keep it held for 10 s. |
| Wi-Fi drops (ESP32-C3 Super Mini) | Keep `output_power: 8.5dB` under `wifi:`. |
| Received telegrams marked "checksum unknown" | The transmitter uses address bits whose checksum is not known yet. It is accepted when it repeats. Please open an issue with the log line. |

### 11. Credits and license

- Protocol basis (timing, checksum, frame layout): [easywave-tool](https://github.com/whitewhidow/easywave-tool)
  by whitewhidow. No code was copied; that repository has no license file, only the protocol facts
  documented there were used.
- Radio driver: the [ESPHome `cc1101` component](https://esphome.io/components/cc1101/) (GPL-3.0 / MIT).
- Operating modes and teaching procedure follow ELDAT's own
  [Home Assistant integration](https://github.com/eldateas/HomeAssistant-Integration) (MIT). Only the
  button assignment and the procedure were taken over, no code.
- Web installer: [ESP Web Tools](https://esphome.github.io/esp-web-tools/) (Apache-2.0).
- Not affiliated with or endorsed by ELDAT EaS GmbH. "Easywave" is a trademark of its owner.

Copyright (C) 2026 BaronT808. This project is licensed under the **GNU General Public License v3.0** ([LICENSE](LICENSE)).

- **You may** use, copy, change and share it, also commercially.
- **You must** keep the license and copyright notice and publish changed versions under GPL-3.0 as
  well, with source code.
- **Not possible:** taking the code into closed-source products.
- **No warranty:** use at your own risk. You switch mains devices with it – the radio part is
  harmless, but check what you control.

---

## Deutsch

Schalte **Eldat-Easywave-Aktoren** (868,3 MHz) aus Home Assistant und empfange Easywave-Handsender
und Wandtaster – mit einem **ESP32** und einem günstigen **CC1101**-Funkmodul, ohne Eldat-USB-Stick.

> ⚠️ **Frühe Version.** Getestet mit einem ESP32-C3 Super Mini, einem grünen CC1101-Modul „868MHz“,
> zwei Eldat-Unterputzempfängern RCJ01 und einem Handsender RX09. Der klassische ESP32 ist noch nicht
> auf Hardware getestet. Andere Easywave-Geräte (Rollläden, Dimmer) sollten genauso funktionieren,
> sind aber nicht getestet.

### 1. Über dieses Projekt

Ich bin kein Programmierer. Der Code und dieses Repository wurden von **Claude (dem KI-Assistenten
von Anthropic)** im Gespräch mit mir erstellt. Ich teste auf meinen eigenen Geräten und entscheide,
was hineinkommt. Ich kann Probleme melden und testen, aber den Code nicht selbst wie ein Entwickler
prüfen.

Das Funkprotokoll wurde mit Hilfe von [easywave-tool](https://github.com/whitewhidow/easywave-tool)
von **whitewhidow** erarbeitet – siehe Abschnitt 11.

### 2. Was es kann

- **Senden:** bis zu 16 eigene Kanäle. Jeder Kanal ist ein virtueller Handsender mit eigener Adresse.
  Du lernst ihn einmal an einem Aktor an, danach erscheint er in Home Assistant als Schalter, als
  Rollladen (Auf / Zu, wahlweise mit Stopp) oder als Taster – passend zur Betriebsart des Aktors.
- **Empfangen:** Jeder Easywave-Sender wird automatisch erkannt. Jeder Tastendruck erscheint im
  Sensor „Last received“ (z. B. `3e2e50 A`) und als Ereignis `esphome.easywave` für Automationen.
- **Kalibrieren:** Günstige CC1101-Module liegen oft 50–100 kHz daneben. Ein Knopfdruck plus
  10 Sekunden eine Handsendertaste halten findet die richtige Frequenz und speichert sie.
- **Deine vorhandenen Handsender funktionieren weiter.** Jeder Aktor speichert bis zu 32 Sender.

> ℹ️ Easywave funkt nur in eine Richtung: Aktoren melden ihren Zustand nicht zurück. Schalter und
> Rollläden in Home Assistant zeigen den letzten Befehl aus Home Assistant, nicht was jemand am Handsender gedrückt hat.

> 💡 **Optional: Home-Assistant-Integration.** Wer lieber klickt statt YAML zu schreiben: Die Begleit-Integration
> [ha-easywave-esp](https://github.com/BaronT808/ha-easywave-esp) benutzt diesen ESP als Funkmodul und bringt einen
> Anlern-Assistenten in Home Assistant mit (Betriebsart wählen, Programmiertaste drücken, LED bestätigen – fertig).
> Diese Komponente funktioniert weiterhin allein; nimm, was dir lieber ist.

### 3. Was du brauchst

- Einen **ESP32-C3** (z. B. ESP32-C3 Super Mini) oder ein klassisches **ESP32**-Board
- Ein **CC1101-Modul für 868 MHz** (oft grün, 8 Pins, mit kleiner Spiralantenne). Module für
  433 MHz funktionieren nicht.
- 8 Steckkabel
- Home Assistant mit der **ESPHome**-Integration

**Optional: Gehäuse und Trägerplatine.** Für ein ordentliches Gerät gibt es ein 3D-druckbares
Klick-Gehäuse (drei Varianten, ohne Schrauben, ohne Stützen) und eine kleine Trägerplatine, die man für
ein paar Euro bei JLCPCB bestellen kann. Beides ist getestet. Dateien, Bilder und Anleitung:
**[hardware/](hardware/README.md)**.

<p align="center"><a href="hardware/README.md"><img src="hardware/images/enclosure-pcb-exploded.png" alt="Gehäuse mit Trägerplatine" width="420"></a></p>

### 4. Verdrahtung

| CC1101 | ESP32-C3 | ESP32 |
|---|---|---|
| 3.3V (VCC) | 3.3 | 3V3 |
| GND | G | GND |
| SI (MOSI) | GPIO6 | GPIO23 |
| SCLK | GPIO4 | GPIO18 |
| SO (MISO) | GPIO5 | GPIO19 |
| GDO2 (Empfang) | GPIO1 | GPIO16 |
| GDO0 (Senden) | GPIO3 | GPIO17 |
| CSN | GPIO7 | GPIO5 |

> ⚠️ Der CC1101 verträgt **nur 3,3 V**. Die Pin-Reihenfolge ist je nach Hersteller verschieden –
> richte dich nach der Beschriftung deines Moduls. Beim ESP32-C3 GPIO2, 8 und 9 meiden (Boot-Pins).

### 5. Installation Schritt für Schritt

**Weg A – Web-Installer (am einfachsten)**
1. Modul wie in Abschnitt 4 anschließen.
2. Den [Web-Installer](https://baront808.github.io/esphome-easywave/) in Chrome oder Edge öffnen, den
   ESP per USB anschließen, **Connect** und **Install** klicken.
3. WLAN eingeben. Home Assistant findet das Gerät (**Einstellungen → Geräte & Dienste**).
4. Weiter mit Abschnitt 7 (Kalibrierung).

**Weg B – eigene ESPHome-Konfiguration**
1. Im ESPHome Device Builder ein neues Gerät anlegen.
2. Unter `ota:` den Inhalt von [examples/easywave-esp32c3.yaml](examples/easywave-esp32c3.yaml)
   (oder [easywave-esp32.yaml](examples/easywave-esp32.yaml)) ab `external_components:` einfügen.
3. Auf **Install** klicken.

Ereignisse (Tastendrücke) kommen ohne weitere Einstellung in Home Assistant an. Die Option **„Dem
Gerät erlauben, Home-Assistant-Aktionen auszuführen“** wird nicht gebraucht; lass sie aus, außer deine
eigene YAML nutzt `homeassistant.action`.

> 🔒 **Sicherheit:** Die Firmware aus dem Web-Installer hat keinen festen Schlüssel. Beim Hinzufügen in
> Home Assistant erzeugt Home Assistant automatisch einen eigenen Schlüssel für genau dieses Gerät
> (ab Home Assistant 2025.8). Updates über WLAN (OTA) bleiben offen, bis du das Gerät im ESPHome Device
> Builder übernimmst („Take control“). Dann prüfen, ob unter `api:` → `encryption:` ein `key:` steht, und unter
> `ota:` → `- platform: esphome` ein leeres `encryption:` ergänzen (neue Device-Builder-Geräte haben das schon):
> Updates werden dann nur noch verschlüsselt mit demselben Schlüssel angenommen.
> Bei Weg B richtet der Device Builder beides (Schlüssel und OTA-Verschlüsselung) selbst ein.

### 6. Konfiguration

```yaml
easywave:
  tx_pin: GPIO3              # CC1101 GDO0
  frequency_correction: 0    # Startwert in kHz vor der ersten Kalibrierung
  repeats: 10                # Telegramme pro Befehl
  on_receive:                # optional: Variablen address (z. B. "3e2e50") und button ("A", "B", "C", "D")
    - homeassistant.event:
        event: esphome.easywave
        data:
          address: !lambda "return address;"
          button: !lambda "return button;"
  on_release:                # optional: button released, same variables
    - homeassistant.event:
        event: esphome.easywave_release
        data:
          address: !lambda "return address;"
          button: !lambda "return button;"
```

| Plattform | Entitäten |
|---|---|
| `switch` | `channel: 1..16` oder `address:` eines vorhandenen Senders – EIN/AUS: A = Ein, B = Aus. Optional `listen:` (siehe unten), `repeat_interval:` (Heizung, siehe unten) |
| `cover` | `channel:` oder `address:`, `mode: up_down` (A = Auf, B = Zu) oder `mode: up_stop_down` (zusätzlich C = Stopp). Optional `listen:` |
| `button` | `type: press` mit `channel:` und `button:` (A, B, C, D; Standard A) – ein Tastendruck, für Betriebsart IMPULS oder UNIVERSAL; `type: learn` mit `channel:` – Kanal anlernen; `type: calibrate` – Kalibrierung starten |
| `event` | `address:` eines Senders – eine Entität pro Sender, Ereignistypen A, B, C, D; `release: true` ergänzt „released“ |
| `number` | Frequenzkorrektur in kHz (wird im Gerät gespeichert) |
| `text_sensor` | `type: last_received` – letzter Tastendruck; `type: calibration` – Ergebnis der Kalibrierung; `type: learn` – führt durchs Anlernen |

#### Welche Entität für welchen Aktor?

Jeder Kanal ist ein virtueller Handsender. Gib ihm den Entitätstyp, der zur Betriebsart passt, in der
der Aktor angelernt ist (oder wird). Die Tastenbelegung ist dieselbe wie in Eldats eigener
Home-Assistant-Integration:

| Betriebsart des Aktors | Entität in dieser Komponente | Gesendete Tasten |
|---|---|---|
| IMPULS (1 Taste) | `button`, `type: press` | A |
| EIN / AUS (2 Tasten) | `switch` | A = Ein, B = Aus |
| AUF / ZU (2 Tasten) | `cover`, `mode: up_down` | A = Auf, B = Zu |
| AUF / STOPP / ZU (3 Tasten) | `cover`, `mode: up_stop_down` | A = Auf, B = Zu, C = Stopp |
| UNIVERSAL (4 Tasten) | vier `button`, `type: press`, `button: A` / `B` / `C` / `D` | je eine |
| EIN / AUS Heizung | `switch` mit `repeat_interval: 4h` | A = Ein, B = Aus, wiederholt |

```yaml
cover:
  - platform: easywave
    channel: 5
    mode: up_stop_down
    name: "Rollladen Wohnzimmer"

button:
  - platform: easywave
    type: press
    channel: 6
    button: A
    name: "Garagentor Impuls"
```

Nutze jeden Kanal nur für einen Entitätstyp (außer UNIVERSAL, das braucht mehrere Taster auf demselben
Kanal). Die Firmware aus dem Web-Installer hat 16 Schalter; nach „Take control“ im ESPHome Device
Builder kannst du einzelne Kanäle auf `cover` oder `button` umstellen. Die Adressen bleiben gleich,
angelernte Aktoren funktionieren also weiter.

#### Zustand richtig halten, wenn auch ein Handsender schaltet

Easywave-Aktoren melden nichts zurück. Wird derselbe Aktor auch mit einem Handsender geschaltet, trag
diesen Sender unter `listen:` ein. Schalter oder Rollladen in Home Assistant folgen dann seinen Tasten
(A = Ein / Auf, B = Aus / Zu, C = Stopp). Das gilt auch, wenn der ESP selbst mit dieser Adresse über
`easywave.send` sendet:

```yaml
switch:
  - platform: easywave
    channel: 1
    name: "Terrassenlicht"
    listen: [0x3e2e50]   # Adresse wie in „Last received“ angezeigt
```

#### Einen vorhandenen Handsender nachahmen

Statt `channel:` kann ein Schalter oder Rollladen die `address:` eines Senders bekommen, der schon am
Aktor angelernt ist. Dann muss nichts angelernt werden: Der ESP sendet als dieser Sender, und die
Entität folgt automatisch den Tasten des echten Senders.

```yaml
switch:
  - platform: easywave
    address: 0x3e2e50
    name: "Terrassenlicht"
```

#### Heizungsaktoren

Für Heizungen (Eldat-Betriebsart EIN/AUS Heizung) `repeat_interval: 4h` ergänzen: Der letzte Zustand
wird alle 4 Stunden erneut gesendet, damit ein verlorenes Telegramm die Heizung nicht im falschen
Zustand lässt. Zusammen mit `restore_mode: RESTORE_DEFAULT_OFF` wird der Zustand auch nach einem
Neustart des ESP wieder gesendet.

#### Beliebige Telegramme senden

Aus Home Assistant: Die Komponente bringt eine eigene Aktion **`esphome.<gerät>_easywave_send`** mit (z. B.
`esphome.easywave_gateway_easywave_send`) mit `address` (Zahl, z. B. `4075088` für 0x3e2e50), `key`
(A, B, C oder D) und `repeats` (0 = Standard, höchstens 300 ≈ 11 s). Ungültige Werte werden abgelehnt und im Log gemeldet, es wird nichts gesendet. In der YAML muss dafür nichts ergänzt werden. Abschalten
mit `api_action: false` unter `easywave:`.

Beliebige Easywave-Telegramme aus einer ESPHome-Automation senden, z. B. um den vorhandenen Handsender
nachzuahmen:

```yaml
- easywave.send:
    address: 0x3e2e50
    button: A        # A = Ein, B = Aus
```

Die `cc1101:`-Einstellungen aus den Beispielen (2-FSK, 4,76 kHz Hub, 135 kHz Bandbreite) müssen so
bleiben. `gdo0_pin` dort **nicht** setzen: Die Easywave-Komponente steuert GDO0 selbst.

### 7. Kalibrierung

1. In Home Assistant auf **Calibrate** drücken.
2. Sofort eine Taste eines beliebigen Easywave-Senders **etwa 10 Sekunden gedrückt halten**.
3. Der Sensor **Calibration** zeigt z. B. `Done: +73 kHz (heard +50 to +100 kHz, 19 telegrams)`. Der
   Wert wird gespeichert und bleibt auch nach Updates erhalten.

So funktioniert es: Der ESP fährt von −150 bis +150 kHz durch. Je weiter er daneben liegt, desto
länger werden die „High“-Anteile des Signals gegenüber den „Low“-Anteilen (etwa 5 µs pro kHz). Eine
Gerade durch alle Messpunkte liefert den Punkt, an dem beide gleich lang sind. Du kannst den Wert
auch selbst unter **Frequency correction** eintragen.

### 8. Aktor anlernen (Kanäle)

Das Anlernen läuft genauso wie in Eldats eigener Home-Assistant-Integration: Der Aktor wartet im
Programmiermodus, Home Assistant sendet einmal Taste A.

1. Betriebsart festlegen (Tabelle in Abschnitt 6) und dem Kanal den passenden Entitätstyp geben.
2. Aktor in den Programmiermodus **für diese Betriebsart** bringen – siehe seine Bedienungsanleitung.
   Beim Eldat RCJ01 (EIN/AUS): Programmiertaste kurz drücken (< 1,6 s), die LED blinkt.
3. In Home Assistant **Channel 1 learn** drücken. Der ESP sendet etwa 3 Sekunden lang Taste A. Der
   Sensor **Learn status** zeigt, was gerade passiert und was du als Nächstes prüfen sollst.
4. **Prüfen:** Hat die LED am Aktor etwa 4 Sekunden durchgehend geleuchtet (oder hat der Aktor das
   Anlernen anders quittiert, siehe Anleitung)? Dann ist der Kanal gespeichert. Wenn nicht: zurück zu
   Schritt 2, den ESP näher heranbringen oder neu kalibrieren.
5. Sicherstellen, dass der Aktor den Programmiermodus verlassen hat – die LED darf nicht mehr blinken
   (RCJ01: Programmiertaste mehrfach kurz drücken).
6. **Channel 1** steuert jetzt diesen Aktor. In Home Assistant umbenennen, z. B. in „Terrassenlicht“.

Die Kanaladressen werden aus der MAC-Adresse des ESP berechnet, zwei Gateways in der Nachbarschaft
haben also nie dieselbe Adresse. Wenn du den ESP tauschst, die Kanäle neu anlernen. Die Firmware aus
dem Web-Installer hat 16 Kanäle; Kanal 5–16 sind zunächst deaktiviert (unter den Entitäten des
Geräts einschalten).

> ⚠️ Ein Aktor lässt sich nur an seiner Programmiertaste anlernen. Zugang zu Aktoren in Decken oder
> Außendosen einplanen.

### 9. Handsender in Automationen nutzen

Auslöser **Ereignis**, Ereignistyp `esphome.easywave`, Ereignisdaten z. B.:

```yaml
address: 3e2e50
button: A
```

**Einfacher: eine Entität pro Sender.** Eine `event`-Entität zeigt die zuletzt gedrückte Taste und bietet
die Tasten im Automations-Editor als Liste an (Auslöser **Entität** → **Ereignis**, Ereignistyp A, B, C
oder D):

```yaml
event:
  - platform: easywave
    address: 0x3e2e50
    release: true      # optional: Ereignistyp „released“ beim Loslassen
    name: "Handsender Flur"
```

Das funktioniert mit jedem Easywave-Sender: Jeder Kanal eines Senders hat eine Adresse mit bis zu vier
Tasten (A, B, C, D). Ein Sender mit mehreren Kanälen hat mehrere Adressen – dann je Adresse ein `event`.
Ereignisse kommen nur von echten Tastendrücken, nicht von dem, was der ESP selbst sendet.

Die Adresse eines Senders zeigt **Last received**, sobald du eine seiner Tasten drückst. Jeder
Tastendruck wird einmal gemeldet, auch wenn die Taste gehalten wird. Mit `on_release` (Abschnitt 6)
kommt zusätzlich das Ereignis `esphome.easywave_release`, sobald die Taste losgelassen wird (0,4 s nach
dem letzten Telegramm) – für „lange drücken“ oder Dimmen: Start bei `esphome.easywave`, Stopp bei
`esphome.easywave_release`.

### 10. Fehlersuche

| Problem | Lösung |
|---|---|
| Nichts wird empfangen | Kalibrieren (Abschnitt 7). Verdrahtung prüfen, besonders GDO2 und CSN. Steht im Log `Chip ID: 0x0004`? Dann passt SPI. |
| Empfang geht, Aktor schaltet nicht | Kanal angelernt? Neu kalibrieren. Zum Test den ESP näher heranbringen. |
| Kalibrierung: „Failed: only 0 telegrams heard“ | Direkt nach „Calibrate“ die Sendertaste drücken und 10 s gedrückt halten. |
| WLAN bricht ab (ESP32-C3 Super Mini) | `output_power: 8.5dB` unter `wifi:` behalten. |
| Empfangene Telegramme mit „checksum unknown“ | Der Sender nutzt Adressbits, deren Prüfsumme noch nicht bekannt ist. Er wird akzeptiert, wenn er sich wiederholt. Bitte ein Issue mit der Log-Zeile anlegen. |

### 11. Dank und Lizenz

- Protokollgrundlage (Timing, Prüfsumme, Telegrammaufbau): [easywave-tool](https://github.com/whitewhidow/easywave-tool)
  von whitewhidow. Es wurde kein Code übernommen; das Repository hat keine Lizenzdatei, genutzt
  wurden nur die dort dokumentierten Protokoll-Fakten.
- Funktreiber: die [ESPHome-Komponente `cc1101`](https://esphome.io/components/cc1101/) (GPL-3.0 / MIT).
- Betriebsarten und Ablauf beim Anlernen nach ELDATs eigener
  [Home-Assistant-Integration](https://github.com/eldateas/HomeAssistant-Integration) (MIT). Übernommen
  wurden nur die Tastenbelegung und der Ablauf, kein Code.
- Web-Installer: [ESP Web Tools](https://esphome.github.io/esp-web-tools/) (Apache-2.0).
- Kein Projekt von ELDAT EaS GmbH und nicht von ELDAT unterstützt. „Easywave“ ist eine Marke ihres
  Inhabers.

Copyright (C) 2026 BaronT808. Dieses Projekt steht unter der **GNU General Public License v3.0** ([LICENSE](LICENSE)).

- **Du darfst** es nutzen, kopieren, ändern und weitergeben, auch kommerziell.
- **Du musst** Lizenz und Copyright-Hinweis behalten und geänderte Versionen ebenfalls unter GPL-3.0
  mit Quellcode veröffentlichen.
- **Nicht möglich:** den Code in Closed-Source-Produkte übernehmen.
- **Keine Garantie:** Nutzung auf eigene Gefahr. Du schaltest damit Netzgeräte – der Funkteil ist
  harmlos, aber prüfe, was du steuerst.
