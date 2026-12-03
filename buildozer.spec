[app]
title = MikroTik Finder Pro
package.name = mikrotikfinder
package.domain = com.cyberpro
source.dir = .
source.include_exts = py,png,jpg,kv,atlas,db,txt,json
version = 1.0.${{ github.run_number }}
requirements = python3==3.10.11,kivy==2.3.0,aiohttp==3.8.6,beautifulsoup4==4.12.2,chardet==5.2.0,multidict==6.0.4,yarl==1.9.4,async-timeout==4.0.3,colorama,plyer,jnius==1.6.1,android,openssl,libffi
orientation = portrait
fullscreen = 0
android.permissions = INTERNET,ACCESS_NETWORK_STATE,ACCESS_WIFI_STATE,FOREGROUND_SERVICE,POST_NOTIFICATIONS,WAKE_LOCK
android.api = 33
android.minapi = 23
android.ndk = 25b
android.sdk = 33
android.accept_sdk_license = True
android.archs = arm64-v8a, armeabi-v7a
android.allow_backup = True
icon.filename = %(source.dir)s/icon.png
presplash.filename = %(source.dir)s/icon.png
android.release_artifact = apk
android.debug_artifact = apk
android.pause_on_start = False
android.wakelock = True
android.private_storage = True
