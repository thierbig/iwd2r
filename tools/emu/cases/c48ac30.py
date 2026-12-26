"""0x48ac30 CMessageDisplayTextRefSend::CMessageDisplayTextRefSend(name,
text, nameColor, textColor, marker, caller, target) -- send-message ctor.

Evidence docs/evidence/48AC30.md: thiscall ret 0x1c, seven dword stack
args; the body is pure field placement -- vptr 0x849170 (vptr_norm), base
CMessage(caller, target) at +4/+8, then the five members name +0xc,
text +0x10, nameColor +0x14, textColor +0x18, marker +0x1c, and the
BOOLEAN m_moveToTop byte at +0x20 = FALSE.  Ours (src/CMessage.cpp)
is the same placement, base ctor + member init list.  No calls, no
reads: the comparison surface is `this` (0x24 bytes) alone.

Sets: one plain (every dword nonzero, low bytes high enough that no byte
can hide as a zero pad), one all-zero (every store still has to happen),
one extreme (0xffffffff dwords -- catches signed/short truncation of the
COLORREF/LONG members).
"""

CASE = {
    'name': 'CMessageDisplayTextRefSend::CMessageDisplayTextRefSend',
    'short': 'DisplayTextRefSend ctor: vptr + base(caller,target) + 5 dwords + moveToTop byte',
    'exe': 0x48ac30,
    'ours': 'CMessageDisplayTextRefSend::CMessageDisplayTextRefSend',
    'convention': 'thiscall',
    'this_class': 'CMessageDisplayTextRefSend',
    'this_size': 0x24,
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
    names = ('name', 'text', 'nameColor', 'textColor', 'marker',
             'caller', 'target')
    # arg_blocks push in reverse: this order puts name at [esp+4]
    blocks = [(n, blk_alloc(4), 4, 'val') for n in names]
    m = Machine(side, pe, addrs[side], 'thiscall', this, size, blocks)
    import struct
    for n, (_nm, addr, _sz, _md) in zip(names, blocks):
        m.uc.mem_write(addr, struct.pack('<I', inp[n]))
    return m


SETS = {
    'set1-plain': dict(name=0x11223344, text=0x55667788, nameColor=0x0A0B0C0D,
                       textColor=0x0E0F0102, marker=0x03040506,
                       caller=0x0708090A, target=0x0B0C0D0E),
    'set2-zero': dict(name=0, text=0, nameColor=0, textColor=0,
                      marker=0, caller=0, target=0),
    'set3-extreme': dict(name=0xFFFFFFFF, text=0xFFFFFFFF,
                         nameColor=0xFFFFFFFF, textColor=0xFFFFFFFF,
                         marker=0xFFFFFFFF, caller=0x80000000,
                         target=0x7FFFFFFF),
}
