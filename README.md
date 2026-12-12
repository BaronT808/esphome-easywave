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
  teach it to an actuator once, then it appears as a switch in Home Assistant.
- **Receive:** every Easywave transmitter is recognised automatically. Each button press shows up as
  sensor "Last received" (e.g. `3e2e50 A`) and as event `esphome.easywave` for automations.
- **Calibrate:** cheap CC1101 modules are often 50–100 kHz off. One button press plus holding a
  transmitter button for 10 seconds finds the right frequency and stores it.
- **Your existing transmitters keep working.** Every actuator stores up to 32 transmitters.

> ℹ️ Easywave is one-way: actuators do not report their state. The switch in Home Assistant shows the
> last command sent from Home Assistant, not what someone did with a hand transmitter.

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

To get events in Home Assistant: **Settings → Devices & services → ESPHome →** your device **→ ⚙️**
and switch on **"Allow the device to perform Home Assistant actions"**.

### 6. Configuration

```yaml
easywave:
  tx_pin: GPIO3              # CC1101 GDO0
  frequency_correction: 0    # start value in kHz before the first calibration
  repeats: 10                # telegrams per command
  on_receive:                # optional: variables address (e.g. "3e2e50") and button ("A", "b", "c", "D")
    - homeassistant.event:
        event: esphome.easywave
        data:
          address: !lambda "return address;"
          button: !lambda "return button;"
```

| Platform | Entities |
|---|---|
| `switch` | `channel: 1..16` – one switch per own channel |
| `button` | `type: learn` with `channel:` – teach a channel; `type: calibrate` – start calibration |
| `number` | frequency correction in kHz (stored on the device) |
| `text_sensor` | `type: last_received` – last button press; `type: calibration` – calibration result |

Send any Easywave telegram from an automation, e.g. to imitate your existing hand transmitter:

```yaml
- easywave.send:
    address: 0x3e2e50
    button: A        # A = on, b = off (buttons as printed on Eldat transmitters)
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

1. Put the actuator into learn mode. On an Eldat RCJ01: press the program button briefly (< 1.6 s),
   the LED blinks.
2. In Home Assistant press **Channel 1 learn**. The ESP sends for about 3 seconds; the LED lights for
   about 4 seconds – the channel is stored.
3. Return the actuator to normal mode (RCJ01: press the program button briefly several times).
4. **Channel 1** now switches this actuator. Rename it in Home Assistant, e.g. to "Terrace light".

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

The address of a transmitter is shown in **Last received** as soon as you press one of its buttons.
Each press is reported once, also when the button is held.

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
  Du lernst ihn einmal an einem Aktor an, danach erscheint er als Schalter in Home Assistant.
- **Empfangen:** Jeder Easywave-Sender wird automatisch erkannt. Jeder Tastendruck erscheint im
  Sensor „Last received“ (z. B. `3e2e50 A`) und als Ereignis `esphome.easywave` für Automationen.
- **Kalibrieren:** Günstige CC1101-Module liegen oft 50–100 kHz daneben. Ein Knopfdruck plus
  10 Sekunden eine Handsendertaste halten findet die richtige Frequenz und speichert sie.
- **Deine vorhandenen Handsender funktionieren weiter.** Jeder Aktor speichert bis zu 32 Sender.

> ℹ️ Easywave funkt nur in eine Richtung: Aktoren melden ihren Zustand nicht zurück. Der Schalter in
> Home Assistant zeigt den letzten Befehl aus Home Assistant, nicht was jemand am Handsender gedrückt hat.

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

Damit Ereignisse in Home Assistant ankommen: **Einstellungen → Geräte & Dienste → ESPHome →** dein
Gerät **→ ⚙️** und **„Dem Gerät erlauben, Home-Assistant-Aktionen auszuführen“** einschalten.

### 6. Konfiguration

```yaml
easywave:
  tx_pin: GPIO3              # CC1101 GDO0
  frequency_correction: 0    # Startwert in kHz vor der ersten Kalibrierung
  repeats: 10                # Telegramme pro Befehl
  on_receive:                # optional: Variablen address (z. B. "3e2e50") und button ("A", "b", "c", "D")
    - homeassistant.event:
        event: esphome.easywave
        data:
          address: !lambda "return address;"
          button: !lambda "return button;"
```

| Plattform | Entitäten |
|---|---|
| `switch` | `channel: 1..16` – ein Schalter pro eigenem Kanal |
| `button` | `type: learn` mit `channel:` – Kanal anlernen; `type: calibrate` – Kalibrierung starten |
| `number` | Frequenzkorrektur in kHz (wird im Gerät gespeichert) |
| `text_sensor` | `type: last_received` – letzter Tastendruck; `type: calibration` – Ergebnis der Kalibrierung |

Beliebige Easywave-Telegramme aus einer Automation senden, z. B. um den vorhandenen Handsender
nachzuahmen:

```yaml
- easywave.send:
    address: 0x3e2e50
    button: A        # A = Ein, b = Aus (Tasten wie auf Eldat-Sendern aufgedruckt)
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

1. Aktor in den Lernmodus bringen. Beim Eldat RCJ01: Programmiertaste kurz drücken (< 1,6 s), die LED
   blinkt.
2. In Home Assistant **Channel 1 learn** drücken. Der ESP sendet etwa 3 Sekunden, die LED leuchtet
   etwa 4 Sekunden – der Kanal ist gespeichert.
3. Aktor zurück in den Betrieb bringen (RCJ01: Programmiertaste mehrfach kurz drücken).
4. **Channel 1** schaltet jetzt diesen Aktor. In Home Assistant umbenennen, z. B. in „Terrassenlicht“.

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

Die Adresse eines Senders zeigt **Last received**, sobald du eine seiner Tasten drückst. Jeder
Tastendruck wird einmal gemeldet, auch wenn die Taste gehalten wird.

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
