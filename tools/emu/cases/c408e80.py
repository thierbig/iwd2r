"""0x408E80 CAIAction::CAIAction(SHORT, const CAIObjectType&, LONG, LONG, LONG).

F-ctor: this = ecx, args (entry+4 ..): SHORT actionID, const CAIObjectType&
actee, LONG specificID, specificID2, specificID3 (ret 0x14).  Real-code
stores on both sides: word this+0 <- actionID; specs -> this+0xB6/0xBA/
0xBE; m_internalFlags this+0xD2 = 0; empty CStrings -> this+0xC2/0xC6.
Struct members this+2/0x3E/0x7A are built by inline ctors and then
assigned from actee through callee (exe 0x40B6E0 Set / ours
??4CAIObjectType@@QAEAAV0@ABV0@@Z operator= -- callee-choice pair, one
call each, member copy absorbed; ret forced 0 both so ours' op= return
value does not leak a DIFF).

Shape divergences absorbed inline_ok (see src NOTE: the exe inlines a
temporary CAIAction that is constructed and immediately destroyed --
compiler SROA'd it into this):
  - exe: 6x inline CAIObjectType 11-arg ctor, ours 3x direct -- stubbed
    as an inline_ok pair, ALL args masked (ours' 11 arg values unverified).
  - exe: empty CString built inline from the afxEmptyString static
    [0x8C1758] -> m_pchData literal 0x8C176C; ours calls CString default
    ctor -- ours-only stub stores (0,4,0x8C176C) mirroring the exe's
    inline stores, dropped from the call stream (inline_ok).
  - exe: empty assign (0x7FCD57) + CString dtor teardown of the SROA'd
    temp -- exe-only inline_ok stubs, frame temps dropped.

DEVIATION (member-init, keep ours): exe never writes m_dest
(this+0xCA/0xCE -- left uninitialized by the SROA'd temp, uninit-member
UB we do not copy); ours zeroes both.  Fixture plants 0 pre-state there
so the final state matches on both sides; expect EQUAL(state).
Driven: populated / zero / extreme args.  Not driven: the inlined temp
itself (its net effect on this is nil), SEH unwind.
"""

import struct

CASE = {
    'name': 'CAIAction::CAIAction(SHORT, CAIObjectType const&, LONG, LONG, LONG)',
    'short': 'ctor: member ctors + Set/op= + scalar stores',
    'exe': 0x408E80,
    'ours': ('map', '??0CAIAction@@QAE@FABVCAIObjectType@@HHH@Z'),
    'convention': 'thiscall',
    'this_class': 'CAIAction',
    'this_size': 0xD6,
    'members': (),
    'field_mapped': False,
    'vptr_norm': False,
    'returns': 'ptr',            # both sides return this -> THIS+0
    'extra': {
        'ctor11_orig': 0x40AE80,     # CAIObjectType 11-arg ctor (exe inlines 6x)
        'ctor11_ours': ('map', '??0CAIObjectType@@QAE@EEEEEEEEHEH@Z'),
        'set_orig': 0x40B6E0,        # exe: actee copy via CAIObjectType::Set
        'opobj_ours': ('map', '??4CAIObjectType@@QAEAAV0@ABV0@@Z'),
        'opcs_orig': 0x7FCD57,       # exe: CString::operator=(char const*)
        'opcs_ours': ('map', '??4CString@@QAEAAV0@PBD@Z'),  # ours: temp teardown
        'xz_ours': ('map', '??0CString@@QAE@XZ'),   # ours-only: default ctor
        'dtor_orig': 0x7FCC1A,       # exe temp teardown
        'dtor_ours': ('map', '??1CString@@QAE@XZ'),
    },
}

# exe afxEmptyString: [0x8C1758] == 0x8C176C (m_pchData of the shared
# empty CString) -- exe inlines this literal for empty-string members.
EMPTY_PCH = 0x8C176C

