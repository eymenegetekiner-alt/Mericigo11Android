[app]
title = Mericigo 11
package.name = mericigo11
package.domain = org.mericigo
source.dir = .
source.include_exts = py,png
source.exclude_dirs = __pycache__,__badges__,.github,bin,.buildozer
source.exclude_patterns = data.dll,data.dll.tmp,mericigo_error.log
version = 1.0
requirements = python3==3.10.12,hostpython3==3.10.12,pygame,pyjnius
orientation = landscape
fullscreen = 1
icon.filename = %(source.dir)s/icon.png
presplash.filename = %(source.dir)s/presplash.png
presplash.color = #000000
android.permissions = INTERNET
android.api = 33
android.minapi = 24
android.build_tools_version = 34.0.0
android.archs = arm64-v8a
android.accept_sdk_license = True
p4a.bootstrap = sdl2

[buildozer]
log_level = 2
warn_on_root = 0
