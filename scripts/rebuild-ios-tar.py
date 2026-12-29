#!/usr/bin/env python3
# SPDX-License-Identifier: GPL-3.0-or-later
"""Rebuild build/ios/ios.tar from an official iDroid APK's prebuilt guest assets.

Used by fork builds that cannot reach the upstream xcode-27 runner: the guest binaries
and Metal bundles are unchanged by host-side tuning, so reusing them lets the Linux
build job compile ikernel, the GPU stack and the APK without a Mac.
"""

import os
import shutil
import sys
import tarfile
import urllib.request
import zipfile

APK_URL = "https://github.com/tiann/iDroid/releases/download/v0.13.0/iDroid-v0.13.0.apk"

# APK path -> build/ path; trailing slash means a directory prefix.
MAPPING = [
    ("assets/camera/ISP.mediacapture", "build/camera/ISP.mediacapture"),
    ("assets/airplay/H264H7.videoencoder", "build/guest-airplay/H264H7.videoencoder"),
    ("assets/audio/iDroidAudio.driver/", "build/guest-audio/iDroidAudio.driver/"),
    ("assets/gamepad/GamepadOutput.plugin/", "build/guest-gamepad/GamepadOutput.plugin/"),
    ("assets/audio-mac/iDroidAudio.driver/", "build/guest-audio-mac/iDroidAudio.driver/"),
    ("assets/daemons/idroid-daemon", "build/guest-daemon/idroid-daemon"),
    ("assets/daemons/idroid-camera-zoom.dylib", "build/camera/idroid-camera-zoom.dylib"),
    ("assets/daemons/idroid-map-snapshot.dylib", "build/guest-installer/idroid-map-snapshot.dylib"),
    ("assets/daemons/idroid-sensors.dylib", "build/guest-installer/idroid-sensors.dylib"),
    ("assets/daemons/idroid-airdrop.dylib", "build/guest-installer/idroid-airdrop.dylib"),
    ("assets/daemons/idroid-status-bar.dylib", "build/guest-installer/idroid-status-bar.dylib"),
    ("assets/daemons-tv/idroid-daemon", "build/guest-daemon/idroid-daemon-tvos"),
    ("assets/hooks-ios/", "build/guest-hooks/ios/"),
    ("assets/hooks-tvos/", "build/guest-hooks/tvos/"),
    ("assets/native-clock-phone/", "build/guest-stopwatch/native-clock-phone/"),
    ("assets/native-clock-watch/", "build/guest-stopwatch/native-clock-watch/"),
    ("assets/daemons-mac/idroid-dns", "build/guest-dns/idroid-dns-mac"),
    ("assets/daemons-mac/idroid-mac-input", "build/guest-installer/idroid-mac-input"),
    ("assets/daemons-mac/idroid-location", "build/guest-location/idroid-location-mac"),
    ("assets/share/Payload/", "build/guest-installer/share/Payload/"),
    ("assets/gpu/reims-graphics.bundle/", "build/gpu/bundle/reims-graphics.bundle/"),
    ("assets/gpu-watch/reims-graphics.bundle/", "build/gpu/bundle-watch/reims-graphics.bundle/"),
    ("assets/gpu-mac/reims-graphics.bundle/", "build/gpu/bundle-mac/reims-graphics.bundle/"),
]

TAR_ENTRIES = [
    "camera", "guest-airplay", "guest-audio", "guest-audio-mac", "guest-gamepad",
    "guest-installer", "guest-dns", "guest-location", "guest-hooks", "guest-daemon",
    "guest-stopwatch", "gpu/bundle/reims-graphics.bundle",
    "gpu/bundle-watch/reims-graphics.bundle", "gpu/bundle-mac/reims-graphics.bundle",
]


def main():
    apk = sys.argv[1] if len(sys.argv) > 1 else "/tmp/idroid-official.apk"
    if not os.path.exists(apk):
        print("fetching", APK_URL, flush=True)
        urllib.request.urlretrieve(APK_URL, apk)

    shutil.rmtree("build", ignore_errors=True)
    with zipfile.ZipFile(apk) as z:
        names = z.namelist()
        for src, dst in MAPPING:
            if src.endswith("/"):
                matches = [n for n in names if n.startswith(src) and not n.endswith("/")]
                if not matches:
                    raise SystemExit("missing APK prefix: " + src)
                for n in matches:
                    out = os.path.join(dst, n[len(src):])
                    os.makedirs(os.path.dirname(out), exist_ok=True)
                    with z.open(n) as fin, open(out, "wb") as fout:
                        shutil.copyfileobj(fin, fout)
            else:
                if src not in names:
                    raise SystemExit("missing APK entry: " + src)
                os.makedirs(os.path.dirname(dst), exist_ok=True)
                with z.open(src) as fin, open(dst, "wb") as fout:
                    shutil.copyfileobj(fin, fout)

    os.makedirs("build/ios", exist_ok=True)
    with tarfile.open("build/ios/ios.tar", "w") as tar:
        for entry in TAR_ENTRIES:
            path = os.path.join("build", entry)
            if not os.path.exists(path):
                raise SystemExit("missing build path: " + path)
            tar.add(path, arcname=entry)
    print("wrote build/ios/ios.tar", os.path.getsize("build/ios/ios.tar"), "bytes")


if __name__ == "__main__":
    main()
