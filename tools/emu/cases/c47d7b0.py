"""CASE 0x47D7B0 CMessageSetDrawPoly::CMessageSetDrawPoly(SHORT time,
LONG caller, LONG target) -> void

Ours: ??0CMessageSetDrawPoly@@QAE@FHH@Z, body is
  : CMessage(caller, target) { m_time = time; }   // m_time SHORT at 0xC

EXE TRACE (parity annotate.py 0x47d7b0..): vtable store 0x848f0c at [ecx]
(the SetDrawPoly vtable; normalized), word [ecx+0xC] = param_1 (time),
[ecx+8] = param_2 (caller), [ecx+4] = param_3 (target), ret. Same
param->slot mapping as ours (time -> m_time@+0xC word; base slots caller ->
m_sourceId@+8, target -> m_targetId@+4).

FIXTURE: no stubs -- ours calls the real base ??0CMessage@@QAE@XZ (same
stores the exe ctor inlines); both sides run real and write only the vptr
cell, the base LONG pair, and the m_time word. The vptr store is normalized
(vptr_norm). Two sets with different values prove the arguments flow into
the right slots and width (time is a WORD store: any dword-widened store
DIFFs on the high bytes).

CHECK REACH: final state = {vptr, [4]=target, [8]=caller, [0xC]=time word}.
"""
CASE = {
    'name': 'CMessageSetDrawPoly::CMessageSetDrawPoly',
    'short': 'ctor: time word -> [this+0xC], caller/target -> base slots',
    'exe': 0x47D7B0,
    'ours': ('map', '??0CMessageSetDrawPoly@@QAE@FHH@Z'),
    'convention': 'thiscall',
    'this_class': 'CMessageSetDrawPoly',
    'this_size': 0xE,
    'members': (),
    'field_mapped': False,
    'vptr_norm': True,
    'returns': 'void',
    'extra': {},
}


def build(side, inp, pe, addrs, ctx):
    import struct
    from machine import BLK_LO, BLK_PTR, Machine, blk_alloc
    BLK_PTR[0] = BLK_LO
    size = max(CASE['this_size'], ctx.get('our_end') or 0)
    this = blk_alloc(size)
    m = Machine(side, pe, addrs[side], 'thiscall', this, CASE['this_size'],
                [('time', blk_alloc(4), 4, 'val'),
                 ('caller', blk_alloc(4), 4, 'val'),
                 ('target', blk_alloc(4), 4, 'val')])
    m.set_arg('time', 0, struct.pack('<I', inp['time'] & 0xFFFFFFFF))
    m.set_arg('caller', 0, struct.pack('<I', inp['caller'] & 0xFFFFFFFF))
    m.set_arg('target', 0, struct.pack('<I', inp['target'] & 0xFFFFFFFF))
    return m


SETS = {
    # time values with distinct high/low bytes catch a widened WORD store
    't0': dict(time=0x0001003C, caller=0x11111111, target=0x22222222),
    't1': dict(time=0x00020014, caller=0x33333333, target=0x44444444),
}
