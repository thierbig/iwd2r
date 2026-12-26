"""0x7BE210 CVidInf::DestroySurfaces3d(pNextVidMode): unless the next mode is
this kind too, drops the font, textures 2, 6 and 7, every numbered texture and
the ones queued for deletion."""
import gfx_model as gm

STUBS = {'Unload': (0x7A0880, '?Unload@CVidFont@@QAEXXZ', 'thiscall', 0),
         'Queued': (0x7BEDE0, '?DeleteDisposableTextures@CVidMode@@QAEXXZ', 'thiscall', 0)}
CASE = gm.case(0x7BE210, '?DestroySurfaces3d@CVidInf@@UAEHPAVCVidMode@@@Z', 'CVidInf::DestroySurfaces3d', 'u32', STUBS, gl=True)
SETS = {'last': dict(next=None, n=3), 'none': dict(next=None, n=0), 'same-kind': dict(next=0, n=3), 'other-kind': dict(next=1, n=9)}


def build(side, inp, pe, addrs, ctx):
    g = gm.Gfx(side, pe, addrs, ctx, is3d=1, stubs=STUBS, gl=True)
    font = gm.MODE + g.off('CVidInf', 'field_178')
    g.on('Unload', lambda this: (0, [this == font]))
    g.on('Queued', lambda this: (0, [this == gm.MODE]))
    nxt, vt = g.blob(b'', 0x10), g.blob(b'', 0x100)
    m = g.start([0 if inp['next'] is None else nxt], this=gm.MODE)
    g.write(nxt, 'I', vt)
    g.write(vt + 0xE0, 'I', g._model('GetType', 'thiscall', 0, lambda this: (inp['next'], [this == nxt])))
    g.write(gm.MODE + g.off('CVidInf', 'm_nVRamSurfaces'), 'I', inp['n'])
    return m
