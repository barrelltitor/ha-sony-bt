# Sony Bluetooth Volume

My TV showed the wrong volume for my Sony HT-RT4. HDMI ARC doesn't report volume level on the ht-rt4 for whatever reason. This connects via bluetooth and gets the sound level that way. You can use TV input while it's connected to bluetooth. If you were already using the bluetooth I'm not sure what happens, will need someone to test it. 

This adds a sensor that shows the Sony’s volume on the same scale as its front panel.

## Install

1. Add `barrelltitor/ha-sony-bt` as a custom **Integration** repository in Marketplace or HACS.
2. Download **Sony Bluetooth Volume** and restart Home Assistant.
3. Add **Sony Bluetooth Volume** in **Settings → Devices & services** and enter the soundbar’s Bluetooth address. Leave the front-panel maximum at **50** for the HT-RT4.

Home Assistant needs a local Bluetooth Classic adapter. 

I do not have other models to test or need other features integrated, but if anyone else does let me know! Happy to implement. 
