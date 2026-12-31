"""0x5BCE50 CAIAction::CAIAction(SHORT, const CAIObjectType&, const CString&,
LONG, LONG) (ours ??0CAIAction@@QAE@FABVCAIObjectType@@ABVCString@@HH@Z;
thiscall ret 0x14 = 5 stack dwords: actionID / &actee / &string1 /
specificID / specificID2; both sides return this).

exe (annotate.py /tmp/task203w86/5BCE50.txt): SEH frame (fs:[0] TIB stores,
dropped), then the full construction is spelled INLINE: six CAIObjectType
11-param ctor calls 0x40AE80 @0x5bce85/0x5bcea2/0x5bcebe on receivers
this+2/+0x3E/+0x7A and @0x5bcef2/0x5bcf0f/0x5bcf2f on the DEAD TEMP's
members (the documented `if (1) { CAIAction action; }` quirk -- ours has
the NOTE at src/CAIAction.cpp:236 and reproduces it by calling its real
default ctor ??0CAIAction@@QAE@XZ for the stack temp); the temp's strings
are assigned "" through op=(const char*) 0x7FCD57 @0x5bcf7c/0x5bcf8d
(pushing literal 0x8C5CF8); the temp is torn down by five CString_Destruct
0x7FCC1A calls @0x5bcfa8-0x5bcff2 (its 3 CAIObjectType name strings + its
2 CString members); then m_acteeID = actee through CAIObjectType
operator= 0x40B6E0 @0x5bd00c (ecx = this+0x3E, actee ref pushed); the
argument string is copied into a stack temp by CString_Construct 0x7FC98F
@0x5bd020 and CAIAction::SetString1 0x41CD60 @0x5bd027 stores it into
m_string1 (+0xC2); finally the scalars: m_actionID word (+0) @0x5bd009
(before the Set call), m_specificID2 (+0xBA) @0x5bd03a, m_specificID
(+0xB6) @0x5bd047, and m_specificID3/m_internalFlags (+0xBE/+0xD2) = 0.
Ours src/CAIAction.cpp:233 spells the same members in a different order
(spec1 then spec2 instead of exe's spec2 then spec1) and reaches m_string1
through its own ?SetString1@CAIAction@@QAEXVCString@@@Z and m_acteeID
through its own ??4CAIObjectType@@QAEAAV0@ABV0@@Z (CAIAction.obj) -- both
callee CALLs are symmetric (thiscall 1 stack arg each).

Fixture: this block; an actee block (0x3C bytes, sizeof CAIObjectType,
same dwords planted both sides) whose address is the pushed actee ref; a
CString arg slot holding the data pointer of a planted CStringData blob
(refcount 1, length, 0x40 flag, bytes, NUL -- c409090 idiom);
specificID/specificID2 as 4-byte val blocks.  actionID is written as a
clean dword; the exe reads its low word.

Stub waivers, none hiding a ported-logic diff:
- CAIObjectType 11-param ctor stubbed BOTH sides (exe 0x40AE80 / ours
  ??0CAIObjectType@@QAE@EEEEEEEEHEH@Z), NOT inline_ok: the 6-vs-6 call
  stream matches in order (3 on this, then 3 on the dead temp -- ours'
  implicit member inits run before the body, exe inlines them first
  too).  arg_masks[0]=0 hides the per-side stack/temp receiver
  addresses; the 11 literal args compare in full (c403a40 recipe).
  Stubbing leaves the members sentinel on both sides.
- CAIObjectType operator= stubbed BOTH sides (exe 0x40B6E0 / ours
  ??4CAIObjectType@@QAEAAV0@ABV0@@Z), NOT inline_ok, action-less
  default ret 0, full arg masks (receiver this+0x3E and the actee ref
  land at identical addresses both sides): the 1-vs-1 m_acteeID call
  compares honestly; the copy body itself is CAIObjectType (Bart-lane)
  code this row does not own, and both sides leave m_acteeID sentinel.
- op=(const char*) stubbed BOTH sides (exe 0x7FCD57 / ours
  ??4CString@@QAEAAV0@PBD@Z) with action assign_ecx deref False +
  arg_cstr [None, True]: the 2-vs-2 dead-temp "" assigns compare their
  honest string content ("" both sides); receiver masked (stack temp).
- CString copy ctor stubbed BOTH sides (exe 0x7FC98F / ours
  ??0CString@@QAE@ABV0@@Z) with assign_ecx deref True, inline_ok:
  by-value SetString1 callers build the temp copy on both sides, but the
  compiler may inline it on ours -- count hidden; the copy still runs
  (temp.m_pchData = string1.m_pchData; stack slots on both sides).  The
  receiver (the stack temp) is masked; the SOURCE compares ('arg:string1'
  = the pushed &string1): a copy taken from another argument is a DIFF.
- CAIAction::SetString1 stubbed BOTH sides (exe 0x41CD60 / ours
  ?SetString1@CAIAction@@QAEXVCString@@@Z) by the case's own action,
  NOT inline_ok: the receiver is the CAIAction on both sides (exe
  0x5BD025 mov ecx,esi, then 0x41CD7A add ecx,0xC2 inside), the pushed
  by-value CString is its one dword m_pchData (= the planted blob's data,
  identical both sides) -- both compare in full.  The action stores that
  dword at this+0xC2 (m_string1) and records it.  Until task 260 this
  stub was assign_ecx, which stored the dword at this+0 THROUGH ECX:
  both sides ended with m_string1 untouched and the m_actionID word
  buried under the data pointer, so no set could see a wrong m_actionID.
- ours' extra kept writes: +0xCA/+0xCE = 0 (m_dest).  Ours member-inits
  CPoint() (ATL: x = y = 0); the exe's MFC CPoint() leaves m_dest
  whatever the allocation held (0x5BCE50-0x5BD06B never stores +0xCA).
  Kept on purpose (member init, no player-visible effect) -- it is the
  reason the write streams differ beyond the spec1/spec2 order.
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
default-ctor chain); norm zeroes them.  m_string1 (+0xC2) holds the planted
blob's data pointer (block, same address both sides) -- compared
un-normalized.

Expected verdict EQUAL(state), not EQUAL: the scalar store ORDER differs
(exe spec2 before spec1; ours spec1 then spec2) like c403a40/c5bc220; the
final kept state is identical.  Sets drive actionID, the string and both
specificID scalars from the arguments (four arms: varied, all-zero,
negative, high-word actionID; s1 != s2 in every arm) so no store can pass
as a constant.  'aid-hiword' passes 0xBEEF0080: only its low word may be
stored (exe 0x5BD009 mov WORD PTR [esi],ax; ours 0x4A0FA8), so a dword
store or a sign-extending one that reaches +2 is a DIFF.

Task 260 re-read (0x5BCE50-0x5BD06B vs src/CAIAction.cpp:233-247 and ours
0x4A0EA0-0x4A1070): no code difference.
"""
import struct

