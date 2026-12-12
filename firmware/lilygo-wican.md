# WiCAN on LILYGO T-CAN485 V1.1

This bench port applies to WiCAN upstream commit
`b44b3998f4ebf7c4b4eeb8ad12df75738de67c10`. It keeps the upstream
license and uses the same RGB component as the passive diagnostic.

From this repository root, in an activated ESP-IDF 5.5.2 shell:

```sh
root=$(pwd)
git clone https://github.com/meatpiHQ/wican-fw.git wican-upstream
git -C wican-upstream checkout --detach b44b3998f4ebf7c4b4eeb8ad12df75738de67c10
git -C wican-upstream apply "$root/firmware/lilygo-wican.patch"
cp -R diagnostics/passive_can/components/status_rgb wican-upstream/components/
cd wican-upstream
idf.py -B build-lilygo -DIDF_TARGET=esp32 -DHARDWARE_VER=5 \
  -DSDKCONFIG=sdkconfig.lilygo -DSDKCONFIG_DEFAULTS=sdkconfig.lilygo.defaults build
```

The variant forces TWAI listen-only with a zero-length TX queue, rejects
`can_send` and skips automatic PID polling. It uses the confirmed 4 MiB
flash capacity and excludes upstream ADC and sleep code. The RGB component
receives connection and CAN RX events through a single LED task. The image
requires separate authorization before flashing. Verify its partition fit,
then USB boot, GPIO rails, CAN reception on an isolated bench, Wi-Fi and MQTT.
