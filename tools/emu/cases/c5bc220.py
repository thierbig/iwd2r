"""0x5BC220 CAIAction::CAIAction(SHORT, const CString&, CPoint, LONG, LONG)
(ours ??0CAIAction@@QAE@FABVCString@@VCPoint@@HH@Z; thiscall ret 0x18 = 6
stack dwords: actionID / &string1 / CPoint by value (x, y) / specificID /
specificID2; both sides return this).

exe (annotate.py /tmp/task203w86/5BC220.txt): SEH frame (fs:[0] TIB stores,
dropped), then the full construction is spelled INLINE: six CAIObjectType
11-param ctor calls 0x40AE80 @0x5bc254/0x5bc26f/0x5bc28b on receivers
this+2/+0x3E/+0x7A and @0x5bc2bf/0x5bc2dc/0x5bc2fc on the DEAD TEMP's
members (the documented `if (1) { CAIAction action; }` quirk -- ours has
the NOTE at src/CAIAction.cpp:254 and reproduces it by calling its real
default ctor ??0CAIAction@@QAE@XZ for the stack temp); the two CString
members get the empty m_pData copied from its static [0x8C1758] inline;
the temp's two strings are assigned "" through op=(const char*) 0x7FCD57
@0x5bc349/0x5bc35a (pushing literal 0x8C5CF8); the temp is torn down by
five CString_Destruct 0x7FCC1A calls @0x5bc375-0x5bc3bf (its 3
CAIObjectType name strings + its 2 CString members); then the argument
string is copied into a stack temp by CString_Construct 0x7FC98F
@0x5bc3de and CAIAction::SetString1 0x41CD60 @0x5bc3e5 stores it into
m_string1 (+0xC2); finally the scalars: m_actionID word (+0), m_dest
(+0xCA/+0xCE), m_specificID (+0xB6), m_specificID2 (+0xBA), and
m_specificID3/m_internalFlags (+0xBE/+0xD2) = 0.  Ours
src/CAIAction.cpp:250 spells the same members in a different order
(dest, spec3, flags, spec2, spec1) and reaches m_string1 through its own
?SetString1@CAIAction@@QAEXVCString@@@Z -- so the SetString1 CALL itself
is symmetric (thiscall 1 arg, by-value CString = one pushed dword).

Fixture: this block; a CString arg slot holding the data pointer of a
planted CStringData blob (refcount 1, length, 0x40 flag, bytes, NUL --
c409090 idiom); pt/specificID/specificID2 as 4-byte val blocks (CPoint by
value is two pushes: pt_x/pt_y, same ascending x,y layout as the exe's
8-byte move).  actionID is masked at its declared SHORT width by writing
a clean dword.

Stub waivers, none hiding a ported-logic diff:
- CAIObjectType 11-param ctor runs REAL on both sides (exe 0x40AE80,
  inlined at each of its six call sites; ours
  ??0CAIObjectType@@QAE@EEEEEEEEHEH@Z, called three times from the body
  and three more through the real default ctor of the dead temp): what
  it stores into this's three members (+2/+0x3E/+0x7A) compares in the
  final state.  Until task 260 it was a stub with the 11 literal args
  (0, 0, -1, 0*8) compared in full, so nothing the ctor writes was
  ever looked at.
- op=(const char*) stubbed BOTH sides (exe 0x7FCD57 / ours
  ??4CString@@QAEAAV0@PBD@Z) with action assign_ecx deref False +
  arg_cstr [None, True]: the 2-vs-2 dead-temp "" assigns compare their
  honest string content ("" both sides); receiver masked (stack temp).
- CString copy ctor stubbed BOTH sides (exe 0x7FC98F / ours
  ??0CString@@QAE@ABV0@@Z) with assign_ecx deref True, inline_ok:
  by-value SetString1 callers build the temp copy on both sides, but the
  compiler may inline it on ours -- count hidden; the copy still runs
  (temp.m_pchData = string1.m_pchData; stack slots on both sides).
- CAIAction::SetString1 stubbed BOTH sides (exe 0x41CD60 / ours
  ?SetString1@CAIAction@@QAEXVCString@@@Z) with assign_ecx deref False,
  NOT inline_ok: the one compared string call -- receiver this+0xC2 and
  the pushed by-value CString pointer (= the planted blob, identical
  both sides) compare in full, and the stub's write puts m_string1 = the
  shared blob pointer into the write lane on both sides.
- CString dtor stubbed BOTH sides (exe 0x7FCC1A / ours ??1CString@@QAE@XZ)
  no-op inline_ok: the exe fires 5 (dead temp), ours fires 2 through its
  real ??1CAIAction -- count differs, and the exe's destructs run on
  stubbed-sentinel data that must not be freed.
- ours-only: ??1CAIObjectType@@QAE@XZ no-op inline_ok (the dead temp's
  real dtor destroys sentinel members; the exe inlined this cleanup into
  its five CString_Destruct calls) and @__security_check_cookie@4
  (our /GS; absent in VC6) with ret=this so the epilogue-computed EAX
  survives the check (c403a40 recipe).

vptr_norm: the +0xC6 empty-CString m_pData stores are own-image spans on
both sides (exe static 0x8C176C vs ours Empty() 0xEA8CDC, via ours' real
default-ctor chain); norm zeroes them.  m_string1 holds the planted blob
pointer (heap block, same address both sides) -- compared un-normalized.

Expected verdict EQUAL(state), not EQUAL: the scalar store ORDER differs
(exe dest, spec1, spec2, spec3, flags vs ours dest, spec3, flags, spec2,
spec1) like c403a40; the final kept state is identical.  Sets drive every
scalar and the string from the arguments (three arms: varied, all-zero,
negative/word-wrapping) so no store can pass as a constant.

The a5 arms run the same three inputs over an object filled with 0xA5
after the snapshot (operator new hands out whatever the heap held).
There the stores of 0 show in the final state: m_specificID3 +0xBE
(exe 0x5bc419), m_internalFlags +0xD2 (0x5bc41f), the empty m_string2
pointer +0xC6, and in each CAIObjectType m_nEnemyAlly..m_nAlignment,
m_nLocationType and m_SpecialCase[5]; on the zeroed block none of them
could be told from a store ours drops.  One kept difference is planted
away: our CPoint/CRect default ctors zero m_ptCenter (+0x20) and m_rect
(+0x2C) of each CAIObjectType where the exe's ctor leaves the bytes
alone (compat/mfc_geometry.h), so those 24 bytes per object start at 0
on both sides.  m_nRadius (+0x28) is written by neither side and stays
0xA5.  Still behind stubs: op=(const char*), the CString copy ctor,
SetString1 (own case c41cd60) and the destructors.
"""
import struct

