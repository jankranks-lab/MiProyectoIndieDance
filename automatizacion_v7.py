"""Curvas de los Auto Filter (V7). No se conecta a Ableton: solo calcula y comprueba.

Compas 1 = beat 0. raw = valor 0-1 que usa Live (logaritmico en Hz): una linea recta en raw suena exponencial en Hz.
Un salto se escribe con dos puntos: uno 1/64 de beat antes (~7 ms, evita clics) y otro en el beat exacto.
"""
import math

ABIERTO = 20000
DECLICK = 1 / 64
raw = lambda hz: round(min(1.0, math.log(hz / 20) / math.log(1000)), 6)

# (compas, Hz) en linea recta; (compas, Hz antes, Hz despues) = salto
CURVAS = {
    'KICK 909': [(1, 200), (9, 481), (41, 481), (49, 2000, ABIERTO), (105, ABIERTO, 481), (113, 2000, ABIERTO)],
    'BASS ROLLING NATIVO': [(17, 300), (33, 481), (49, 1500, ABIERTO), (105, ABIERTO, 481), (113, 1500, ABIERTO), (145, ABIERTO), (161, 481)],
    'HATS 909': [(9, 3000), (25, ABIERTO)],
    'CLAP': [(17, 3000), (33, ABIERTO)],
    'TOP LOOP': [(25, 2000), (33, ABIERTO)],
    'PERC': [(25, 2000), (33, ABIERTO)],
    'SNARE ROLL': [(41, 1500), (49, 10000), (105, 10000, 1500), (113, 10000)],
    'ARP': [(33, 625), (47, 4000), (49, 4000, 1200), (89, 1200, 800), (97, 1200), (111, 5000), (113, 5000, 1200)],
    'LEAD CIRCO': [(57, 10000), (81, 10000, 1200), (105, 10000)],
    'VOX CORO': [(81, 1000), (97, 1940), (105, 3500), (129, 3500, 1940)],
    'VOX ROBOT': [(25, 2000), (33, ABIERTO), (89, ABIERTO, 1500), (97, ABIERTO)],
    'VOX RISA': [(47, ABIERTO), (85, ABIERTO, 3000), (87, ABIERTO)],
    'FX NOISE SYNTH': [(41, 1000), (49, ABIERTO), (97, ABIERTO, 500), (113, ABIERTO)],
    'FX RISERS': [(44.5, 2000), (48.5, 10000), (108.5, 10000, 2000), (112.5, 10000)],
}


def bloque(indices):
    """indices: {pista: (track_index, device_index, frequency_index, device_on_index)}"""
    L = []
    for pista, pts in CURVAS.items():
        t, d, f, o = indices[pista]
        P = []
        for c, *hz in pts:
            b = (c - 1) * 4
            if len(hz) == 2:
                P.append(dict(compas=c, beat=b - DECLICK, hz=hz[0], raw=raw(hz[0])))
            P.append(dict(compas=c, beat=b, hz=hz[-1], raw=raw(hz[-1])))
        base = dict(pista=pista, track_index=t, dispositivo='Auto Filter', device_index=d)
        L.append(dict(base, parametro='Frequency', parameter_index=f, puntos=P))
        L.append(dict(base, parametro='Device On', parameter_index=o, puntos=[dict(compas=1, beat=0, raw=1.0)]))
    for l in L:
        p = l['puntos']
        assert all(a['beat'] < b['beat'] for a, b in zip(p, p[1:])), l['pista']
        assert all(0 <= q['raw'] <= 1 and q['beat'] >= 0 for q in p)
    return dict(estado='CALCULADA, NO APLICADA EN LIVE', interpolacion='lineal en raw entre puntos',
                device_on='Siempre encendido: a 20 kHz el filtro es practicamente transparente; asi no hay clics de encendido.',
                pad_oscuro='El usuario ya dibujo su propia curva de Frequency en Live: no sobrescribir.', lineas=L)
