#!/bin/sh
# APK'ya gömülen çevrimdışı modelleri indirir (git'e girmez, büyük). android/ klasöründen çalıştır.
set -e
mkdir -p /tmp/vosk && cd /tmp/vosk
curl -fLO https://alphacephei.com/vosk/models/vosk-model-small-tr-0.3.zip
curl -fLO https://alphacephei.com/vosk/models/vosk-model-spk-0.4.zip
unzip -qo vosk-model-small-tr-0.3.zip; unzip -qo vosk-model-spk-0.4.zip
cd - >/dev/null
mkdir -p app/src/main/assets
rm -rf app/src/main/assets/vosk-tr app/src/main/assets/vosk-spk
cp -r /tmp/vosk/vosk-model-small-tr-0.3 app/src/main/assets/vosk-tr
cp -r /tmp/vosk/vosk-model-spk-0.4 app/src/main/assets/vosk-spk
