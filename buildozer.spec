
[app]

title = BandhkamSite
package.name = bandhkamsite
package.domain = com.saurabh

source.dir = .

source.include_exts = py,kv,png,jpg,jpeg,atlas,ttf,otf,json,txt,csv

version = 1.0

requirements = python3,kivy

orientation = portrait
fullscreen = 0

android.permissions =

android.api = 35
android.minapi = 24

android.ndk = 28c
android.ndk_api = 24

android.sdk_path = /usr/local/lib/android/sdk
android.ndk_path = /usr/local/lib/android/sdk/ndk/28.2.13676358

android.archs = arm64-v8a

android.accept_sdk_license = True
android.skip_update = True

p4a.branch = master

[buildozer]

log_level = 2
warn_on_root = 0
