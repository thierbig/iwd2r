"""CASE 0x45DEA0 CMessage::CMessage(LONG caller, LONG target) -> void

Base CMessage ctor. Ours: ??0CMessage@@QAE@HH@Z, body is
  m_sourceId = caller;   // [this+8]
  m_targetId = target;   // [this+4]

EXE TRACE (parity annotate.py 0x45dea0..): vtable store 0x847b40 at [ecx],
then [ecx+8] = caller (param_1), [ecx+4] = target (param_2), ret. Same
param->slot mapping as ours (caller -> m_sourceId@+8, target -> m_targetId@
+4).

FIXTURE: no stubs -- both sides run real and only write the vptr cell plus
the two LONG members. The vptr store is normalized (vptr_norm). Two sets
with different (caller, target) values prove the arguments flow from the
call site into the right slots on both sides (any slot swap DIFFs).

CHECK REACH: final state on both sides = {vptr, [4]=target, [8]=caller},
nothing else written.
"""
CASE = {
    'name': 'CMessage::CMessage',
    'short': 'ctor: caller -> [this+8] m_sourceId, target -> [this+4] m_targetId',
    'exe': 0x45DEA0,
    'ours': ('map', '??0CMessage@@QAE@HH@Z'),
    'convention': 'thiscall',
    'this_class': 'CMessage',
    'this_size': 0xC,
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
                [('caller', blk_alloc(4), 4, 'val'),
                 ('target', blk_alloc(4), 4, 'val')])
    m.set_arg('caller', 0, struct.pack('<I', inp['caller'] & 0xFFFFFFFF))
    m.set_arg('target', 0, struct.pack('<I', inp['target'] & 0xFFFFFFFF))
    return m


SETS = {
    # distinct values per slot; swapping caller/target must DIFF
    'a': dict(caller=0x11111111, target=0x22222222),
    'b': dict(caller=0x33333333, target=0x44444444),
}
