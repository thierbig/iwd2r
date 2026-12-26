"""Differential emu case: CChitin::EnginesGameUninit.

Vanilla 0x7912D0 (thiscall, void): walk CChitin::lEngines (embedded
CObList at this+0x54, static_assert'd; head node at +4 -> body reads
[ecx+0x58]) and call EngineGameUninit() on every non-NULL engine.
Node shape is the shared CNode {next@0, prev@4, data@8}; a NULL data
pointer is skipped (the je-skip arm).  The engine call is a virtual
dispatch: mov eax,[ecx] ; call [eax+0x28] -- slot 0x28 frozen in our
headers (CBaldurProjector.h:92 "/* 0028 */ EngineGameUninit",
identical to the exe's [eax+0x28]).

Clone of c7912b0 (EnginesGameInit) -- the two bodies are the same walk
differing only in the vtable slot.  Fixture: engines sit behind a fake
engine vtable (c4d2d80 fake-vtable family) whose 0x28 slot holds a
stub-page vstub; the walk itself is driven by planted node chains, so
the sets flip both conditional arms (head NULL = early exit; NULL data
= skip).  lEngines offset on ours is resolved live from the PDB; the
exe pins 0x54 (header-annotated).
"""

import struct

CASE = {
    'name': 'CChitin::EnginesGameUninit',
    'short': 'EnginesGameUninit: lEngines walk, EngineGameUninit vcall [vt+0x28]',
    'exe': 0x7912D0,
    'ours': ('map', '?EnginesGameUninit@CChitin@@QAEXXZ'),
    'convention': 'thiscall',
    'this_class': 'CChitin',
    'this_size': 0x2000,
    'members': (),
    'field_mapped': False,
    'vptr_norm': False,
    'returns': 'void',
    'extra': {},
}

# Stub-page vstubs for the fake engine vtable slots (c4d2d80 family).
# Both slots are planted in the vtable; this case registers only the
# 0x28 stub (the slot 0x7912D0 dispatches to).
INIT_VS = 0x61000240
UNINIT_VS = 0x61000244

HEAD_OFF_EXE = 0x54 + 4  # lEngines @0x54 (header-annotated), head at +4


def build(side, inp, pe, addrs, ctx):
    from machine import BLK_LO, BLK_PTR, Machine, blk_alloc

    BLK_PTR[0] = BLK_LO
    this = blk_alloc(CASE['this_size'])
    vt = blk_alloc(0x30)
    eng1 = blk_alloc(0x20)
    eng2 = blk_alloc(0x20)
    n1 = blk_alloc(12)
    n2 = blk_alloc(12)
    m = Machine(side, pe, addrs[side], 'thiscall', this, CASE['this_size'],
                [])

    m.set_this(0, b'\x00' * CASE['this_size'])
    if side == 'ours':
        from layout import our_offsets
        head_off = our_offsets(ctx['pdb'], 'CChitin')['lEngines'][0] + 4
    else:
        head_off = HEAD_OFF_EXE

    # chain: 'empty' (no nodes), 'one', 'two', 'null-first' (node1's
    # data NULL -> the skip arm fires, node2 still called).
    chain = inp.get('chain', 'empty')
    n = {'empty': 0, 'one': 1, 'two': 2, 'null-first': 2}[chain]
    head = {0: 0, 1: n1, 2: n1}[n]
    if n:
        data1 = 0 if chain == 'null-first' else eng1
        m.uc.mem_write(n1, struct.pack('<III', n2 if n == 2 else 0, 0,
                                       data1))
        if n == 2:
            m.uc.mem_write(n2, struct.pack('<III', 0, n1, eng2))
    m.uc.mem_write(this + head_off, struct.pack('<I', head))

    # Engines behind the fake vtable: vptr -> vt, slots 0x24/0x28.
    for eng in (eng1, eng2):
        m.uc.mem_write(eng, struct.pack('<I', vt))
    for off, val in ((0x24, INIT_VS), (0x28, UNINIT_VS)):
        m.uc.mem_write(vt + off, struct.pack('<I', val))
    m.this_init = bytes(m.uc.mem_read(m.this_addr, m.this_size))

    m.add_stub({'name': 'CBaldurProjector::EngineGameUninit',
                'kind': 'code', 'addr': UNINIT_VS, 'conv': 'thiscall',
                'nargs': 0, 'pop': 0, 'default': {'ret': 0}})
    return m


SETS = {
    # Empty list: head NULL, straight to the epilogue - 0 calls.
    'empty': dict(chain='empty'),
    # One engine: exactly one EngineGameUninit vcall.
    'one': dict(chain='one'),
    # Two engines: two vcalls, walk order pinned by the call stream.
    'two': dict(chain='two'),
    # First node's data NULL: skip arm fires, second engine still
    # called - exactly one vcall.
    'null-data-skip': dict(chain='null-first'),
}
