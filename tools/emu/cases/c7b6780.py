"""0x7B6780 CVidBlitter::CVidBlitter(): no software routes, no locked
surfaces, and all six blit pointers at the DirectDraw routes -- decoded here to
which route each member got, since the addresses are each image's own."""
import gfx_model as gm

CASE = gm.case(0x7B6780, '??0CVidBlitter@@QAE@XZ', 'CVidBlitter::CVidBlitter', 'ptr')
SETS = {'dirty-memory': {}}
FLAGS = ('m_bSoftSrcKeyBltFast', 'm_bSoftBltFast', 'm_bSoftSrcKeyBlt', 'm_bSoftBlt',
         'm_bSoftMirrorBlt', 'field_E6')
ROUTES = ('m_pfnBltFast', 'm_pfnSrcKeyBltFast', 'm_pfnBltNoFX', 'm_pfnSrcKeyBltNoFX',
          'm_pfnBltFX', 'm_pfnSrcKeyBltFX')


def build(side, inp, pe, addrs, ctx):
    g = gm.Gfx(side, pe, addrs, ctx)
    b = g.blob(b'\xCC' * 0x180)
    m = g.start(this=b)
    m.at_end.append(lambda: ['the raw stores are compared decoded', bool(m.writes.clear())])
    at = lambda n: b + g.off('CVidBlitter', n)
    name = {g.a('dxblt'): 'DxBlt', g.a('dxfast'): 'DxBltFast'}

    def decode():
        out = {n: g.read(at(n), 'B')[0] for n in FLAGS}
        out.update({n: g.read(at(n), 'I')[0] for n in ('m_pSrcSurface', 'm_pDestSurface')})
        out.update({n: name.get(g.follow(g.read(at(n), 'I')[0])) for n in ROUTES})
        return ['members', sorted(out.items())]
    m.at_end.append(decode)
    return m
