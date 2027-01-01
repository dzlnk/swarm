# Grafika GUI

- `sheets/` — 11 plików do wgrania w Roblox (Studio). Numery wpisz w `src/client/gui/Icons.luau` jako `"rbxassetid://..."`; nazwa pola = nazwa pliku. Bez nich GUI pokazuje emoji.
- `icons/` — pojedyncze ikony z Blendera; `src/icons_*.py` to ich kod, `src/iconkit.py` wspólny styl.
- Po zmianie ikony: `cd src && python3 iconkit.py icons_run.py up_speed`, potem `python3 pack.py` (zmienia arkusze i `IconMap.luau`, więc arkusz trzeba wgrać od nowa).
- Podgląd ekranów bez Studio: `tests/gui/shot.sh lobby,shop 1280x720,844x390` (sceny w `tests/gui/scenes`).
