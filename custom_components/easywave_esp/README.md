# Easywave ESP Gateway – Home Assistant integration (TEST)

**English · [Deutsch](#deutsch)**

> ⚠️ Test version on a separate branch. It does **not** replace the ESPHome component: the ESPHome setup keeps
> working on its own, with or without this integration.

A teach-in assistant in Home Assistant, similar to Eldat's own integration, that uses the ESP with the
`easywave` ESPHome component as radio:

- **Teach receiver:** name, operating mode (ON/OFF, UP/DOWN, UP/STOP/DOWN, IMPULSE, UNIVERSAL, HEATING),
  area → press the receiver's program button → the ESP sends the teach telegram → "Did the LED light up
  for 4 s?" → the device appears with its entity. Each receiver gets its own random address, unlimited.
- **Add transmitter:** press any button on a hand transmitter → it appears as an event entity
  (button A/b/c/D) for automations.
- **Follow a hand transmitter (optional):** a switch or cover also changes its state when that hand transmitter is pressed.
- **HEATING:** the last command is sent again every 4 hours.

## Installation

1. ESP: add the `actions:` block from `examples/ha-integration-api-actions.yaml` under the existing `api:` of the gateway and install.
2. Copy the folder `custom_components/easywave_esp` to `/config/custom_components/` in Home Assistant, restart.
3. Settings → Devices & services → Add integration → "Easywave ESP Gateway (Test)".
4. On the integration: "Teach receiver" / "Add transmitter".

**Back to ESPHome only:** delete the integration and the folder. The ESP and its channels are not affected.

---

## Deutsch

> ⚠️ Testversion auf einem eigenen Zweig. Sie ersetzt die ESPHome-Komponente **nicht**: Die ESPHome-Einrichtung
> funktioniert weiter wie bisher, mit oder ohne diese Integration.

Ein Anlern-Assistent in Home Assistant, ähnlich wie bei Eldat, der den ESP mit der ESPHome-Komponente
`easywave` als Funkmodul benutzt:

- **Empfänger anlernen:** Name, Betriebsart (EIN/AUS, AUF/ZU, AUF/STOPP/ZU, IMPULS, UNIVERSAL, HEIZUNG),
  Bereich → Programmiertaste am Empfänger drücken → der ESP sendet das Anlern-Telegramm → „Hat die LED 4 s
  geleuchtet?“ → das Gerät erscheint mit seiner Entität. Jeder Empfänger bekommt eine eigene Zufallsadresse, ohne Begrenzung.
- **Sender hinzufügen:** eine Taste am Handsender drücken → er erscheint als Ereignis-Entität (Taste A/b/c/D) für Automationen.
- **Handsender mitverfolgen (optional):** Schalter oder Rollladen ändern ihren Zustand auch, wenn dieser Handsender gedrückt wird.
- **HEIZUNG:** der letzte Befehl wird alle 4 Stunden wiederholt.

## Installation

1. ESP: den `actions:`-Block aus `examples/ha-integration-api-actions.yaml` unter das vorhandene `api:` des Gateways setzen und installieren.
2. Ordner `custom_components/easywave_esp` nach `/config/custom_components/` in Home Assistant kopieren, neu starten.
3. Einstellungen → Geräte & Dienste → Integration hinzufügen → „Easywave ESP Gateway (Test)“.
4. Bei der Integration: „Empfänger anlernen“ / „Sender hinzufügen“.

**Zurück zu nur ESPHome:** Integration löschen und den Ordner löschen. Der ESP und seine Kanäle bleiben unverändert.