SETS = {
    'populated': dict(id=0x4F42, spec=15, spec2=100, spec3=7),
    'zeros': dict(id=0, spec=0, spec2=0, spec3=0),
    'extreme': dict(id=0xFFFF, spec=0x7FFFFFFF, spec2=0x80000000,
                    spec3=0xFFFFFFFF),
}


def build(side, inp, pe, addrs, ctx):
    from machine import BLK_PTR, BLK_LO, Machine, blk_alloc
    BLK_PTR[0] = BLK_LO
    this = blk_alloc(0xD6)           # pre-planted zeros: m_dest 0 pre-state
    oblk = blk_alloc(0x3C)
    iblk = blk_alloc(4)
    xblk = blk_alloc(4)
    yblk = blk_alloc(4)
    zblk = blk_alloc(4)
    m = Machine(side, pe, addrs[side], 'thiscall', this, 0xD6,
                [('id', iblk, 4, 'val'),
                 ('actee', oblk, 4, 'ref'),
                 ('x', xblk, 4, 'val'),
                 ('y', yblk, 4, 'val'),
                 ('z', zblk, 4, 'val')])
    m.uc.mem_write(oblk, struct.pack('<12i', 0x11, 0x22, 0x33, 0x44,
                                     0x55, 0x66, 0x77, 0x88,
                                     0x99, 0xAA, 0xBB, 0xCC))
    for name, blk, val in (('id', iblk, inp['id']), ('x', xblk, inp['spec']),
                           ('y', yblk, inp['spec2']), ('z', zblk, inp['spec3'])):
        m.set_arg(name, 0, struct.pack('<I', val & 0xFFFFFFFF))
    m.add_stub({'name': 'CAIObjectType::ctor11',
                'addr': addrs['ctor11_' + ('orig' if side == 'orig'
                                           else 'ours')],
                'conv': 'thiscall', 'nargs': 11, 'pop': 44,
                'arg_masks': [0] * 12,        # ours' 11 arg values unverified
                'inline_ok': True})
    # exe builds the empty CStrings inline; ours calls the default ctor.
    # Mirror the exe's inline stores so the member pch literals match.
    if side == 'ours':
        m.add_stub({'name': 'CString::ctor-default',
                    'addr': addrs['xz_ours'],
                    'conv': 'thiscall', 'nargs': 0, 'pop': 0,
                    'arg_masks': [0],
                    # Mirror the exe's inline afxEmptyString stores: ours'
                    # real XZ body would write OUR empty literal 0xEB1D94.
                    # action 'store_this' writes through ECX (nargs=0 stub
                    # has no stack args, so plain 'stores' slot-0 is a
                    # silent no-op); the write lands in this+0xC2/0xC6.
                    'action': 'store_this',
                    'stores': [(0, 4, EMPTY_PCH)], 'ret': 'ecx',
                    'inline_ok': True})
    m.add_stub({'name': 'CString::op=(char const*)',
                # exe: SROA'd temp assign; ours: temp teardown (scratch).
                # plain ret: the exe's real member init is inline stores,
                # not this call.
                'addr': addrs['opcs_orig'] if side == 'orig'
                else addrs['opcs_ours'],
                'conv': 'thiscall', 'nargs': 1, 'pop': 4,
                'arg_masks': [0, 0],
                'inline_ok': True})
    # exe-only temp teardown / ours dtor: shape noise.
    m.add_stub({'name': 'CString::dtor',
                'addr': addrs['dtor_' + ('orig' if side == 'orig'
                                         else 'ours')],
                'conv': 'thiscall', 'nargs': 0, 'pop': 0,
                'inline_ok': True})
    # actee copy: callee-choice pair, member copy absorbed (no writes),
    # ret forced 0 both sides (ours' op= returns this, exe's Set void).
    m.add_stub({'name': 'CAIObjectType::copy-assign',
                'addr': addrs['set_orig'] if side == 'orig'
                else addrs['opobj_ours'],
                'conv': 'thiscall', 'nargs': 1, 'pop': 4,
                'arg_masks': [0, 0], 'default': {'ret': 0}})
    return m
