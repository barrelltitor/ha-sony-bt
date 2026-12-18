# Sony Bluetooth Volume

My LG showed the wrong volume for my Sony HT-RT4. This adds a sensor that shows the Sony’s volume on the same scale as its front panel, even while TV audio plays over HDMI ARC.

## Install

1. Add `barrelltitor/ha-sony-bt` as a custom **Integration** repository in Marketplace or HACS.
2. Download **Sony Bluetooth Volume** and restart Home Assistant.
3. Add **Sony Bluetooth Volume** in **Settings → Devices & services** and enter the soundbar’s Bluetooth address. Leave the front-panel maximum at **50** for the HT-RT4.

Home Assistant needs a local Bluetooth Classic adapter. Tested with the Sony HT-RT4.
