"""0x7A0880 CVidFont::Unload(): gives back one use of the font's registry
entry; the last one frees its textures, tables, slot flag and list node."""
import struct

import gfx_model as gm

STUBS = dict(gm.LOCK_STUBS, Dispose=(0x7BED50, '?AddDisposableTexture@CVidMode@@QAEXH@Z', 'thiscall', 1))
DATA = {'registry': (0x8FB980, '?REGISTRY@CVidFont@@2V?$CTypedPtrList@VCPtrList@@PAVCVidFontRegistryEntry@@@@A'),
        'used': (0x8FB974, '?byte_8FB974@CVidFont@@2PAEA')}
CASE = gm.case(0x7A0880, '?Unload@CVidFont@@QAEXXZ', 'CVidFont::Unload', 'void', STUBS, DATA)
# fonts: loaded, uses, first texture id, mask of missing textures, has tables
F = [(1, 1, 797, 0, 1), (1, 2, 789, 0, 1), (0, 1, 805, 0, 1), (1, 1, 788, 0b10101, 0), (1, 1, 885, 0, 1), (1, 1, 884, 128, 1)]
_B = dict(is3d=1, dbcs=0, fonts=F, at=0)
SETS = {'last-use': {}, 'still-used': dict(at=1), 'not-loaded': dict(at=2), 'low-ids': dict(at=3),
        'slot-12': dict(at=4), 'slot-11': dict(at=5), 'only-one': dict(fonts=F[:1]), 'not-listed': dict(at=99),
        'no-place': dict(at=-1), 'nothing-loaded': dict(fonts=[]), 'null-entry': dict(null=1),
        'software': dict(is3d=0), 'double-byte': dict(dbcs=1)}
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
    pos = where[inp['at']] if 0 <= inp['at'] < len(where) else 0
    if inp['at'] == 99 or not nodes:
        pos = g.blob(b'elsewhere')
    if inp.get('null'):
        g.poke(where[0] + 8, 'I', 0)
    f = g.blob(b'', 0x600)
    g.poke(f + g.off('CVidFont', 'm_posRegistryList'), 'I', pos)
    m = g.start([], this=f)
    m.uc.mem_write(g.a('used'), b'\1' * 12)
    m.at_end.append(lambda: ['font place cleared', g.read(f + g.off('CVidFont', 'm_posRegistryList'), 'I')[0] == 0])
    m.at_end.append(lambda: ['slots', list(g.read(g.a('used'), '12B'))])
    return m
