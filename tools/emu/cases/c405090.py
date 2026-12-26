"""0x405090 CAIAction::operator=(const CAIAction&).

Full-field copy: this = ecx, other = entry+4.  Both sides forward the
three CAIObjectType members through CAIObjectType::Set (exe 0x40B6E0 /
ours ?Set@CAIObjectType@@QAEXABV1@@Z -- SAME callee name, 3 calls each:
this+2 / this+0x3E / this+0x7A <- other+same), copy the two CString
members through CString::operator= (exe 0x7FCD07 / ours
??4CString@@QAEAAV0@ABV0@@Z, 2 calls: this+0xC2 / this+0xC6), and copy
the scalars with real code (m_actionID word, m_specificID/2/3,
m_internalFlags, m_dest).  Store ORDER differs (ours writes m_dest
first, the exe last) -- state, not stream.

Both callee families run as compared stub pairs (identical call counts):
Set writes nothing (the 0x3C-byte member copies are absorbed -- both
sides' member slots keep the planted pre-state), CString op= uses
assign_ecx so the planted pch dword IS copied through into
this+0xC2/0xC6 as a comparable write on both sides.  The scalar copies
are real code on both sides and land in the comparable this blk.

Fixture: this blk and other blk (0xD6 'ref' arg) planted identically
per set (word actionID, specs, strings pch literals, flags, dest).

Expected verdict: EQUAL(state) per set -- final states identical (all
copied fields match; member slots equal pre-state), store order/extra
no-op writes differ only in sequence.  Driven: populated action,
all-zero action, extreme dwords.  Not driven: self-assignment
(other == this aliasing), exe SEH unwind.
"""

import struct

CASE = {
    'name': 'CAIAction::operator=',
    'short': 'operator=: Set x3 + CString op= x2 + scalar copies',
    'exe': 0x405090,
    'ours': ('map', '??4CAIAction@@QAEAAV0@ABV0@@Z'),
    'convention': 'thiscall',
    'this_class': 'CAIAction',
    'this_size': 0xD6,
    'members': (),
    'field_mapped': False,
    'vptr_norm': False,
    'returns': 'ptr',            # both sides return this -> THIS+0
    'extra': {
        'set_orig': 0x40B6E0,        # CAIObjectType::Set(const CAIObjectType&)
        'set_ours': ('map', '?Set@CAIObjectType@@QAEXABV1@@Z'),
        'opstr_orig': 0x7FCD07,      # CString::operator=(const CString&)
        'opstr_ours': ('map', '??4CString@@QAEAAV0@ABV0@@Z'),
    },
}


def plant(m, blk, inp):
    m.uc.mem_write(blk, struct.pack(
        '<H60x60x60xHHH6xIIIII',
        inp['id'] & 0xFFFF,
        inp['spec'] & 0xFFFF, inp['spec2'] & 0xFFFF, inp['spec3'] & 0xFFFF,
        inp['str1'] & 0xFFFFFFFF, inp['str2'] & 0xFFFFFFFF,
        inp['dx'] & 0xFFFFFFFF, inp['dy'] & 0xFFFFFFFF,
        inp['flags'] & 0xFFFFFFFF,
    ))


SETS = {
    'populated': dict(id=0x4F42, spec=15, spec2=100, spec3=7,
                      str1=0x10020100, str2=0x10020104, flags=0x3,
                      dx=10, dy=20),
    'zeros': dict(id=0, spec=0, spec2=0, spec3=0, str1=0, str2=0,
                  flags=0, dx=0, dy=0),
    'extreme': dict(id=0xFFFF, spec=0x7FFFFFFF, spec2=0x80000000,
                    spec3=0xFFFFFFFF, str1=0x10020108, str2=0x1002010C,
                    flags=0xFFFFFFFF, dx=0xFFFFFFFF, dy=0x80000000),
}


def build(side, inp, pe, addrs, ctx):
    from machine import BLK_PTR, BLK_LO, Machine, blk_alloc
    BLK_PTR[0] = BLK_LO
    this = blk_alloc(0xD6)
    oblk = blk_alloc(0xD6)
    m = Machine(side, pe, addrs[side], 'thiscall', this, 0xD6,
                [('other', oblk, 0xD6, 'ref')])
    plant(m, this, inp)
    plant(m, oblk, inp)

    m.add_stub({'name': 'CAIObjectType::Set',
                'addr': addrs['set_' + ('orig' if side == 'orig'
                                        else 'ours')],
                'conv': 'thiscall', 'nargs': 1, 'pop': 4,
                'arg_masks': [0, 0],
                'rets': [0x11, 0x22, 0x33]})
    m.add_stub({'name': 'CString::op=',
                'addr': addrs['opstr_' + ('orig' if side == 'orig'
                                          else 'ours')],
                'conv': 'thiscall', 'nargs': 1, 'pop': 4,
                'arg_masks': [0, 0], 'action': 'assign_ecx',
                'ret': 'ecx'})
    return m
