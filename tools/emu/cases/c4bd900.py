"""0x4bd900 CMessageDropPath::CMessageDropPath(caller, target) -- ctor.

Evidence docs/evidence/4BD900.md: thiscall ret 8; pure field placement --
vptr 0x84c44c (vptr_norm), base CMessage(caller, target) at +4 (target)
and +8 (caller), nothing else: the class has no members beyond the base
(src/CMessage.h, CMessageDropPath, size 0xC).  Ours is the identical
base-ctor call.  Sets: plain, zero, extreme (the two LONGs are object
ids: 0, boundary, negative ids all occur in the message pump).
"""

CASE = {
    'name': 'CMessageDropPath::CMessageDropPath',
    'short': 'DropPath ctor: vptr + base(caller,target), no members',
    'exe': 0x4bd900,
    'ours': 'CMessageDropPath::CMessageDropPath',
    'convention': 'thiscall',
    'this_class': 'CMessageDropPath',
    'this_size': 0xC,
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
    cb = blk_alloc(4)
    tb = blk_alloc(4)
    # arg_blocks push in reverse: caller at [esp+4], target at [esp+8]
    m = Machine(side, pe, addrs[side], 'thiscall', this, size,
                [('caller', cb, 4, 'val'), ('target', tb, 4, 'val')])
    m.uc.mem_write(cb, struct.pack('<I', inp['caller']))
    m.uc.mem_write(tb, struct.pack('<I', inp['target']))
    return m


SETS = {
    'set1-plain': dict(caller=0x11223344, target=0x55667788),
    'set2-zero': dict(caller=0, target=0),
    'set3-extreme': dict(caller=0xFFFFFFFF, target=0x80000000),
}
