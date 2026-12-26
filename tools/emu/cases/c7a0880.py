"""0x7A0880 CVidFont::Unload(): gives back one use of the font's registry
entry; the last one frees its textures, tables, slot flag and list node."""
import struct

import gfx_model as gm

STUBS = dict(gm.LOCK_STUBS, Dispose=(0x7BED50, '?AddDisposableTexture@CVidMode@@QAEXH@Z', 'thiscall', 1))
DATA = {'registry': (0x8FB980, '?REGISTRY@CVidFont@@2V?$CTypedPtrList@VCPtrList@@PAVCVidFontRegistryEntry@@@@A'),
        'used': (0x8FB974, '?byte_8FB974@CVidFont@@2PAEA')}
CASE = gm.case(0x7A0880, '?Unload@CVidFont@@QAEXXZ', 'CVidFont::Unload', 'void', STUBS, DATA)
# ours inlines the CSingleLock ctor and Lock(INFINITE) here, so LOCK_STUBS
# never sees the lock: the inline copy vcalls CCriticalSection::Lock/Unlock
# through the vtable, and the compat CCriticalSection wraps a std::mutex
# whose CRT lock cannot run in the emu.  Ours-side-only swallow stubs at the
# two virtuals; the exe's lock path already drops out via the LOCK_STUBS
# wrapper stubs (rec=False on both sides), so the bookkeeping is uncompared.
CASE['extra'].update({
    'CCSLock_ours': ('map', '?Lock@CCriticalSection@@UAEHI@Z'),
    'CCSUnlock_ours': ('map', '?Unlock@CCriticalSection@@UAEHXZ'),
    # the exe calls MFC CPtrList::RemoveAt (0x7FB3E3) at 0x7A0960 with
    # this=REGISTRY (0x8FB980): its FreeNode recycles the node -- freed-node
    # pNext = old m_pNodeFree, REGISTRY+0x10 (0x8FB990) = freed node -- which
    # ours' compat RemoveAt (compat/mfc_list.h) deliberately keeps no free
    # list for ("the two node-allocator members are part of the layout but
    # unused here" deliberate deviation).  The remove_at action stub (c517210
    # precedent) performs the unlink with recorded stores exactly like ours'
    # inline code; the free of the node itself stays unrecorded on both sides.
    'RemoveAt_orig': 0x7FB3E3,
})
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
    if side == 'ours':
        for nm, nargs in (('CCSLock', 1), ('CCSUnlock', 0)):
            m.add_stub({'name': 'CCriticalSection::' + nm[3:], 'kind': 'code',
                        'addr': addrs[nm + '_ours'], 'conv': 'thiscall',
                        'nargs': nargs, 'pop': 4 * nargs,
                        'default': {'ret': 1}, 'inline_ok': True})
    else:
        m.add_stub({'name': 'CPtrListRemoveAt', 'kind': 'code',
                    'addr': addrs['RemoveAt_orig'], 'conv': 'thiscall',
                    'nargs': 1, 'pop': 4, 'action': 'remove_at',
                    'inline_ok': True})
    m.uc.mem_write(g.a('used'), b'\1' * 12)
    m.at_end.append(lambda: ['font place cleared', g.read(f + g.off('CVidFont', 'm_posRegistryList'), 'I')[0] == 0])
    m.at_end.append(lambda: ['slots', list(g.read(g.a('used'), '12B'))])
    return m
