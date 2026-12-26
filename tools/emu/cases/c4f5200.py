"""0x4f5200 CMessageChangeDirection::CMessageChangeDirection(face, caller,
target) -- ctor.

Evidence docs/evidence/4F5200.md: thiscall ret 0xc; stack is [face dword
(only the low WORD is the parameter), caller, target]; body places vptr
0x84d050 (vptr_norm), base CMessage(caller, target) at +4/+8, and the
SHORT m_face at +0xC (word store).  Ours (src/CMessage.cpp) is the same
placement; class extent 0x10.  Clone of c4f51d0.  Sets: plain, zero,
extreme (0xFFFF face = -1 as SHORT: the word lanes must agree on the
stored halfword either way).
"""

CASE = {
    'name': 'CMessageChangeDirection::CMessageChangeDirection',
    'short': 'ChangeDirection ctor: vptr + base + SHORT face +0xC',
    'exe': 0x4f5200,
    'ours': 'CMessageChangeDirection::CMessageChangeDirection',
    'convention': 'thiscall',
    'this_class': 'CMessageChangeDirection',
    'this_size': 0x10,
    'members': (),
    'field_mapped': False,
    'vptr_norm': True,
    'extra': {},
    'returns': 'void',
}


def build(side, inp, pe, addrs, ctx):
    from machine import BLK_LO, BLK_PTR, Machine, blk_alloc
    BLK_PTR[0] = BLK_LO
    size = max(CASE['this_size'], ctx.get('our_end') or 0)
    this = blk_alloc(size)
    import struct
    ab = blk_alloc(4)
    cb = blk_alloc(4)
    tb = blk_alloc(4)
    m = Machine(side, pe, addrs[side], 'thiscall', this, size,
                [('face', ab, 4, 'val'), ('caller', cb, 4, 'val'),
                 ('target', tb, 4, 'val')])
    m.uc.mem_write(ab, struct.pack('<I', inp['face'] & 0xFFFF))
    m.uc.mem_write(cb, struct.pack('<I', inp['caller']))
    m.uc.mem_write(tb, struct.pack('<I', inp['target']))
    return m


SETS = {
    'set1-plain': dict(face=0x0012, caller=0x11223344, target=0x55667788),
    'set2-zero': dict(face=0, caller=0, target=0),
    'set3-extreme': dict(face=0xFFFF, caller=0xFFFFFFFF, target=0x80000000),
}