CASE = {
    'name': 'CAIAction::CAIAction',
    'short': 'ctor(SHORT, CString&, CPoint, LONG, LONG): dead temp + '
             'SetString1 + scalars',
    'exe': 0x5BC220,
    'ours': ('map', '??0CAIAction@@QAE@FABVCString@@VCPoint@@HH@Z'),
    'convention': 'thiscall',
    'this_class': 'CAIAction',
    'this_size': 0xD6,           # exe sizeof, pinned by src/CAIAction.h static_asserts
    'members': (),
    'field_mapped': False,
    'vptr_norm': True,
    'extra': {
        'assign_orig': 0x7FCD57,    # exe CString::operator=(const char*)
        'assign_ours': ('map', '??4CString@@QAEAAV0@PBD@Z'),
        'cc_orig': 0x7FC98F,        # exe CString copy ctor (SetString1 temp)
        'cc_ours': ('map', '??0CString@@QAE@ABV0@@Z'),
        'setstr_orig': 0x41CD60,    # exe CAIAction::SetString1(CString)
        'setstr_ours': ('map', '?SetString1@CAIAction@@QAEXVCString@@@Z'),
        'dtor_orig': 0x7FCC1A,      # exe CString_Destruct
        'dtor_ours': ('map', '??1CString@@QAE@XZ'),
        'objdtor_ours': ('map', '??1CAIObjectType@@QAE@XZ'),
        'secchk_ours': ('map', '@__security_check_cookie@4'),
    },
    'returns': 'ptr',       # both sides return this
}


