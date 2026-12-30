"""Reconstruye la sesion de respaldo_ableton_v3_original.json (o del archivo indicado con --archivo NOMBRE.json) en un set NUEVO de Ableton Live 12 (via AbletonMCP, puerto 9877).

  python restaurar_sesion.py --simular     prueba completa sin conectarse a Ableton
  python restaurar_sesion.py --ejecutar    crea pistas, dispositivos, notas y arreglo en el set abierto

Se niega a trabajar si el set abierto ya contiene clips. Nunca borra nada.
"""
import json, os, socket, sys, urllib.parse

AQUI = os.path.dirname(os.path.abspath(__file__))
FX = 'query:AudioFx#'
USUARIO = 'query:UserLibrary#Presets:Instruments:'
EFECTOS = {'Eq8': 'EQ Eight', 'Saturator': 'Saturator', 'AutoFilter2': 'Auto Filter', 'StereoGain': 'Utility',
           'Compressor2': 'Compressor', 'Erosion2': 'Erosion', 'Chorus2': 'Chorus-Ensemble', 'Delay': 'Delay', 'DrumBuss': 'Drum Buss'}
# FileId depende de la base de datos de ESTE PC: si uno falla, el script lo avisa y sigue.
INSTRUMENTOS = {'Kick 909 1': 'query:Samples#FileId_1705', 'Clap 909 Reviv': 'query:Samples#FileId_2689',
                'Clap Machine 1': 'query:Samples#FileId_2740', 'Vocal Choir Pure C4': 'query:Samples#FileId_43086',
                'Vocal Robot': 'query:Samples#FileId_348', '909 Core Kit': 'query:Drums#FileId_5620',
                'Percussion Core Kit': 'query:Drums#FileId_5633', 'Analog': 'query:Synths#Analog', 'Operator': 'query:Synths#Operator',
                'Brunello Bass Rolling': USUARIO + 'Operator:Brunello%20Bass%20Rolling.adv',
                'Brunello Bass Mid': USUARIO + 'Drift:Brunello%20Bass%20Mid.adv',
                'Brunello Lead Circo': USUARIO + 'Drift:Brunello%20Lead%20Circo.adv',
                'Brunello Arp v2': USUARIO + 'Wavetable:Brunello%20Arp%20v2.adv',
                'Brunello Pad Oscuro v2': USUARIO + 'Wavetable:Brunello%20Pad%20Oscuro%20v2.adv'}
CAMPOS = ('pitch', 'start_time', 'duration', 'velocity', 'mute', 'probability', 'velocity_deviation', 'release_velocity')


class Live:
    def __init__(self):
        self.k = socket.create_connection(('127.0.0.1', 9877), 5)
        self.k.settimeout(90)

    def __call__(self, tipo, **p):
        self.k.sendall(json.dumps({'type': tipo, 'params': p}).encode())
        b = b''
        while True:
            d = self.k.recv(65536)
            if not d:
                raise RuntimeError('conexion cerrada')
            b += d
            try:
                r = json.loads(b.decode())
                break
            except (ValueError, UnicodeDecodeError):
                continue
        if r.get('status') != 'success':
            raise RuntimeError(f"{tipo}: {r.get('message')}")
        return r['result']


