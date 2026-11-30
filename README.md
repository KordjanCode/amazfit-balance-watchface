# Ember Hybrid – tarcza dla Amazfit Balance

Hybrydowa tarcza Zepp OS (480×480): ażurowe wskazówki, czas cyfrowy z datą,
pogoda, kalorie i bateria. Czerń AMOLED z pomarańczowym akcentem, osobny
oszczędny widok dla ekranu zawsze włączonego (AOD).

![podgląd](preview.png)

## Instalacja na zegarku

1. W aplikacji Zepp włącz tryb deweloperski: **Profil → Ustawienia → O aplikacji**,
   stuknij 7 razy w logo Zepp.
2. W tym folderze zaloguj się kontem Zepp i wygeneruj kod QR:

   ```bash
   npx zeus login
   npx zeus preview
   ```

3. W aplikacji Zepp: **Profil → Amazfit Balance → Tryb deweloperski → Skanuj**
   i zeskanuj kod QR z terminala. Tarcza zainstaluje się na zegarku.

## Zmiany w wyglądzie

Wszystkie grafiki i pozycje elementów generuje jeden skrypt:

```bash
python3 tools/generate_assets.py
```

Kolory, rozmiary i układ ustawia się na górze `tools/generate_assets.py`.
Skrypt zapisuje grafiki do `assets/balance/images`, pozycje do
`watchface/layout.js` oraz podgląd do `preview.png` i `preview_aod.png`.
Po zmianach: `npx zeus build` (paczka trafia do `dist/`).

## Struktura

- `app.json` – konfiguracja i identyfikatory urządzenia Balance
- `watchface/index.js` – widżety tarczy
- `watchface/layout.js` – pozycje (plik generowany)
- `tools/fonts` – czcionka Barlow Semi Condensed (licencja SIL OFL, patrz `OFL.txt`)
