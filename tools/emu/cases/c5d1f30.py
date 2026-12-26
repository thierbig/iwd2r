"""0x5D1F30 CInfinity::AIUpdate(): the message screen's end, the fade, and the
lightning: when the next thunder comes, its colour, sound and volume, and
whether it strikes somebody (rand() % 100 <= the strike chance, 0x5D22CE).
rand() is planted, so the order and the divisors of its uses are compared."""
import struct

import gfx_model as gm

STUBS = {'Tick': (('iat', 0x847300), '?GetTickCount@@YAIXZ', ('stdcall', 'cdecl'), 0),
         'rand': (0x7E8160, '?iwd2r_rand@@YAHXZ', 'cdecl', 0),
         'Cancel': (0x77E370, '?CancelRequest@CRes@@QAEHXZ', 'thiscall', 0),
         'Request': (0x77E610, '?Request@CRes@@QAEHXZ', 'thiscall', 0),
         'Listen': (0x474F00, '?SetListenPosition@CGameArea@@QAEXXZ', 'thiscall', 0),
         'Strike': (0x4774B0, '?OnLightningStrike@CGameArea@@QAEXXZ', 'thiscall', 0),
         # the sound: both sides have SetResRef inline, down to the resource
         # lookup -- the callee each side calls is CDimm::GetResObject
         # (src/CDimm.cpp:1735 "// 0x786DF0"); ours' out-of-line
         # CResHelper<CResWave,4>::SetResRef is never reached from here
         'Thunder': (0x786DF0, '?GetResObject@CDimm@@QAEPAVCRes@@ABVCResRef@@GH@Z', 'thiscall', 3),
         'SetChannel': (0x7AA4B0, '?SetChannel@CSound@@QAEHHI@Z', 'thiscall', 2),
         'SetVolume': (0x7AA730, '?SetVolume@CSound@@QAEHH@Z', 'thiscall', 1),
         'GetVolume': (0x7A9AD0, '?GetVolume@CSound@@QAEHXZ', 'thiscall', 0),
         'Play': (0x7A9B10, '?Play@CSound@@QAEHH@Z', 'thiscall', 1)}
CASE = gm.case(0x5D1F30, '?AIUpdate@CInfinity@@QAEXXZ', 'CInfinity::AIUpdate', 'void', STUBS,
               data={'gbal': (0x8CF6DC, '?g_pBaldurChitin@@3PAVCBaldurChitin@@A'),
                     'refs': (0x8E7970, '?THUNDERRESREFS@CInfinity@@2QBVCResRef@@B')})
_B = dict(tick=1000, m_bRenderMessage=0, m_nMessageEndTime=0xFFFFFFFF, field_286=0, screen=1, m_nScrollDelay=0,
          m_updateListenPosition=0, active=1, nThunderLength=0, nRenderLightningTimer=-1, bRenderCallLightning=0,
          nTimeToNextThunder=50, nCurrentLightningFrequency=0, m_bStartLightning=0, m_bStopLightning=0, nNextRainLevel=8,
          m_lightningStrikeProb=1, session=0, host=0, weather=1, volume=90, rand=(1234, 4, 7, 0, 9), fade=(0, 20))
SETS = {'idle': {}, 'paused': dict(active=0, m_bStartLightning=1),
        'message-ends': dict(m_bRenderMessage=1, m_nMessageEndTime=999, field_286=2),
        'message-ends-no-picture': dict(m_bRenderMessage=1, m_nMessageEndTime=999, field_286=1, screen=0),
        'message-now': dict(m_bRenderMessage=1, m_nMessageEndTime=1000, field_286=2),
        'message-forever': dict(m_bRenderMessage=1, field_286=2), 'scroll': dict(m_nScrollDelay=3, m_updateListenPosition=1),
        'fade-out': dict(fade=(1, 7)), 'fade-out-end': dict(fade=(1, 0)), 'fade-in': dict(fade=(0, 7)),
        'thunder-goes-on': dict(nThunderLength=2), 'thunder-ends': dict(nThunderLength=1),
        'called-ends': dict(nRenderLightningTimer=1, bRenderCallLightning=1), 'called-zero': dict(nRenderLightningTimer=0, bRenderCallLightning=1),
        'called-goes-on': dict(nRenderLightningTimer=9, bRenderCallLightning=1), 'thunder-now': dict(nTimeToNextThunder=1),
        'thunder-now-zero': dict(nTimeToNextThunder=0), 'start-and-stop': dict(m_bStartLightning=1, m_bStopLightning=1)}
SETS.update({f'frequency-{f}': dict(nTimeToNextThunder=-1, nCurrentLightningFrequency=f) for f in (0, 64, 128, 192, 65)})
SETS.update({f'rain-{r}': dict(m_bStartLightning=1, nNextRainLevel=r) for r in (0, 2, 4, 8, 12, 13)})
SETS.update({f'strike-{p}-{r}': dict(m_bStartLightning=1, m_lightningStrikeProb=p, rand=(1234, 5, 7, r, 9))
             for p in (0, 1, 50) for r in (0, 1, 2, 50, 51)})
