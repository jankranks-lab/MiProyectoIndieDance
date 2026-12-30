"""Calcula las curvas de automatizacion del V4 (exponenciales, sin saltos). No se conecta a Ableton.

Tiempos en beats (127 BPM). Los valores "raw" son los 0-1 que usa Live en el snapshot.
"""
import math

BPM = 127.0
DECLICK = 1 / 64  # beats: rampa final de ~7 ms en vez de un salto vertical


def filtro_raw(hz): return math.log(hz / 20) / math.log(1000)       # Auto Filter
def filtro_hz(x): return 20 * 1000 ** x
def eq_raw(hz): return math.log(hz / 10) / math.log(2200)           # EQ Eight
def eq_hz(x): return 10 * 2200 ** x
def envio_db(x): return round(40 * (x - 1), 1) if x >= .4 else None  # valida desde -24 dB


def frecuencia(a, b, f0, f1, raw):
    """Exponencial en Hz: misma proporcion en cada beat."""
    n = round(b - a)
    return [(a + i, raw(f0 * (f1 / f0) ** (i / n))) for i in range(n + 1)]


def envio(a, b, x0, x1, k=3.0):
    """Exponencial normalizada: arranca suave y acelera hacia el final."""
    n = round(b - a)
    return [(a + i, x0 + (x1 - x0) * (math.exp(k * i / n) - 1) / (math.exp(k) - 1)) for i in range(n + 1)]


def volver(puntos, fin, base):
    """Mantiene el pico hasta justo antes de 'fin' y vuelve a la base en 'fin' exacto."""
    p = [q for q in puntos if q[0] < fin]
    return p + [(fin - DECLICK, puntos[-1][1]), (fin, base)]


def lineas():
    hp = lambda a, b, fin: volver(frecuencia(a, b, 28, 110, eq_raw), fin, eq_raw(28))
    pad = filtro_raw(5180)
    dip = lambda a, fin: [(a - 4, pad)] + frecuencia(a, fin, 1500, 5180, filtro_raw)
    L = []

    def add(pista, i, disp, di, par, pi, unidad, base, puntos, nota):
        L.append(dict(pista=pista, track_index=i, dispositivo=disp, device_index=di, parametro=par, parameter_index=pi,
                      unidad=unidad, base_raw=round(base, 4), nota=nota,
                      puntos=[dict(beat=round(b, 4), raw=round(v, 4), valor=(round(filtro_hz(v)) if unidad == 'Hz AutoFilter' else
                              round(eq_hz(v)) if unidad == 'Hz EQ' else envio_db(v))) for b, v in puntos]))

    add('KICK 909', 0, 'Auto Filter', 3, 'Frequency', 1, 'Hz AutoFilter', filtro_raw(481), frecuencia(0, 32, 200, 481, filtro_raw),
        'Entrada de la intro. Usa el pasa-bajos del usuario, que ya esta encendido ahi.')
    add('KICK 909', 0, 'EQ Eight', 1, '1 Frequency A', 6, 'Hz EQ', eq_raw(28), hp(120, 128, 128) + hp(176, 184, 192) + hp(432, 440, 448),
        'Limpia graves. En 184-192 y 440-448 el kick no suena, por eso la subida es en los 8 beats anteriores.')
    add('CLAP', 1, 'Mixer', None, 'Send B', None, 'dB', .4, volver(envio(120, 128, .4, .65), 128, .4) + volver(envio(176, 184, .4, .65), 192, .4),
        'El clap no suena en 184-192 ni en 416-448: la cola nace de sus golpes en 176-183.')
    add('CLAP', 1, 'Mixer', None, 'Send C', None, 'dB', 0, volver(envio(120, 128, 0, .55), 128, 0) + volver(envio(176, 184, 0, .55), 192, 0), '')
    add('PERC', 4, 'Mixer', None, 'Send B', None, 'dB', 0, volver(envio(120, 128, 0, .55), 128, 0), 'PERC no suena en 160-192 ni en 384-448.')
    add('PERC', 4, 'Mixer', None, 'Send C', None, 'dB', 0, volver(envio(120, 128, 0, .5), 128, 0), '')
    add('SNARE ROLL', 5, 'Mixer', None, 'Send B', None, 'dB', .5, volver(envio(184, 192, .5, .75), 192, .5) + volver(envio(440, 448, .5, .75), 448, .5),
        'Sustituye a CLAP y PERC en los huecos previos a los Drops: es la pista que suena ahi.')
    add('SNARE ROLL', 5, 'Mixer', None, 'Send C', None, 'dB', 0, volver(envio(184, 192, 0, .5), 192, 0) + volver(envio(440, 448, 0, .5), 448, 0), '')
    add('PAD OSCURO', 10, 'Auto Filter', 2, 'Frequency', 1, 'Hz AutoFilter', pad, dip(176, 192) + dip(432, 448),
        'Cierra suave en 4 beats y abre en 16 hasta su base. En 112-128 ya abre la rampa original del usuario: no se toca.')
    return L


def comprobar(L):
    for l in L:
        p = l['puntos']
        assert all(a['beat'] < b['beat'] for a, b in zip(p, p[1:])), l['pista']
        assert all(0 <= q['raw'] <= 1 for q in p)
    return len(L), sum(len(l['puntos']) for l in L)


if __name__ == '__main__':
    L = lineas()
    print('lineas, puntos:', comprobar(L), '| declick', round(DECLICK * 60000 / BPM, 1), 'ms')
    for l in L:
        print(f"\n{l['pista']} > {l['dispositivo']} > {l['parametro']} ({l['unidad']})")
        print('  ' + ' '.join(f"{q['beat']:g}:{q['valor'] if q['valor'] is not None else q['raw']}" for q in l['puntos']))
