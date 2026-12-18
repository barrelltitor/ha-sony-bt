# Sony Bluetooth Volume

My LG showed a different volume from my Sony HT-RT4. This integration reads the soundbar directly over Bluetooth Classic (AVRCP), even while it plays TV audio over HDMI ARC.

## Install

1. In Home Assistant, open **Settings → Marketplace** (or **HACS**) and add `barrelltitor/ha-sony-bt` as a custom repository of type **Integration**.
2. Download **Sony Bluetooth Volume** and restart Home Assistant.
3. Go to **Settings → Devices & services → Add integration → Sony Bluetooth Volume**. Enter the soundbar's Bluetooth address. On Linux you can find it with `bluetoothctl scan bredr` while the soundbar is discoverable.

Home Assistant needs access to a local Bluetooth Classic adapter. An ESPHome Bluetooth proxy can't carry this connection. The HT-RT4 was tested on Home Assistant 2026.12.2.

## Sensors

The volume sensor shows a percentage. Its `avrcp_raw` attribute holds the original 0–127 reading, and `volume_level` has the same value scaled to 0–1 for a [Universal Media Player](https://www.home-assistant.io/integrations/universal/).

For a second sensor that estimates the number on the Sony display, set **Front-panel maximum** to **50**. That matched the HT-RT4 at levels 0, 3, 4 and 10. Leave it at **0** if you only want the percentage.

The integration only reads volume. Keep using the TV or soundbar remote to adjust it.
