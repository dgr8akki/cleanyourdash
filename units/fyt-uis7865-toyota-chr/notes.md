# FYT UIS7865 in a Toyota C-HR

The maintainer's own unit, and the first in the library.

## The unit

| Field | Value |
|---|---|
| Family | FYT |
| Chip | Unisoc UIS7865, eight cores |
| Reported memory | 8 GB, with 128 GB storage |
| Android | 14 (SDK 34), build UP1A.231005.007 |
| MCU | NOR_53_L6319_G23P48F64_3G_E60_V:1.0_FYT, dated 2025.08.27 |
| Screen | 1280 x 720 |
| Phone projection | CarPlay through the unit's Car Link 2.0 app |
| Daily use | Mostly CarPlay |

"Reported memory" is what the unit's About page says; some units report more than they
have.

## Apps on the home screen

App Store, AUX, Bluetooth, Calculator, Car Link 2.0, CarbitLink, Chrome, Control
(steering wheel keys), Equalizer, FileManager, Gallery, Google, Radio, Music, Video Player,
Phone, Settings, Wallpaper, Play Store and Maps.

The package names behind the vendor apps are not known from the home screen. They are
found with `python3 tools/dash.py inventory` and `dumpsys package` during a session.

## Status

No packages are listed yet, and no car checks are recorded yet. The list will be filled
through [the unit list workflow](../../docs/workflows/unit-list.md) after a session in the
car.