SETS.update({f'session{s}-host{h}': dict(m_bStartLightning=1, session=s, host=h) for s in (0, 1) for h in (0, 1, 2)})
SETS.update({'no-weather': dict(m_bStartLightning=1, weather=0), 'quiet': dict(m_bStartLightning=1, volume=85)})
SETS = {k: dict(_B, **v) for k, v in SETS.items()}
FIELDS = {'m_bRenderMessage': 'B', 'm_nMessageEndTime': 'I', 'field_286': 'H', 'm_nScrollDelay': 'B', 'm_lightningStrikeProb': 'B'}


def build(side, inp, pe, addrs, ctx):
    g = gm.Gfx(side, pe, addrs, ctx, stubs=STUBS)
    g.fade = inp['fade'][1]
    off = lambda n: g.off('CInfinity', n)
    this, game, area, res, screen = g.blob(b'', 0x300), g.blob(b'', 0x4800), g.blob(b'area'), g.blob(b'', 0x80), g.blob(b'', 0x80)
    for n in _B:
        if n.startswith(('m_', 'n', 'b', 'field')):
            f = FIELDS.get(n, 'i')
            g.poke(this + off(n), f, inp[n])
    g.poke(this + off('m_pArea'), 'I', area)
    g.poke(this + off('m_rgbTimeOfDayRainColor'), 'I', 0x112233)
    g.poke(this + off('m_vbMessageScreen') + g.off('CVidBitmap', 'pRes'), 'I', screen if inp['screen'] else 0)
    g.poke(game + g.off('CInfGame', 'm_worldTime') + 4, 'B', inp['active'])
    g.poke(game + g.off('CInfGame', 'm_cOptions') + g.off('CGameOptions', 'm_bWeatherEnabled'), 'I', inp['weather'])
    sound, rolls = this + off('sndThunder'), list(inp['rand'])
    g.on('Tick', lambda: (inp['tick'], None))
    g.on('rand', lambda: (rolls.pop(0), None))
    g.on('Cancel', lambda t: (0, [t == screen]))
    g.on('Request', lambda t: (1, None))
    g.on('Listen', lambda t: (0, [t == area]))
    g.on('Strike', lambda t: (0, [t == area]))
    g.on('Thunder', lambda t, ref, *_: (res, [bytes(g.read(ref, '8B')).hex()]))
    g.on('SetChannel', lambda t, c, a: (1, [t == sound, c, a]))
    g.on('SetVolume', lambda t, v: (1, [t == sound, v]))
    g.on('GetVolume', lambda t: (inp['volume'], [t == sound]))
    g.on('Play', lambda t, r: (1, [t == sound, r]))
    m = g.start([], this=this)
    g.write(g.a('gbal'), 'I', gm.CHITIN)
    g.write(gm.CHITIN + g.off('CBaldurChitin', 'm_pObjectGame'), 'I', game)
    net = gm.CHITIN + g.off('CChitin', 'cNetwork')
    for n, x, v in (('m_bConnectionEstablished', 0x1032, inp['session']), ('m_bIsHost', 0x1033, inp['host'])):
        g.write(gm.CHITIN + x if side == 'orig' else net + g.off('CNetwork', n), 'B', v)
    g.write(gm.MODE + 0x48, 'B', inp['fade'][0])
    g.write(g.a('refs'), '24s', b'THUND01\0THUND02\0THUND03\0')
    if side == 'orig':
        for n, at, k, r in (('RefIsNot', 0x78AB40, 1, 0), ('RefIs', 0x78ABB0, 1, 0)):
            g._model(n, 'thiscall', k, lambda *_, r=r: r, at=at, rec=False)
        # the exe reaches the resref copy out of line (AIUpdate 0x5d21fe push ebp
        # / 0x5d21ff lea ecx,[esp+0x14] / 0x5d2204 mov ecx,edi / 0x5d2206 call
        # 0x78AC30) while ours inlines it from SetResRef (src/CRes.h); 0x78AC30
        # is a two-destination mirror-set — mov eax,[esp+8] (=src) copies the
        # 8 bytes into BOTH [esp+4] (the caller's stack temp, an output written
        # by the callee) and ecx (this = &sound.cResRef) — so the model reads
        # the pushed src and writes both pointers, recording the same copy ours
        # records
        def _refset(*a):
            t, tmp, src = a[0], a[1], a[2]
            d = bytes(g.read(src, '8B'))
            v = struct.unpack('<2I', d)
            g.write(t, '2I', *v)
            g.write(tmp, '2I', *v)
            for x in v[::-1]:  # ours stores +4 first
                g.m.writes.append(('heap', gm.SCRATCH - gm.HEAP, 4, x))
            return 0
        g._model('RefSet', 'thiscall', 2, _refset, at=0x78AC30, rec=False)
    lo = sound - gm.HEAP                        # the sound's resource members
    m.heap_map = lambda o: gm.SCRATCH - gm.HEAP if lo <= o < lo + 0x64 else o
    return m
