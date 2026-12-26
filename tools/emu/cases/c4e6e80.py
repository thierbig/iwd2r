"""emu case 0x4E6E80 CImmunitiesEffect::ClearAll().

exe (listing /tmp/t199/d_4E6E80.txt, 30 instrs): edi = this; esi =
[edi+4] = list head; walk CPtrList nodes (next at node+0, data at
node+8) with a NULL-data guard (`test ecx, ecx / je skip`); per effect:
`mov eax, [ecx]` (vptr), `push 1 / call [eax]` -- VIRTUAL scalar
deleting dtor (push 1 = delete); then `mov ecx, edi / call 0x7FB278`
(CPtrList::RemoveAll -- EXECUTED REALLY: it zeroes head/tail/count/
nodeFree and calls 0x7FB7C8 with ecx = m_pBlocks, which returns
immediately when blocks is 0); plain `ret`.

ours (src/CImmunities.cpp:27): same delete loop (polymorphic
`delete pEffect`, same NULL guard) then the compat inline RemoveAll,
which -- unlike the exe's -- deletes each 0xC node through the sized
operator delete ??3@YAXPAXI@Z and zeroes only head/tail/count.

Fixtures: the deleting-dtor vcall goes through an all-slots fake vtable
(every slot = the stub page address), so exe slot-0 and ours' slot land
on the same stub 1:1 (NOT inline_ok).  ours' extra node-deletes are a
single-side inline_ok stub with action 'free' -- dropped from the
compared stream, no real free -- while the exe's native RemoveAll keeps
running really so its zero-writes enter the write log.  nodeFree is
planted 0, so the exe's extra zero of it matches ours' (which leaves it
0): final state EQUAL(state), the c403f10 precedent.
"""

import struct

CASE = {
    'name': 'CImmunitiesEffect::ClearAll',
    'short': 'Effect-ClearAll',
    'exe': 0x4E6E80,
    'ours': ('map', '?ClearAll@CImmunitiesEffect@@QAEXXZ'),
    'convention': 'thiscall',
    'this_class': None,
    'this_size': 0x1C,
    'members': (),
    'field_mapped': False,
    'returns': 'void',
    'extra': {
        'opd_ours': ('map', '??3@YAXPAXI@Z'),
    },
}

VT_DTOR = 0x910
REC = 0x128  # CGameEffect payload blob


def build(side, inp, pe, addrs, ctx):
    from machine import BLK_LO, BLK_PTR, STUB_PAGE, Machine, blk_alloc

    BLK_PTR[0] = BLK_LO
    this = blk_alloc(0x1C)
    m = Machine(side, pe, addrs[side], 'thiscall', this, 0x1C, [])

    vtbl = blk_alloc(0x100)
    m.uc.mem_write(vtbl, struct.pack('<64I', *([STUB_PAGE + VT_DTOR] * 64)))

    chain = [blk_alloc(0xC) for _ in inp['vals']]
    recs = [blk_alloc(REC) for _ in inp['vals']]
    for rec, v in zip(recs, inp['vals']):
        m.uc.mem_write(rec, struct.pack('<II', vtbl, v) + b'\x66' * (REC - 8))
    for i, node in enumerate(chain):
        nxt = chain[i + 1] if i + 1 < len(chain) else 0
        prv = chain[i - 1] if i else 0
        m.uc.mem_write(node, struct.pack('<III', nxt, prv, recs[i]))
    # vptr 0 (never dereferenced), head, tail sentinel, count,
    # nodeFree 0, blocks 0 (RemoveAll's 0x7FB7C8 no-ops), blockSize 0
    m.uc.mem_write(this, struct.pack('<IIIIIII', 0,
                                     chain[0] if chain else 0,
                                     0xDED0, len(chain), 0, 0, 0))

    m.add_stub({'name': 'CGameEffect::`scalar deleting dtor`',
                'kind': 'code', 'addr': STUB_PAGE + VT_DTOR,
                'conv': 'thiscall', 'nargs': 1, 'pop': 4,
                'action': 'free'})
    if side == 'ours':
        m.add_stub({'name': 'operator delete (sized, node)', 'kind': 'code',
                    'addr': addrs['opd_ours'], 'conv': 'cdecl', 'nargs': 2,
                    'pop': 0, 'action': 'free', 'inline_ok': True})
    return m


SETS = {
    'two': dict(vals=[0x81, 0x82]),
    'one': dict(vals=[0x83]),
    'empty': dict(vals=[]),
}