class Simulado:
    """Set vacio en memoria con las mismas respuestas que usa este script."""
    def __init__(self, copia):
        self.t = [dict(name=f'{i + 1}-Plantilla', midi=i < 2, dev=[], ses={}, arr=[]) for i in range(4)]
        self.modelo = {}
        for t in copia['tracks']:
            for d in t['devices']:
                self.modelo.setdefault(d['name'], d)
                self.modelo.setdefault(EFECTOS.get(d['class_name'], ''), d)
        self.cues, self.escrituras, self.slots = [], 0, 8

    def __call__(self, tipo, **p):
        t = self.t[p['track_index']] if isinstance(p.get('track_index'), int) and p['track_index'] < len(self.t) else None
        if tipo == 'get_transport': return dict(is_playing=False)
        if tipo in ('create_midi_track', 'create_audio_track'):
            self.t.insert(p['index'], dict(name='', midi='midi' in tipo, dev=[], ses={}, arr=[]))
        elif tipo == 'set_track_name': t['name'] = p['name']
        elif tipo == 'load_instrument_or_effect':
            n = urllib.parse.unquote(p['uri'].split('#')[-1].split(':')[-1]).replace('.adv', '')
            n = {v: k for k, v in INSTRUMENTOS.items()}.get(p['uri'], n)
            m = json.loads(json.dumps(self.modelo[n]))
            for q in m['parameters']: q['value'] = q['min']
            t['dev'].append(m)
        elif tipo == 'set_device_parameter':
            q = t['dev'][p['device_index']]['parameters'][p['parameter_index']]
            assert q['min'] - 1e-6 <= p['value'] <= q['max'] + 1e-6
            q['value'] = p['value']; self.escrituras += 1
        elif tipo == 'create_clip':
            assert t['midi'] and p['clip_index'] < self.slots and p['clip_index'] not in t['ses']
            t['ses'][p['clip_index']] = dict(name='', length=p['length'], notes=[])
        elif tipo == 'create_audio_clip':
            assert not t['midi'] and p['clip_index'] not in t['ses']
            t['ses'][p['clip_index']] = dict(name=os.path.basename(p['path']), length=None, notes=[])
        elif tipo == 'add_notes_to_clip': t['ses'][p['clip_index']]['notes'] = p['notes']
        elif tipo == 'set_clip_name': t['ses'][p['clip_index']]['name'] = p['name']
        elif tipo == 'duplicate_session_clip_to_arrangement':
            t['arr'].append(dict(t['ses'][p['clip_index']], start_time=p['destination_time']))
        elif tipo == 'edit_structure': self.slots += 1
        elif tipo == 'create_locator': self.cues.append(p['name'])
        elif tipo == 'get_mixer_state': return dict(target_id='x', sends=[{}] * 4)
        elif tipo == 'get_session_snapshot':
            return dict(tracks=[dict(index=i, name=x['name'], devices=x['dev'], arrangement_clips=x['arr'],
                        clip_slots=[dict(has_clip=j in x['ses'], clip=x['ses'].get(j)) for j in range(self.slots)])
                        for i, x in enumerate(self.t)], return_tracks=[{}] * 4, cue_points=self.cues)
        return {}


def notas(c):
    return sorted((n['pitch'], round(n['start_time'], 3), round(n['duration'], 3), round(n['velocity'])) for n in c.get('notes') or [])


def clave(c):
    return c['name'], round(c['length'], 3), c.get('file_path'), tuple(notas(c))


