# Restaurar la sesión en Ableton Live 12

**Si Ableton sigue abierto cuando actives la licencia, no uses esto: guarda directamente con Ctrl+S.** Así lo conservas todo, incluido Serum. Esta restauración es el plan B.

## Versiones
- `respaldo_ableton_v3_original.json` (por defecto): 127 BPM, 18 pistas originales con ajustes de mezcla.
- `respaldo_ableton_v2.json`: 124 BPM, version Indie Dance con 21 pistas (descartada). Usa `--archivo`.
- `respaldo_ableton_indie_dance.json`: sesion anterior, 127 BPM. Anade `--archivo respaldo_ableton_indie_dance.json`.

## Pasos
1. Abre Ableton con un set **nuevo** (Ctrl+N) y comprueba que AbletonMCP está activo.
2. Prueba sin tocar nada: `python restaurar_sesion.py --simular`
3. Reconstruye: `python restaurar_sesion.py --ejecutar`
4. Lee los avisos finales y completa lo manual.
5. Borra las pistas vacías de la plantilla, que quedan al final.

En este PC, Python está en
`C:\Users\dell\AppData\Roaming\uv\python\cpython-3.15-windows-x86_64-none\python.exe`

También puedes pedirle a Claude: *"restaura la sesión desde MiProyectoIndieDance"*.

## Qué reconstruye
Tempo, todas las pistas, dispositivos nativos con sus valores, clips de Session, notas MIDI, arreglo, volúmenes, paneos, envíos y locators.

## Qué NO puede reconstruir
AbletonMCP no da acceso a estos datos:

- **Serum en LEAD CIRCO y PAD OSCURO.** El sonido de Serum no está en el JSON. Guárdalo desde el propio Serum: menú > *Save Preset*. Como alternativa nativa, en `presets/` están `Brunello Lead Circo.adv` y `Brunello Pad Oscuro v2.adv`.
- **Origen del sidechain.** Elige `KICK 909` en `Audio From` de cada Compressor con sidechain.
- **Pistas de retorno.** No se pueden crear por MCP. Son: A Echo + EQ Eight, B Reverb + EQ Eight, C Delay + EQ Eight, D Reverb. Sus valores están en `snapshot.return_tracks`. Créalas antes del paso 3 para que se restauren los envíos.
- **Curvas de automatización.** Lo leído está en `automatizacion_leida`. Las curvas propuestas están en `AUTOMATIZACION_mapa.md`.
- **Pads internos de los kits** (HATS, PERC): se carga el kit de fábrica. Los valores de cada pad están en el JSON, pero el script no los aplica.
- **Clips de audio:** se importan con el warp y la ganancia por defecto. Los originales están en el JSON.
- **Loopcloud** y el nombre de la escala.

Los audios no están copiados aquí: son de la Core Library de Live y siguen en tu disco.

## Presets
Los sintes nativos se cargan desde la User Library. Si faltan, copia los `.adv` de `presets/` a
`Documents\Ableton\User Library\Presets\Instruments\` (subcarpetas `Operator`, `Drift` y `Wavetable`).
