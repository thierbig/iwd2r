"""0x7A0A40 CVidFont::UnloadAllFonts(): empties the font registry, freeing the
textures and tables of every loaded font."""
import struct

import gfx_model as gm

STUBS = dict(gm.LOCK_STUBS, Dispose=(0x7BED50, '?AddDisposableTexture@CVidMode@@QAEXH@Z', 'thiscall', 1))
DATA = {'registry': (0x8FB980, '?REGISTRY@CVidFont@@2V?$CTypedPtrList@VCPtrList@@PAVCVidFontRegistryEntry@@@@A'),
        'used': (0x8FB974, '?byte_8FB974@CVidFont@@2PAEA')}
CASE = gm.case(0x7A0A40, '?UnloadAllFonts@CVidFont@@SAXXZ', 'CVidFont::UnloadAllFonts', 'void', STUBS, DATA,
               convention='cdecl')
F = [(1, 3, 797, 0, 1), (0, 1, 805, 0, 1), (1, 1, 788, 0b10101, 0), (1, 1, 885, 0, 1), (1, 1, 884, 128, 1)]
_B = dict(is3d=1, dbcs=0, fonts=F)
SETS = {'five': {}, 'one': dict(fonts=F[:1]), 'none': dict(fonts=[]), 'software': dict(is3d=0), 'double-byte': dict(dbcs=1)}
SETS = {k: dict(_B, **v) for k, v in SETS.items()}


def build(side, inp, pe, addrs, ctx):
    g = gm.Gfx(side, pe, addrs, ctx, is3d=inp['is3d'], stubs=STUBS)
    g.poke(gm.CHITIN + g.off('CChitin', 'field_1A0'), 'I', inp['dbcs'])
    names, nodes = {}, []
    for i, (loaded, refs, first, gone, arrays) in enumerate(inp['fonts']):
        e = g.blob(b'', 0x54)
        names[e] = 'entry%d' % i
        g.poke(e, '8sIi', b'FONT%d' % i, loaded, refs)
        g.poke(e + 0x10, '8i', *(-1 if gone >> t & 1 else first + t for t in range(8)))
        for at, what in ((0x4C, 'widths'), (0x50, 'coords')):
            if arrays:
                a = g.blob(b'x' * 32)
                names[a] = '%s%d' % (what, i)
                g.poke(e + at, 'I', a)
        nodes.append(e)
    where = g.list_at('registry', nodes, names)
    g.freed(names)
    g.on('Dispose', lambda this, t: (None, [this == gm.MODE, t]))
    m = g.start([], conv='cdecl')
    m.uc.mem_write(g.a('used'), b'\1' * 12)
    m.at_end.append(lambda: ['slots', list(g.read(g.a('used'), '12B'))])
    return m
