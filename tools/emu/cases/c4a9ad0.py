"""0x4a9ad0 CMessagePlaySoundRef::CMessagePlaySoundRef(cResSound, caller,
target) -- ctor, CResRef by value (two dword slots).

Evidence docs/evidence/4A9AD0.md: thiscall ret 0x10; stack is [resref lo,
resref hi, caller, target].  Body: vptr 0x84918c (vptr_norm), base
CMessage(caller, target) at +4/+8, then the CResRef m_cResSound at +0xC
is default-constructed and assigned from the stack copy (the exe calls
its own in-image CResRef ctor/operator=, ours runs ours -- both sides
execute their REAL resref code, no stubs), then BYTE m_nChannel +0x14 =
0x0E and BOOLEAN m_bPositioned +0x15 = TRUE.  Ours (src/CMessage.cpp)
is the same shape.  Class extent 0x18.  Sets: plain 8-char ref, all-zero
ref (empty resref is a real input: silent sounds), extreme bytes.
"""

CASE = {
    'name': 'CMessagePlaySoundRef::CMessagePlaySoundRef',
    'short': 'PlaySoundRef ctor: vptr + base + CResRef(byval) + channel 14 + positioned',
    'exe': 0x4a9ad0,
    'ours': 'CMessagePlaySoundRef::CMessagePlaySoundRef',
    'convention': 'thiscall',
    'this_class': 'CMessagePlaySoundRef',
    'this_size': 0x18,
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
    r0, r1 = struct.unpack('<II', struct.pack('<Q', inp['resref']))
    rb0, rb1 = blk_alloc(4), blk_alloc(4)
    cb, tb = blk_alloc(4), blk_alloc(4)
    m = Machine(side, pe, addrs[side], 'thiscall', this, size,
                [('res0', rb0, 4, 'val'), ('res1', rb1, 4, 'val'),
                 ('caller', cb, 4, 'val'), ('target', tb, 4, 'val')])
    m.uc.mem_write(rb0, struct.pack('<I', r0))
    m.uc.mem_write(rb1, struct.pack('<I', r1))
    m.uc.mem_write(cb, struct.pack('<I', inp['caller']))
    m.uc.mem_write(tb, struct.pack('<I', inp['target']))
    return m


SETS = {
    'set1-plain': dict(resref=0x2E5441535F4B4341, caller=0x11223344,
                       target=0x55667788),      # "ACK_SAT." backwards bytes
    'set2-zero': dict(resref=0, caller=0, target=0),
    'set3-extreme': dict(resref=0xFFFFFFFFFFFFFFFF, caller=0xFFFFFFFF,
                         target=0x80000000),
}
