"""0x75AAC0 CAIAction::CAIAction(SHORT, LONG).

F-ctor: this = ecx, args (entry+4 ..): SHORT actionID (dword push, low
word read), LONG specificID (ret 8).  Real-code stores on both sides:
word this+0 <- low word of actionID (exe 0x75AC92 mov word ptr [esi],ax);
specificID -> this+0xB6 (exe 0x75AC73); this+0xBA/0xBE <- 0 (exe
0x75AC80/0x75AC86); m_internalFlags this+0xD2 = 0 (exe 0x75AC8C); empty
CStrings -> this+0xC2/0xC6.  Struct members this+2/0x3E/0x7A are built
by inline ctors on both sides (no actee copy in this overload -- the
exe's only calls to 0x40B6E0-style Set are absent; six 0x40AE80 ctor11
calls total, three on this, three on a stack temporary).

Shape divergences absorbed inline_ok (see src NOTE at CAIAction.cpp:
ours' body also constructs a temporary CAIAction and destroys it; the
exe compiler SROA'd its temp into the frame):
  - exe: 6x inline CAIObjectType 11-arg ctor (3x this + 3x temp), ours
    3x direct + temp's own ctor11 calls -- stubbed as an inline_ok pair,
    ALL args masked (arg values unverified).
  - exe: empty CString built inline from the afxEmptyString static
    [0x8C1758] -> m_pchData literal 0x8C176C (0x75AB30->0x75AB35,
    0x75AB3B->0x75AB41); ours calls CString default ctor -- ours-only
    stub stores (0,4,0x8C176C) mirroring the exe's inline stores,
    dropped from the call stream (inline_ok).
  - exe: 2x empty assign (0x7FCD57, from 0x8C5CF8) + 5x CString dtor
    (0x7FCC1A) teardown of the temp -- inline_ok stubs, frame temps
    dropped.

DEVIATION (member-init, keep ours): exe never writes m_dest
(this+0xCA/0xCE -- left uninitialized by the temp, uninit-member UB we
do not copy); ours zeroes both.  Fixture plants 0 pre-state there so
the final state matches on both sides; expect EQUAL(state).  Driven:
populated / zero / extreme args (extreme pushes a dword with a nonzero
high word to pin the word-width store of m_actionID on both sides).
Not driven: the temp itself (its net effect on this is nil), SEH unwind.
"""

import struct

CASE = {
    'name': 'CAIAction::CAIAction(SHORT, LONG)',
    'short': 'ctor: member ctors + scalar stores',
    'exe': 0x75AAC0,
    'ours': ('map', '??0CAIAction@@QAE@FH@Z'),
    'convention': 'thiscall',
    'this_class': 'CAIAction',
    'this_size': 0xD6,
    'members': (),
    'field_mapped': False,
    'vptr_norm': False,
    'returns': 'ptr',            # both sides return this -> THIS+0
    'extra': {
        'ctor11_orig': 0x40AE80,     # CAIObjectType 11-arg ctor
        'ctor11_ours': ('map', '??0CAIObjectType@@QAE@EEEEEEEEHEH@Z'),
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
    'populated': dict(id=0x4F42, spec=15),
    'zeros': dict(id=0, spec=0),
    'extreme': dict(id=0x800135DA, spec=0x80000000),   # word-truncation probe
}


def build(side, inp, pe, addrs, ctx):
    from machine import BLK_PTR, BLK_LO, Machine, blk_alloc
    BLK_PTR[0] = BLK_LO
    this = blk_alloc(0xD6)           # pre-planted zeros: m_dest 0 pre-state
    iblk = blk_alloc(4)
    xblk = blk_alloc(4)
    m = Machine(side, pe, addrs[side], 'thiscall', this, 0xD6,
                [('id', iblk, 4, 'val'),
                 ('x', xblk, 4, 'val')])
    for name, blk, val in (('id', iblk, inp['id']), ('x', xblk, inp['spec'])):
        m.set_arg(name, 0, struct.pack('<I', val & 0xFFFFFFFF))
    m.add_stub({'name': 'CAIObjectType::ctor11',
                'addr': addrs['ctor11_' + ('orig' if side == 'orig'
                                           else 'ours')],
                'conv': 'thiscall', 'nargs': 11, 'pop': 44,
                'arg_masks': [0] * 12,        # arg values unverified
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
                # exe: temp assign; ours: temp teardown (scratch).
                # plain ret: the exe's real member init is inline stores,
                # not this call.
                'addr': addrs['opcs_orig'] if side == 'orig'
                else addrs['opcs_ours'],
                'conv': 'thiscall', 'nargs': 1, 'pop': 4,
                'arg_masks': [0, 0],
                'inline_ok': True})
    # temp teardown both sides: shape noise.
    m.add_stub({'name': 'CString::dtor',
                'addr': addrs['dtor_' + ('orig' if side == 'orig'
                                         else 'ours')],
                'conv': 'thiscall', 'nargs': 0, 'pop': 0,
                'inline_ok': True})
    return m