def restaurar(L, O):
    S, avisos = O['snapshot'], []

    def intenta(que, f):
        try:
            return f()
        except Exception as e:
            avisos.append(f'{que}: {str(e)[:160]}')

    if L('get_transport').get('is_playing'):
        sys.exit('Para la reproduccion antes de restaurar.')
    ahora = L('get_session_snapshot', include_notes=False, include_params=False)
    if any(t.get('arrangement_clips') or any(s.get('has_clip') for s in t.get('clip_slots', [])) for t in ahora['tracks']):
        sys.exit('El set abierto ya tiene clips. Abre un set NUEVO (Ctrl+N) y repite. No he tocado nada.')

    print('1/6 tempo y pistas')
    L('set_tempo', tempo=O['transporte']['tempo'])
    intenta('tonalidad', lambda: L('set_song_settings', root_note=O['transporte']['root_note'], scale_mode=O['transporte']['scale_mode']))
    for t in S['tracks']:
        L('create_midi_track' if t['is_midi_track'] else 'create_audio_track', index=t['index'])
        L('set_track_name', track_index=t['index'], name=t['name'])

    print('2/6 dispositivos')
    for t in S['tracks']:
        for d in t['devices']:
            if d['class_name'] == 'PluginDevice':
                avisos.append(f"A MANO: cargar {d['name']} en {t['name']} (los plugins externos no se restauran)")
                continue
            uri = INSTRUMENTOS.get(d['name']) or (FX + urllib.parse.quote(EFECTOS[d['class_name']]) if d['class_name'] in EFECTOS else None)
            if uri is None:
                avisos.append(f"A MANO: {d['name']} en {t['name']}")
            else:
                intenta(f"cargar {d['name']} en {t['name']}", lambda: L('load_instrument_or_effect', track_index=t['index'], uri=uri))

    print('3/6 parametros')
    ahora = L('get_session_snapshot', include_notes=False, include_params=True)
    for t in S['tracks']:
        usados = set()
        for d in t['devices']:
            if d['class_name'] == 'PluginDevice':
                continue
            cadena = ahora['tracks'][t['index']]['devices']
            pos = next((k for k, y in enumerate(cadena) if y['class_name'] == d['class_name'] and k not in usados), None)
            if pos is None:
                avisos.append(f"{t['name']}: falta {d['name']}, sin parametros")
                continue
            x = cadena[pos]
            usados.add(pos)
            for p, q in zip(d['parameters'], x['parameters']):
                if p['name'] == q['name'] and p.get('is_enabled', True) and abs(p['value'] - q['value']) > 1e-5:
                    intenta(f"{t['name']}/{d['name']}/{p['name']}",
                            lambda: L('set_device_parameter', track_index=t['index'], device_index=pos, parameter_index=p['index'], value=p['value']))

    print('4/6 clips, notas y arreglo')
    def unicos(t):
        return len({clave(s['clip']) for s in t['clip_slots'] if s['has_clip']} | {clave(c) for c in t['arrangement_clips']})
    hay = len(ahora['tracks'][0]['clip_slots'])
    faltan = max(0, max(sum(s['has_clip'] for s in t['clip_slots']) + unicos(t) - len({clave(s['clip']) for s in t['clip_slots'] if s['has_clip']}) for t in S['tracks']) - hay)
    for _ in range(faltan):
        L('edit_structure', action='create_scene')
    slots = hay + faltan
    for t in S['tracks']:
        i, hueco = t['index'], {}
        sesion = [(s['index'], s['clip']) for s in t['clip_slots'] if s['has_clip']]
        libres = [j for j in range(slots) if j not in {k for k, _ in sesion}]
        todos = list(sesion)
        vistos = {clave(c) for _, c in sesion}
        for c in t['arrangement_clips']:
            if clave(c) not in vistos:
                vistos.add(clave(c))
                todos.append((libres.pop(0), c))
        for j, c in todos:
            if c['is_midi_clip']:
                L('create_clip', track_index=i, clip_index=j, length=c['length'])
                if c.get('notes'):
                    L('add_notes_to_clip', track_index=i, clip_index=j, notes=[{k: n[k] for k in CAMPOS if k in n} for n in c['notes']])
            else:
                L('create_audio_clip', track_index=i, clip_index=j, path=c['file_path'])
            L('set_clip_name', track_index=i, clip_index=j, name=c['name'])
            hueco.setdefault(clave(c), j)
        for c in sorted(t['arrangement_clips'], key=lambda c: c['start_time']):
            L('duplicate_session_clip_to_arrangement', track_index=i, clip_index=hueco[clave(c)], destination_time=c['start_time'])

    print('5/6 mezcla y locators')
    for t in S['tracks']:
        m = L('get_mixer_state', track_index=t['index'], track_type='track')
        n = len(m['sends'])
        intenta('mezcla ' + t['name'], lambda: L('set_track_mixer', track_index=t['index'], track_type='track', target_id=m['target_id'],
                volume=t['volume'], panning=t['panning'], mute=t['mute'], sends={str(s['index']): s['value'] for s in t['sends'] if s['index'] < n}))
    m = L('get_mixer_state', track_index=0, track_type='master')
    intenta('master', lambda: L('set_track_mixer', track_index=0, track_type='master', target_id=m['target_id'], volume=S['master_track']['volume']))
    for c in S['cue_points']:
        intenta('locator ' + c['name'], lambda: L('create_locator', name=c['name'], time=c['time']))

    print('6/6 comprobacion')
    fin, mal, total = L('get_session_snapshot', include_notes=True, include_params=False), 0, 0
    for t in S['tracks']:
        orden = lambda x: sorted((round(c['start_time'], 2), notas(c)) for c in x['arrangement_clips'])
        total += sum(len(notas(c)) for c in fin['tracks'][t['index']]['arrangement_clips'])
        if orden(t) != orden(fin['tracks'][t['index']]):
            mal += 1
            avisos.append('El arreglo no coincide en ' + t['name'])
    if len(fin['return_tracks']) < len(S['return_tracks']):
        avisos.append('A MANO: faltan retornos; deben ser ' + ', '.join(r['name'] for r in S['return_tracks']))
    print(f"Pistas con arreglo distinto: {mal}. Notas en el arreglo: {total}.")
    print('Avisos:')
    for a in avisos or ['ninguno']:
        print('  -', a)
    return mal


if __name__ == '__main__':
    archivo = sys.argv[sys.argv.index('--archivo') + 1] if '--archivo' in sys.argv else 'respaldo_ableton_v3_original.json'
    print('Respaldo:', archivo)
    with open(os.path.join(AQUI, archivo), encoding='utf8') as f:
        O = json.load(f)
    if '--simular' in sys.argv:
        L = Simulado(O['snapshot'])
    elif '--ejecutar' in sys.argv:
        L = Live()
    else:
        sys.exit(__doc__)
    sys.exit(1 if restaurar(L, O) else 0)
