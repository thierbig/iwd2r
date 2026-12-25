"""CTlkFileOverride::Save (exe 0x7B5B00) - thiscall(), void.

Writes the index of the player's texts (Marshal 0x7B6190 on m_header, +8) when
the index file is open; the text file's own flag is not looked at.  Ours holds
s_tlkFileLock around it (DEVIATION, docs/evidence/7B5690.md).
"""
import struct

CASE = {
    'name': 'CTlkFileOverride::Save', 'short': 'CTlkFileOverride::Save',
    'exe': 0x7B5B00, 'ours': ('map', '?Save@CTlkFileOverride@@QAEXXZ'),
    'convention': 'thiscall', 'this_class': None, 'this_size': 0x4C, 'members': (),
    'field_mapped': False, 'returns': 'void',
    'extra': {'marshal_orig': 0x7B6190,
              'marshal_ours': ('map', '?Marshal@CTlkFileOverrideHeader@@QAEXXZ'),
              'lock_ours': ('map', '?s_tlkFileLock@@3VCCriticalSection@@A')},
}
LOCK_VT = 0x61000200


def build(side, inp, pe, addrs, ctx):
    from machine import BLK_LO, BLK_PTR, Machine, blk_alloc
    BLK_PTR[0] = BLK_LO
    this = blk_alloc(0x4C)
    m = Machine(side, pe, addrs[side], 'thiscall', this, 0x4C, [])
    m.uc.mem_write(this + 0x18, bytes([inp['header']]))
    m.uc.mem_write(this + 0x4A, bytes([inp['texts']]))
    m.add_stub({'name': 'Marshal', 'kind': 'code', 'addr': addrs['marshal_' + side],
                'conv': 'thiscall', 'nargs': 0, 'pop': 0,
                'action': lambda _m, a: (0, [f'this+{a[0] - this:#x}'])})
    if side == 'ours':
        import layout
        assert layout.nested_offset(ctx['pdb'], 'CTlkFileOverride', ('m_header', 'm_bOpen')) == 0x18
        m.uc.mem_write(addrs['lock_ours'], struct.pack('<I', LOCK_VT))
        for slot, nargs in ((4, 1), (8, 0)):
            m.uc.mem_write(LOCK_VT + slot, struct.pack('<I', LOCK_VT + 0x10 * slot))
            m.add_stub({'name': 'lock', 'kind': 'code', 'addr': LOCK_VT + 0x10 * slot,
                        'conv': 'thiscall', 'nargs': nargs, 'pop': 4 * nargs,
                        'action': lambda _m, a: (1, None)})
    return m


SETS = {f'header-{h}-text-{t}': dict(header=h, texts=t) for h in (0, 1) for t in (0, 1)}
SETS['header-ff'] = dict(header=0xFF, texts=0)
