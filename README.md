# iVelo Apps – Website

Statische Seite für [ivelo.app](https://ivelo.app) (GitHub Pages): Übersicht der Apps, Downloads und rechtliche Seiten.

Keine Cookies, kein Tracking, keine externen Dateien. Schrift: Manrope (SIL Open Font License, siehe `assets/fonts/OFL.txt`).

Screenshots (`assets/shots/`, WebP, 600 px breit): Timaro aus dem Branch `screenshots` von `time-clock` (App-Store-Workflow), Tresorio aus `store/app-store` in `tresorio-app`. Die Animationen beim Scrollen stecken in `assets/site.js`; bei „Bewegung reduzieren“ und ohne JavaScript bleibt alles statisch sichtbar.

Nach jeder Änderung an `assets/style.css` oder `assets/site.js` die Versionsnummer `?v=…` in allen Seiten erneuern, sonst zeigen Browser bis zu 10 Minuten lang das alte Design zur neuen Seite:
`V=$(cat assets/style.css assets/site.js | sha1sum | cut -c1-8); grep -rl 'assets/s' --include=*.html . | xargs sed -i -E "s#(/assets/(style\.css|site\.js))(\?v=[0-9a-f]+)?\"#\1?v=$V\"#g"`

Logo und Markenzeichen in allen Formaten: `brand/` (siehe `brand/README.md`).

## Tresorio-Dokumentation (PDF)

`tresorio/dokumentation/` enthält die Nutzer-Dokumentation von Tresorio auf Deutsch und Italienisch,
verlinkt unten auf `/tresorio/` und `/it/tresorio/`. Erzeugt mit `tools/tresorio-doku/build.py`
(Grundlage: `docs/build_documentation.py` in tresorio-app, ohne die internen Kapitel zu Technik,
Servern und Release):

    python3 tools/tresorio-doku/build.py --app ../tresorio-app

## Timaro-Dokumentation (PDF)

`timaro/dokumentation/` enthält die Dokumentation von Timaro auf Deutsch und Italienisch, verlinkt unten auf
`/timaro/` und `/it/timaro/`. Erzeugt mit `tools/timaro-doku/build.py` (Inhalt nach dem Repository
time-clock; bei einer neuen Version `VERSION`, `STAND` und die betroffenen Abschnitte anpassen):

    python3 tools/timaro-doku/build.py
