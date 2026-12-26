"""A CResSpell with its data, for the cases of CResSpell and CSpell.

The resource, its base class fields and the SPL bytes are the same on both
sides.  Ours holds the resource's own lock (CRes::field_20) in Demand and
Release, a DEVIATION; the two lock virtuals are stubbed there and kept out of
the comparison.
"""
import struct

SIZE = 0x60
DEMANDS, LOCK, KEY = 0x40, 0x20, 0x10
ABILITIES, EFFECTS, HEADER, PARSED = 0x50, 0x54, 0x58, 0x5C
RESREF = b'SPWI101\0'


def spl(abilities=((0, 3), (3, 1)), casting=2, sig=b'SPL ', ver=b'V2.0', unusable=0, school=0,
        flags=0):
    """An SPL file: 0x82-byte header, abilities, effects."""
    d = bytearray(0x100 + 0x28 * len(abilities) + 0x100)
    d[0:8] = sig + ver
    struct.pack_into('<I', d, 0x18, flags)
    struct.pack_into('<I', d, 0x1E, unusable)
    d[0x25] = school
    struct.pack_into('<IHI', d, 0x64, 0x90, len(abilities), 0x90 + 0x28 * len(abilities))
    struct.pack_into('<H', d, 0x70, casting)
    for i, (first, n) in enumerate(abilities):
        struct.pack_into('<HH', d, 0x90 + 0x28 * i + 0x1E, n, first)
    return bytes(d)


def ours_offsets(pdb):
    """Assert that ours has the exe's layout."""
    import layout
    res = {n: o for n, (o, _s) in layout.our_offsets(pdb, 'CResSpell').items()}
    base = {n: o for n, (o, _s) in layout.our_offsets(pdb, 'CRes').items()}
    assert (res['m_pAbilities'], res['m_pEffects'], res['m_pHeader'], res['m_bParsed']) == (
        ABILITIES, EFFECTS, HEADER, PARSED)
    assert (base['field_40'], base['field_20'], base['m_pDimmKeyTableEntry']) == (
        DEMANDS, LOCK, KEY)


def plant(m, side, ctx, res, parsed=1, demands=1, data=None):
    """Fill the resource at `res`; returns the address of the SPL bytes."""
    from machine import STUB_PAGE, blk_alloc
    pack = struct.pack
    raw = spl() if data is None else data
    file, key, vt = blk_alloc(len(raw)), blk_alloc(0x20), blk_alloc(0x10)
    m.uc.mem_write(file, raw)
    m.uc.mem_write(key, RESREF)
    m.uc.mem_write(res + KEY, pack('<I', key))
    m.uc.mem_write(res + DEMANDS, pack('<i', demands))
    if parsed:
        m.uc.mem_write(res + ABILITIES, pack('<IIII', file + 0x90, file + 0xE0, file, parsed))
    if side == 'ours':
        ours_offsets(ctx['pdb'])
        m.uc.mem_write(res + LOCK, pack('<I', vt))
        for slot, name, nargs in ((4, 'Lock', 1), (8, 'Unlock', 0)):
            at = STUB_PAGE + 0x160 + 0x10 * slot  # low page zone: fetches at the
            # last ~0x100 bytes of STUB_PAGE fault (UC_ERR_FETCH_UNMAPPED), so no
            # vstub may live near +0xF00 (c405e00 proved +0x160..+0x180 run).
            m.uc.mem_write(vt + slot, pack('<I', at))
            m.add_stub({'name': 'CCriticalSection::' + name, 'kind': 'code', 'addr': at,
                        'conv': 'thiscall', 'nargs': nargs, 'pop': 4 * nargs,
                        'action': lambda _m, a: (1, None)})
    return file