CASE = {
    'name': 'CAIAction::CAIAction',
    'short': 'ctor(SHORT, CAIObjectType&, CString&, LONG, LONG): dead temp '
             '+ operator= + SetString1 + scalars',
    'exe': 0x5BCE50,
    'ours': ('map', '??0CAIAction@@QAE@FABVCAIObjectType@@ABVCString@@HH@Z'),
    'convention': 'thiscall',
    'this_class': 'CAIAction',
    'this_size': 0xD6,           # exe sizeof, pinned by src/CAIAction.h static_asserts
    'members': (),
    'field_mapped': False,
    'vptr_norm': True,
    'extra': {
        'objctor_orig': 0x40AE80,   # frozen: exe CAIObjectType 11-param ctor
        'objctor_ours': ('map', '??0CAIObjectType@@QAE@EEEEEEEEHEH@Z'),
        'opactee_orig': 0x40B6E0,   # exe CAIObjectType::operator=
        'opactee_ours': ('map', '??4CAIObjectType@@QAEAAV0@ABV0@@Z'),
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
    actee = blk_alloc(0x3C)                # sizeof CAIObjectType
    cstr = blk_alloc(4)
    s1 = blk_alloc(4)
    s2 = blk_alloc(4)
    m = Machine(side, pe, addrs[side], 'thiscall', this, size, [
        ('actionID', aid, 4, 'val'),
        ('actee', actee, 0x3C, 'ref'),
        ('string1', cstr, 4, 'ref'),
        ('specificID', s1, 4, 'val'),
        ('specificID2', s2, 4, 'val')])

    data = inp['name'].encode()
    blob = blk_alloc(0x1000)
    m.uc.mem_write(blob, struct.pack('<iii', 1, len(data), 0x40)
                   + data + b'\0')
    m.uc.mem_write(blob + 12 + len(data) + 1, bytes(0x100))
    m.uc.mem_write(cstr, struct.pack('<I', blob + 12))
    # actee payload: same recognizable dwords both sides (the operator=
    # stub is action-less, so this feeds only the recorded pushed ref)
    m.uc.mem_write(actee, struct.pack('<15i', *range(0x11, 0x20)))
    m.uc.mem_write(aid, struct.pack('<I', inp['aid'] & 0xFFFFFFFF))
    m.uc.mem_write(s1, struct.pack('<i', inp['s1']))
    m.uc.mem_write(s2, struct.pack('<i', inp['s2']))

    def stub(name, addr, conv, nargs, pop, masks=None, **kw):
        d = {'name': name, 'kind': 'code', 'addr': addr, 'conv': conv,
             'nargs': nargs, 'pop': pop}
        if masks is not None:
            d['arg_masks'] = masks
        d.update(kw)
        m.add_stub(d)

    which = 'orig' if side == 'orig' else 'ours'
    stub('CAIObjectType::ctor', addrs['objctor_' + which], 'thiscall',
         11, 44, masks=[0] + [0xFFFFFFFF] * 11, default={'ret': 0})
    stub('CAIObjectType::op=', addrs['opactee_' + which], 'thiscall',
         1, 4, masks=[0xFFFFFFFF, 0xFFFFFFFF], default={'ret': 0})
    stub('CString::op=char', addrs['assign_' + which], 'thiscall', 1, 4,
         action='assign_ecx', deref=False, arg_cstr=[None, True],
         masks=[0, 0xFFFFFFFF])
    stub('CString::copy', addrs['cc_' + which], 'thiscall', 1, 4,
         action='assign_ecx', deref=True, masks=[0, 0xFFFFFFFF], inline_ok=True)

    def setstr(mach, raw):
        # CAIAction::SetString1(CString by value): raw[0] = the CAIAction,
        # raw[1] = the copy's m_pchData.  m_string1 = string.
        mach.uc.mem_write(raw[0] + 0xC2, struct.pack('<I', raw[1]))
        mach._rec_write(raw[0] + 0xC2, 4, raw[1])
        return raw[0], mach._rec_args({'arg_masks': [0xFFFFFFFF, 0xFFFFFFFF]},
                                      raw)
    stub('SetString1', addrs['setstr_' + which], 'thiscall', 1, 4,
         action=setstr)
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
    # actionID, string and both specificID scalars come from the
    # arguments, s1 != s2 in every arm; no store can pass as a constant.
    'plain': dict(aid=0x80, name='Fireball', s1=5, s2=0x2A),
    'zeroes': dict(aid=0, name='', s1=0, s2=0),
    'negatives': dict(aid=0xFFFF, name='Cry', s1=-1, s2=-5),
    # the high word of the actionID argument must not reach m_acteeID
    'aid-hiword': dict(aid=0xBEEF0080, name='X', s1=0x10203040,
                       s2=0x50607080),
}