def build(side, inp, pe, addrs, ctx):
    from machine import BLK_LO, BLK_PTR, Machine, blk_alloc
    BLK_PTR[0] = BLK_LO                    # same block addresses both sides

    size = max(CASE['this_size'], ctx.get('our_end') or 0)
    this = blk_alloc(size)
    aid = blk_alloc(4)
    cstr = blk_alloc(4)
    pt = blk_alloc(8)
    s1 = blk_alloc(4)
    s2 = blk_alloc(4)
    m = Machine(side, pe, addrs[side], 'thiscall', this, size, [
        ('actionID', aid, 4, 'val'),
        ('string1', cstr, 4, 'ref'),
        ('pt_x', pt, 4, 'val'),            # CPoint by value = x, y pushes
        ('pt_y', pt + 4, 4, 'val'),
        ('specificID', s1, 4, 'val'),
        ('specificID2', s2, 4, 'val')])

    data = inp['name'].encode()
    blob = blk_alloc(0x1000)
    m.uc.mem_write(blob, struct.pack('<iii', 1, len(data), 0x40)
                   + data + b'\0')
    m.uc.mem_write(blob + 12 + len(data) + 1, bytes(0x100))
    m.uc.mem_write(cstr, struct.pack('<I', blob + 12))
    m.uc.mem_write(aid, struct.pack('<I', inp['aid'] & 0xFFFFFFFF))
    m.uc.mem_write(pt, struct.pack('<ii', inp['x'], inp['y']))
    m.uc.mem_write(s1, struct.pack('<i', inp['s1']))
    m.uc.mem_write(s2, struct.pack('<i', inp['s2']))
    if inp.get('a5'):
        # the object comes from operator new: a byte no ctor writes keeps
        # what the heap held.  Filled after Machine() took its snapshot, so
        # the snapshot is taken again -- else a store of 0 (m_specificID3,
        # m_internalFlags, the two empty m_string pointers) over the zeroed
        # block cannot be told from a store ours drops.
        m.uc.mem_write(this, b'\xa5' * size)
        # the three embedded CAIObjectType (+2/+0x3E/+0x7A) start their
        # m_ptCenter (+0x20, 8 bytes) and m_rect (+0x2C, 16 bytes) at 0 on
        # ours only: our CPoint/CRect default ctors zero where the exe's
        # ctor leaves the bytes alone (compat/mfc_geometry.h, kept).
        # Planted 0 on both sides so those stores are not a difference;
        # every other byte (m_nRadius +0x28 included) stays 0xA5.
        for base in (2, 0x3E, 0x7A):
            m.uc.mem_write(this + base + 0x20, b'\0' * 8)
            m.uc.mem_write(this + base + 0x2C, b'\0' * 16)
        m.this_init = bytes(m.uc.mem_read(m.this_addr, m.this_size))

    def stub(name, addr, conv, nargs, pop, masks=None, **kw):
        d = {'name': name, 'kind': 'code', 'addr': addr, 'conv': conv,
             'nargs': nargs, 'pop': pop}
        if masks is not None:
            d['arg_masks'] = masks
        d.update(kw)
        m.add_stub(d)

    which = 'orig' if side == 'orig' else 'ours'
    stub('CString::op=char', addrs['assign_' + which], 'thiscall', 1, 4,
         action='assign_ecx', deref=False, arg_cstr=[None, True],
         masks=[0, 0xFFFFFFFF])
    stub('CString::copy', addrs['cc_' + which], 'thiscall', 1, 4,
         action='assign_ecx', deref=True, masks=[0, 0], inline_ok=True)
    stub('SetString1', addrs['setstr_' + which], 'thiscall', 1, 4,
         action='assign_ecx', deref=False,
         masks=[0xFFFFFFFF, 0xFFFFFFFF])
    stub('CString::dtor', addrs['dtor_' + which], 'thiscall', 0, 0,
         default={'ret': 0}, inline_ok=True)
    if side == 'ours':
        stub('CAIObjectType::dtor', addrs['objdtor_ours'], 'thiscall',
             0, 0, default={'ret': 0}, inline_ok=True)
        # EAX must survive the cookie check (c403a40): our epilogue
        # computes the return before the call and never reloads it.
        stub('@__security_check_cookie@4', addrs['secchk_ours'], 'cdecl',
             0, 0, default={'ret': this}, inline_ok=True)
    return m


SETS = {
    # every scalar and the string come from the arguments; no store can
    # pass as a constant across the three arms.
    'plain': dict(aid=0x80, name='Fireball', x=13, y=-7, s1=5, s2=0x2A),
    'zeroes': dict(aid=0, name='', x=0, y=0, s1=0, s2=0),
    'negatives': dict(aid=0xFFFF, name='Cry', x=-1, y=-2, s1=-1, s2=-5),
    # the same over a 0xA5-filled object: the zero stores and the empty
    # m_string2 pointer show in the final state
    'a5': dict(aid=0x80, name='Fireball', x=13, y=-7, s1=5, s2=0x2A, a5=1),
    'a5-zeroes': dict(aid=0, name='', x=0, y=0, s1=0, s2=0, a5=1),
    'a5-negatives': dict(aid=0xFFFF, name='Cry', x=-1, y=-2, s1=-1, s2=-5, a5=1),
}
