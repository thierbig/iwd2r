"""emu case 0x4E70A0 CWeaponIdentification::OfType(other) -- pure compare.

exe (listing-verified /tmp/task118/4E70A0.txt, 0x4E70A0..0x4E7113): returns
TRUE iff
  (other.m_itemType == this->m_itemType || other.m_itemType == 0)
  && for each bit b in {0x2, 0x10, 0x40, 0x100, 0x200}:
       ((other.m_itemFlags ^ this->m_itemFlags) & b) == 0
       || (other.m_itemFlagMask & b) == 0
  && other.m_attributes >= this->m_attributes
i.e. on every bit `other`'s mask marks, `other`'s flags must AGREE with
this->m_itemFlags (each arm at 0x4E70BF/0x4E70CC-ff/0x4E70E6-ff clears eax
only when the xor bit is SET and the mask bit is SET; the 0x100 arm tests
dh,1 / [esi+6],0x100 and the 0x200 arm reloads the mask and tests dh,2 at
0x4E70FB-0x4E70FE -- same polarity).  eax defaults to 1 and the full eax is
the BOOL.
No calls, no stubs -- `this` (ecx) and `other` (stack arg, by-ref) are both
14-byte CWeaponIdentification records planted as raw bytes, so no layout
helpers are involved.

ours (src/CImmunities.cpp:143, FIXED to the exe: the five mask clauses had
the xor polarity inverted -- ours failed when the flags agreed and passed
when they differed) states the same clauses in the same order; returns BOOL
1/0 in full eax on both sides ('u32').  Sole exe caller: 0x4E71E0 (a
contains-style list walk calling arg->OfType(node.data) at 0x4E71F7).

Sets cover every clause boundary: identical records (TRUE), other-id==0 with
everything else differing (TRUE), id mismatch with other-id != 0 (FALSE),
flags agreeing + mask bit set for the dl-tested 0x2 bit (TRUE) and the
dh-tested 0x100 bit (TRUE), flags differing + mask bit set (FALSE), flags
agreeing + 0x200 mask set (TRUE), attributes below (FALSE) and above (TRUE).
"""

import struct

CASE = {
    'name': 'CWeaponIdentification::OfType',
    'short': 'CWI-OfType',
    'exe': 0x4E70A0,
    'ours': ('map', '?OfType@CWeaponIdentification@@QBEHABV1@@Z'),
    'convention': 'thiscall',
    'this_class': None,
    'this_size': 0xE,
    'members': (),
    'field_mapped': False,
    'returns': 'u32',
    'extra': {},
}


def rec(item_type, flags, mask, attrs):
    return struct.pack('<HIII', item_type, flags, mask, attrs)


def build(side, inp, pe, addrs, ctx):
    from machine import Machine, blk_alloc

    other = blk_alloc(0xE)
    this = blk_alloc(0xE)
    m = Machine(side, pe, addrs[side], 'thiscall', this, 0xE,
                [('other', other, 0xE, 'ref')])
    m.uc.mem_write(this, inp['this_rec'])
    m.uc.mem_write(other, inp['other_rec'])
    return m


SETS = {
    'equal': dict(this_rec=rec(5, 0xFF, 0x00, 10),
                  other_rec=rec(5, 0xFF, 0x00, 10)),
    'id0': dict(this_rec=rec(7, 0x2, 0x2, 10),
                other_rec=rec(0, 0x2, 0x2, 10)),
    'idmis': dict(this_rec=rec(0x22, 0, 0, 10),
                  other_rec=rec(0x1234, 0, 0, 10)),
    'agree2': dict(this_rec=rec(5, 0x2, 0, 10),
                   other_rec=rec(5, 0x2, 0x2, 10)),
    'differ2': dict(this_rec=rec(5, 0x0, 0, 10),
                    other_rec=rec(5, 0x2, 0x2, 10)),
    'agree100': dict(this_rec=rec(5, 0x100, 0, 10),
                     other_rec=rec(5, 0x100, 0x100, 10)),
    'differ100': dict(this_rec=rec(5, 0x000, 0x100, 10),
                      other_rec=rec(5, 0x100, 0x100, 10)),
    'agree200': dict(this_rec=rec(5, 0x200, 0x200, 10),
                     other_rec=rec(5, 0x200, 0x200, 10)),
    'attrless': dict(this_rec=rec(5, 0, 0, 20),
                     other_rec=rec(5, 0, 0, 19)),
    'attrge': dict(this_rec=rec(5, 0, 0, 20),
                   other_rec=rec(5, 0, 0, 25)),
}
