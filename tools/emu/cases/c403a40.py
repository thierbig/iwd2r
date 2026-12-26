"""0x403A40 CAIAction::CAIAction (evidence docs/evidence/403A40.md).

Both sides default-construct a CAIAction (no args): three CAIObjectType
members (exe calls 0x40AE80 inline at receivers this+2/+0x3E/+0x7A,
0x403A70/0x403A88/0x403AA1; ours calls the same 11-param ctor COMDAT through
ILTs 0x41C882 etc. -- same literal arg sequence 0,0,-1,0*8 pushed both
sides), then the two CString members get the empty-CString m_pData pointer
(exe copies its static [0x8C1758]=0x8C176C to +0xC2/+0xC6 at 0x403AA6-0x403ABF;
ours runs the real default-ctor chain ILT 0x416176 -> 0x9009A0 -> EmptyData
which stores its own Empty() singleton 0xEA8CDC -- both are own-image spans),
m_actionID takes the file-image word [0x847784] (exe 0x403AC1/0x403AD1;
the file image holds 0x0000 = NO_ACTION, matching ours' literal 0), the
three ints +0xB6/+0xBA/+0xBE and +0xD2 are zeroed, and both CString members
are assigned "" through op=(const char*) (exe 0x7FCD57 at 0x403AE6/0x403AF2,
pushing its "" literal 0x8C5CF8; ours 0x900A30 pushing its "" literal).
Both sides return this.

Fixture notes:
- No stack args; the ctor initializes the whole object, so no this-member
  fixtures.  The this block is zeroed by the harness before entry, so the
  exe's untouched m_dest (+0xCA..0xD1) reads back 0 = ours' deliberate
  zero-init.  Keeping ours' member init is the "never copy UB" rule; the
  extra ours-side stores at +0xCA/+0xCE break store-sequence equality only.
- No strings lane: the only member-string stores are the two empty-CString
  m_pData pointers, both own-image and normalized to 0 by vptr_norm (both
  lanes then read "" if ever read -- exe 0x8C176C first byte 0x00, ours
  Empty() first byte 0x00, verified).  A strings lane would flag the
  m_pData store itself as one-side-wrote (c40a280 precedent).
- Stub waivers, none hiding a ported-logic diff:
  - CAIObjectType::CAIObjectType(BYTE*8,int,BYTE,int) stubbed BOTH sides
    (exe 0x40AE80 / ours ??0CAIObjectType@@QAE@EEEEEEEEHEH@Z): the member
    ctor is its own row family; here only its (this, args) call shape is
    compared -- 11 identical literals pushed both sides.  Not inline_ok:
    the three calls compare in full.  Stubbing avoids the exe ctor's
    internal op= / jump-table machinery, which ours expresses differently
    (our ctor sets the fields directly).
  - CString::operator=(const char*) stubbed BOTH sides (exe 0x7FCD57 /
    ours ??4CString@@QAEAAV0@PBD@Z) with action 'assign_ecx', deref
    False: the pushed value IS the char* (no CString temp), both
    implementations store an own-image pointer through ECX (normalized to
    0 by vptr_norm).  arg_cstr [None, True] derefs the pushed char* per
    side so the recorded arg compares the honest string content: both
    read "" (exe 0x8C5CF8 is 8 zero bytes, ours' "" literal first byte
    0x00, verified).
  - ours-only @__security_check_cookie@4 inline_ok (our /GS; absent in
    VC6).  The stub engine always writes EAX=ret, and our epilogue
    computes the return value (mov eax, ebx) BEFORE the cookie call --
    so the stub hands back this to keep the ABI honest (EAX unchanged
    across the check).
- Expected verdict EQUAL(state), not EQUAL: store ORDER differs (ours
  zero-inits m_dest +0xCA/+0xCE after the strings; the exe never touches
  them) plus the two own-image m_pData stores land at different points in
  the sequence.  Final kept state is identical.
"""

CASE = {
    'name': 'CAIAction::CAIAction',
    'short': 'CAIAction::ctor: default-construct the action object',
    'exe': 0x403A40,
    'ours': ('map', '??0CAIAction@@QAE@XZ'),
    'convention': 'thiscall',
    'this_class': 'CAIAction',
    'this_size': 0xD6,           # exe sizeof, pinned by src/CAIAction.h static_asserts
    'members': (),               # ctor writes the whole object; no per-member fixtures
    'field_mapped': False,
    # the empty-CString m_pData pointers stored into +0xC2/+0xC6 are
    # own-image spans on both sides (exe static 0x8C176C vs ours Empty()
    # 0xEA8CDC); norm zeroes them.  CAIAction itself has no vtable.
    'vptr_norm': True,
    'extra': {
        'objctor_orig': 0x40AE80,   # frozen: exe CAIObjectType 11-param ctor
        'objctor_ours': ('map', '??0CAIObjectType@@QAE@EEEEEEEEHEH@Z'),
        'assign_orig': 0x7FCD57,    # exe CString::operator=(const char*)
        'assign_ours': ('map', '??4CString@@QAEAAV0@PBD@Z'),
        'secchk_ours': ('map', '@__security_check_cookie@4'),
    },
    'returns': 'ptr',       # both sides return this (mov eax, e<this>)
}


def build(side, inp, pe, addrs, ctx):
    from machine import BLK_PTR, BLK_LO, Machine, blk_alloc
    BLK_PTR[0] = BLK_LO                    # same block addresses both sides

    size = max(CASE['this_size'], ctx.get('our_end') or 0)
    this = blk_alloc(size)
    m = Machine(side, pe, addrs[side], 'thiscall', this, CASE['this_size'],
                [])

    def stub(name, addr, conv, nargs, pop, masks=None, **kw):
        d = {'name': name, 'kind': 'code', 'addr': addr, 'conv': conv,
             'nargs': nargs, 'pop': pop}
        if masks is not None:
            d['arg_masks'] = masks
        d.update(kw)
        m.add_stub(d)

    which = 'orig' if side == 'orig' else 'ours'
    stub('CAIObjectType::ctor', addrs['objctor_' + which], 'thiscall',
         11, 44, default={'ret': 0})
    stub('CString::op=char', addrs['assign_' + which], 'thiscall', 1, 4,
         action='assign_ecx', deref=False, arg_cstr=[None, True])
    if side == 'ours':
        # EAX must survive the cookie check: our epilogue computes the
        # return (mov eax, ebx) BEFORE call @__security_check_cookie@4
        # and never reloads it, but the stub engine always writes EAX=ret
        # -- so hand back this explicitly.
        stub('@__security_check_cookie@4', addrs['secchk_ours'], 'cdecl',
             0, 0, default={'ret': this}, inline_ok=True)
    return m


SETS = {
    # single arm: the default ctor has no branches -- the 0xff compares in
    # the inlined CAIObjectType members are inside the stubbed callee.
    'plain': dict(),
}
