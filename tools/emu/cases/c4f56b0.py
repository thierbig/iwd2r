"""0x4F56B0 CMessageStopEscapeArea::CMessageStopEscapeArea(H,H) [thiscall ctor].

Same shape as 0x4F5260 (see c4f5260.py): vanilla inlines the base
CMessage(H,H) prologue -- caller -> this+8, target -> this+4, derived
vtable 0x84D14C -> this+0, Callees None; ours (src/CMessage.cpp:25806)
runs the real out-of-line base ctor.  vptr_norm makes the vptr store
order difference final-state-neutral; payload stores identical.
Returns 'ptr'.  sizeof 0xC (no derived members, ours CMessage.h:2269).
"""

CASE = {
    'name': 'CMessageStopEscapeArea::CMessageStopEscapeArea',
    'short': 'MsgStopEscapeArea::ctor',
    'exe': 0x4F56B0,
    'ours': 'CMessageStopEscapeArea::CMessageStopEscapeArea',
    'convention': 'thiscall',
    'this_class': None,
    'this_size': 0xC,
    'members': (),
    'field_mapped': False,
    'extra': {},
    'returns': 'ptr',
    'vptr_norm': True,
}


def build(side, inp, pe, addrs, ctx):
    import struct
    from machine import BLK_LO, BLK_PTR, Machine, blk_alloc
    BLK_PTR[0] = BLK_LO
    this = blk_alloc(CASE['this_size'])
    lits = {k: blk_alloc(4) for k in ('caller', 'target')}
    m = Machine(side, pe, addrs[side], 'thiscall', this, CASE['this_size'],
                [('caller', lits['caller'], 4, 'val'),
                 ('target', lits['target'], 4, 'val')])
    m.set_arg('caller', 0, struct.pack('<I', inp.get('caller', 0) & 0xFFFFFFFF))
    m.set_arg('target', 0, struct.pack('<I', inp.get('target', 0) & 0xFFFFFFFF))
    return m


SETS = {
    'set1-basic': dict(caller=7, target=42),
    'set2-zeros': dict(),
    'set3-extremes': dict(caller=0xFFFFFFFF, target=0x80000000),
    'set4-sentinel': dict(caller=0x11223344, target=0x55667788),
}
