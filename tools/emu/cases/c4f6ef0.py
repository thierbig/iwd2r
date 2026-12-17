"""0x4F6EF0 CMessage117::CMessage117(const CResRef& sourceRes,
const CResRef& spellRes, DWORD level, const CPoint& targetPoint,
LONG caller, LONG target) -- __thiscall ret 0x18.

Evidence docs/evidence/4F6EF0.md; read from the vanilla disassembly
(0x4F6EF0-0x4F6FA0).

Shape: the CMessage(caller, target) sub-object stores target ->
m_targetId [+4] and caller -> m_sourceId [+8] (the exe inlines it, ours
calls the real base ctor through its ILT thunk -- both REAL and
unstubbed, so neither call list records it), then the derived vptr
overwrite at +0 (vptr_norm zeros each side's own-image pair in the log
only, the live vptr still dispatches), two CResRef default ctors zero
m_sourceRes [+0xC] / m_spellRes [+0x14], op=(const CResRef&) 0x78AC30
copies the two 8-byte fixtures in with identical dword store granularity
on both sides (its retbuf writeback lands in each frame's own stack
slot -- 'stack', effective but exempt), level -> m_level [+0x1C], and
targetPoint.x/.y -> m_target [+0x20]/[+0x24].  VC7 zero-initializes
ours' m_target before the copy where the exe only stores -- the extra
zero stores differ in the write sequence while every final byte agrees,
so the flavor is EQUAL(state,layout).

No stubs at all: every callee on both sides is a leaf (CResRef
ctor / op= / GetResRef, ours' base ctor, accessors and cookie epilogue
-- the harness resolves ours' __security_check call itself); the case
runs the plain ctor on a zero-filled this block driven by the six
arguments only.

MEASURED (oracle emu, 2026-12-17, fresh x86 RelWithDebInfo link of
this tree): 4/4 EQUAL(state,layout) -- ours' extra m_target zero-init
stores (and the real base-ctor call shape) differ in sequence while
every final byte agrees, exactly as predicted.
"""

import struct

CASE = {
    'name': 'CMessage117::CMessage117',
    'short': 'msg117 ctor',
    'exe': 0x4F6EF0,
    'ours': ('map', '??0CMessage117@@QAE@ABVCResRef@@0IABVCPoint@@HH@Z'),
    'convention': 'thiscall',
    'this_class': 'CMessage117',
    'this_size': 0x28,
    'members': ('m_targetId', 'm_sourceRes', 'm_spellRes', 'm_level',
                'm_target'),
    'field_mapped': True,
    'vptr_norm': True,
    'returns': 'ptr',
    'extra': {},
}


def build(side, inp, pe, addrs, ctx):
    from machine import BLK_LO, BLK_PTR, Machine, blk_alloc
    BLK_PTR[0] = BLK_LO
    size = max(CASE['this_size'], ctx.get('our_end') or 0)
    this = blk_alloc(size)
    src = blk_alloc(8)
    spell = blk_alloc(8)
    lvl = blk_alloc(4)
    pt = blk_alloc(8)
    caller = blk_alloc(4)
    target = blk_alloc(4)
    m = Machine(side, pe, addrs[side], 'thiscall', this, size,
                [('sourceRes', src, 8, 'ref'),
                 ('spellRes', spell, 8, 'ref'),
                 ('level', lvl, 4, 'val'),
                 ('targetPoint', pt, 8, 'ref'),
                 ('caller', caller, 4, 'val'),
                 ('target', target, 4, 'val')])
    m.set_this(0, b'\x00' * size)
    m.uc.mem_write(src, inp['sourceRes'])
    m.uc.mem_write(spell, inp['spellRes'])
    m.set_arg('level', 0, struct.pack('<I', inp['level'] & 0xFFFFFFFF))
    m.uc.mem_write(pt, struct.pack('<ii', inp['x'], inp['y']))
    m.set_arg('caller', 0, struct.pack('<i', inp['caller']))
    m.set_arg('target', 0, struct.pack('<i', inp['target']))
    return m


SETS = {
    # ordinary spell-cast message
    's1-basic': dict(sourceRes=b'blunord1', spellRes=b'melfspl1',
                     level=5, x=100, y=200, caller=0x1234, target=0x5678),
    # negative caller/target ids, level 0
    's2-negative': dict(sourceRes=b'blunord1', spellRes=b'melfspl1',
                        level=0, x=-5, y=-10, caller=-2, target=-1),
    # dword extremes on every scalar
    's3-extreme': dict(sourceRes=b'blunord1', spellRes=b'melfspl1',
                       level=0xFFFFFFFF, x=-0x80000000, y=0x7FFFFFFF,
                       caller=-0x80000000, target=0x7FFFFFFF),
    # all-zero scalars: ctor still copies the resrefs
    's4-zeros': dict(sourceRes=b'blunord1', spellRes=b'melfspl1',
                     level=0, x=0, y=0, caller=0, target=0),
}
