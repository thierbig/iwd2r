"""emu case 0x4E6E50 CImmunitiesEffect::operator=(const...&).

exe (listing /tmp/t199/d_4E6E50.txt, 21 instrs): esi = [arg+4] = other's
list head; walk CPtrList nodes (next at node+0, data at node+8); per node:
`mov ecx, [eax+8]` (CGameEffect*), `mov edx, [ecx]` (vptr),
`call [edx+4]` -- VIRTUAL CGameEffect::Copy() -- then `push eax /
mov ecx, <this> / call 0x7FBE4E` (CPtrList::AddTail); returns this in
eax, `ret 4`.  No SEH, no ClearAll -- the exe is also missing the
ClearAll pass (ours has the `// FIXME: Missing ClearAll` note marking
the same deliberate omission; compared 1:1, nothing skipped).

ours (src/CImmunities.cpp:14): same loop, AddTail(pEffect->Copy()).

The record blobs are 0x128-byte CGameEffect payloads whose vptr points
at a fake all-slots vtable (every slot = the Copy stub page address), so
exe `call [edx+4]` and ours' `call [eax+<ours Copy slot>]` both land on
the same stub regardless of vtable-slot divergence between images.  The
Copy stub returns 0, so AddTail receives 0 on both sides -- arg_masks
[None] on AddTail compares that data flow.  Copy/AddTail are NOT
inline_ok: one of each per node is the exact per-node call shape on both
sides.  this stays zero (AddTail stubbed) and the source records are
read-only, so the full state compare covers the whole contract.
"""

import struct

CASE = {
    'name': 'CImmunitiesEffect::operator=',
    'short': 'Effect-op=',
    'exe': 0x4E6E50,
    'ours': ('map', '??4CImmunitiesEffect@@QAEAAV0@ABV0@@Z'),
    'convention': 'thiscall',
    'this_class': None,
    'this_size': 0x10,
    'members': (),
    'field_mapped': False,
    'returns': 'ptr',
    'extra': {
        'atl': 0x7FBE4E,
        'atl_ours': ('map', '?AddTail@CPtrList@@QAEPAU__POSITION@@PAX@Z'),
    },
}

VT_COPY = 0x900
REC = 0x128  # CGameEffect payload blob


def build(side, inp, pe, addrs, ctx):
    from machine import BLK_LO, BLK_PTR, STUB_PAGE, Machine, blk_alloc

    a = lambda n: addrs[n if side == 'orig' else n + '_ours']
    BLK_PTR[0] = BLK_LO
    this = blk_alloc(0x10)
    other = blk_alloc(0x10)
    m = Machine(side, pe, addrs[side], 'thiscall', this, 0x10,
                [('other', other, 0x10, 'ref')])

    # all-slots fake vtable: one stub page address in every slot
    vtbl = blk_alloc(0x100)
    m.uc.mem_write(vtbl, struct.pack('<64I', *([STUB_PAGE + VT_COPY] * 64)))

    chain = [blk_alloc(0xC) for _ in inp['vals']]
    recs = [blk_alloc(REC) for _ in inp['vals']]
    for rec, v in zip(recs, inp['vals']):
        m.uc.mem_write(rec, struct.pack('<II', vtbl, v) + b'\x66' * (REC - 8))
    for i, node in enumerate(chain):
        nxt = chain[i + 1] if i + 1 < len(chain) else 0
        prv = chain[i - 1] if i else 0
        m.uc.mem_write(node, struct.pack('<III', nxt, prv, recs[i]))
    m.uc.mem_write(other, struct.pack('<IIII', 0, chain[0] if chain else 0,
                                      chain[-1] if chain else 0, len(chain)))

    m.add_stub({'name': 'CGameEffect::Copy', 'kind': 'code',
                'addr': STUB_PAGE + VT_COPY, 'conv': 'thiscall',
                'nargs': 0, 'pop': 0, 'default': {'ret': 0}})
    m.add_stub({'name': 'CPtrList::AddTail', 'kind': 'code',
                'addr': a('atl'), 'conv': 'thiscall', 'nargs': 1,
                'pop': 4, 'arg_masks': [None], 'default': {'ret': 0}})
    return m


SETS = {
    'one': dict(vals=[0x21]),
    'two': dict(vals=[0x51, 0x52]),
    'empty': dict(vals=[]),
}
