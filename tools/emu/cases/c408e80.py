"""0x408E80 CAIAction::CAIAction(SHORT, const CAIObjectType&, LONG, LONG, LONG).

F-ctor: this = ecx, args (entry+4 ..): SHORT actionID, const CAIObjectType&
actee, LONG specificID, specificID2, specificID3 (ret 0x14).  Real-code
stores on both sides: word this+0 <- actionID; specs -> this+0xB6/0xBA/
0xBE; m_internalFlags this+0xD2 = 0; empty CStrings -> this+0xC2/0xC6.
Struct members this+2/0x3E/0x7A are built by inline ctors; m_acteeID
(this+0x3E) is then assigned from actee through the REAL callees,
unstubbed: exe 0x40B6E0 (CAIObjectType::Set -- the exe's operator= IS
this same function) vs ours ??4CAIObjectType@@QAEAAV0@ABV0@@Z
(operator=; after the operator=-forwards-to-Set fix it runs Set, before
the fix it is the compiler's flat memberwise copy).  The planted actee
carries SubRace=0x22 / Class=0x33 / ClassMask=0x77 / LocationType=0x88
by default so neither side clamps, derives or copies location fields;
sets subff (SubRace=0xFF) and derive (ClassMask=0, Class=1) steer the
clamp 0x40b6f9 and the classmask derivation table 0x40b84b, which a
flat copy cannot reproduce.  With LocationType=0x88 the exe Set leaves
ptCenter/rect untouched; a flat copy drags them in -- so the pre-fix
runs DIFF on the location fields of m_acteeID too.

Fixture: a 0x20 scratch block (not an arg, so not compared) holds a
valid MFC CStringData header + data (nRefs/len/alloc 0, then '\0');
every CAIObjectType name pch -- the actee's own at oblk+0 and the
pre-state of this+2/0x3E/0x7A -- points at its data area, so the real
empty->empty CString name copies (exe 0x7FCD07 / ours CString op=) read
a len-0 header and no-op instead of faulting on the zero-planted pch,
and both sides' name dwords stay equal without strings-lane drops.

Shape divergences absorbed inline_ok (see src NOTE: the exe inlines a
temporary CAIAction that is constructed and immediately destroyed --
compiler SROA'd it into this):
  - exe: 6x inline CAIObjectType 11-arg ctor, ours 3x direct -- stubbed
    as an inline_ok pair, ALL args masked (ours' 11 arg values unverified),
    no stores (the name pre-state plants replace the ctor's inline stores).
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
Driven: populated / zero / extreme scalars; subff and derive steer the
Set-only arms of the actee copy.  Not driven: the inlined temp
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
        'opcs_orig': 0x7FCD57,       # exe: CString::operator=(char const*)
        'opcs_ours': ('map', '??4CString@@QAEAAV0@PBD@Z'),  # ours: temp teardown
        'xz_ours': ('map', '??0CString@@QAE@XZ'),   # ours-only: default ctor
        'release_ours': ('map', '?Release@CString@@AAEXXZ'),  # ours-only hook
        'dtor_orig': 0x7FCC1A,       # exe temp teardown
        'dtor_ours': ('map', '??1CString@@QAE@XZ'),
    },
}

# exe afxEmptyString: [0x8C1758] == 0x8C176C (m_pchData of the shared
# empty CString) -- exe inlines this literal for the this+0xC2/0xC6
# members; ours mirrors the inline stores so the final states match.
EMPTY_PCH = 0x8C176C

SETS = {
    'populated': dict(id=0x4F42, spec=15, spec2=100, spec3=7),
    'zeros': dict(id=0, spec=0, spec2=0, spec3=0),
    'extreme': dict(id=0xFFFF, spec=0x7FFFFFFF, spec2=0x80000000,
                    spec3=0xFFFFFFFF),
    # steer the Set-only arms of the actee copy (exe 0x40B6E0): the clamp
    # (SubRace 0xFF -> 0) and the ClassMask derivation -- a flat memberwise
    # copy cannot reproduce either.
    'subff': dict(id=0, spec=0, spec2=0, spec3=0, sub=0xFF),
    'derive': dict(id=0, spec=0, spec2=0, spec3=0, cls=1, cmask=0),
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
    # Valid shared empty CString: header (nRefs/len/alloc) 12 bytes before
    # the data area.  Not passed as an arg, so the final state never
    # compares it -- only the pch dwords pointing into it do, and those are
    # planted to the same fixture address on both sides.
    nblk = blk_alloc(0x20)
    m.uc.mem_write(nblk + 4, struct.pack('<4i', 0, 0, 0, 0))
    shared_pch = nblk + 0x10
    m.uc.mem_write(oblk, struct.pack('<12i', 0x11, 0x22, 0x33, 0x44,
                                     0x55, 0x66, 0x77, 0x88,
                                     0x99, 0xAA, 0xBB, 0xCC))
    # actee name -> the fixture empty string; steer SubRace (+7) / Class
    # (+8) / ClassMask (+0x18) per set; LocationType stays 0x88.
    m.uc.mem_write(oblk, struct.pack('<I', shared_pch))
    m.uc.mem_write(oblk + 7, struct.pack('<B', inp.get('sub', 0x22)))
    m.uc.mem_write(oblk + 8, struct.pack('<B', inp.get('cls', 0x33)))
    m.uc.mem_write(oblk + 0x18, struct.pack('<I', inp.get('cmask', 0x77)))
    # Pre-state pch of the three CAIObjectType members: the ctor11 stubs
    # do no stores, so this is what the real empty->empty name copies read
    # as the destination.
    for off in (2, 0x3E, 0x7A):
        m.uc.mem_write(this + off, struct.pack('<I', shared_pch))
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
    if side == 'ours':
        # ours-only: CString::Release fires on the empty->empty assign inside
        # ours' op= (compat Assign(len<=0) -> Release -> free the buffer and
        # repoint m_pchData at ours' EmptyData, which would byte-diff the
        # this+0x3E pch dword and drag __imp__free into the machine).  The
        # exe's 0x7FCD07 skips Release entirely for this shape (dest nRefs=0,
        # nLen=0 <= nAllocLength=0 -> no release, no alloc), so stubbing ours'
        # keeps dest pch = shared_pch on both sides.  Content-neutral: the
        # string stays empty with the same len either way.  inline_ok absorbs
        # the calls-lane asymmetry.
        m.add_stub({'name': 'CString::Release',
                    'addr': addrs['release_ours'],
                    'conv': 'thiscall', 'nargs': 0, 'pop': 0,
                    'inline_ok': True})
    # actee copy: REAL callees on both sides, unstubbed (see docstring) --
    # exe 0x40B6E0 Set vs ours' CAIObjectType operator=.
    return m
