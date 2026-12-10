"""0x40A280 CAIIdList::CAIIdList(CResRef) (evidence docs/evidence/40A280.md).

Both sides: default-construct the CResHelper<CResText, 1008> base (pRes = 0,
bLoading = 0, cResRef = empty), zero m_fileName/m_idList/m_faster/m_pIdArray/
m_nArray, then SetResRef(&arg, 1, 1) and tail-call LoadList(0).  SetResRef:
identical-to-current fast path skips everything; else the pRes == 0 cancel
block is skipped (the ctor always has pRes == 0 here); else arg != "" picks
GetResObject(&arg, 0x3f0, 1) through g_pChitin+0x542 -- NULL back -> the
empty arm (pRes stays 0, cResRef reset to ""), a resource back -> pRes = it,
bLoading = 1, CRes::Request(pRes), cResRef = arg through the two-arg op=.

Sets drive every reachable arm: the all-zero arg (exe's two inline dword
compares both pass -> the identical-to-empty fast path straight to the tail
LoadList), a non-empty arg with GetResObject -> NULL (empty arm) and -> a
fake CRes (success arm), and a dword0-zero/dword1-junk arg that passes exe's
first compare but fails its second (both compares exercised -> the
not-identical fall-through; ours' byte-compare op!=/op==("") mismatch at
byte 4 and reach the same arms).

Fixture notes:
- The by-value CResRef arg is two 4-byte pushes (lowest address = dword 0),
  passed as 'val' blocks -- no fixture writes beyond that.
- No this-member fixtures: the ctor initializes the whole object.  CASE
  ['members'] lists the five direct members only so class_layout cross-
  checks our /* 00xx */ annotations against the PDB on every run; the
  template-base members (bLoading 0x4, pRes 0x8, cResRef 0xC) are NOT
  listed -- exe_offsets_dir cannot walk the CResHelper base (c792fb0
  precedent) -- and need no fixtures either since the ctor writes them.
- GetResObject never dereferences the returned NULL/fake pointer here (the
  ctor only stores it), so the fake resource is an unread 0x20 block; the
  chitin block exists so the g_pChitin load and the +0x542 subobject stay
  mapped (same block address both sides).
- Stub waivers, none hiding a ported-logic diff:
  - exe INLINES CResHelper<CResText, 1008>::SetResRef into the ctor; ours
    runs the out-of-line COMDAT (0x59ED90).  Standing c52f760 waiver: same
    writes, verified arm-for-arm against the exe inline flow (fast path
    op!=, pRes guard, op==(cResRef,"")+bLoading guard -> CancelRequest,
    arg != "" -> GetResObject 0x3f0/1 -> pRes/bLoading=1/Request, two-arg
    op=, empty arm pRes=0 + op=("")).  CResRef ops run REAL both sides:
    ours' default ctor (0x6EBCF0) and op=(PBD) (0x6EBDF0) are one 8-byte
    zero movq like the exe's (0x78A960 / copy from the 8-zero static
    0x8C5CF8), op=(CResRef&) (0x6EBD00) copies exactly two dwords like the
    exe's 0x78AC30.
  - CRes::Request stubbed BOTH sides (exe 0x77E610 / ours CRes::Request
    COMDAT reached through our inline SetResRef's thunk): the shared leaf
    below both SetResRef shapes; writes nothing, returns 0.
  - CRes::CancelRequest stubbed BOTH sides as insurance (0 args): NOT
    driven -- the ctor's pRes is 0 at entry on both sides, so the guard
    always skips the cancel block.
  - CAIIdList::LoadList(BOOL) stubbed BOTH sides (its own row): the tail
    call's (this, 0) args compare in full.
  - ours-only @__security_check_cookie@4 inline_ok (our /GS; absent in
    VC6).  It checks the frame cookie and returns nothing, but the stub
    engine always writes EAX, and our epilogue computes the return value
    (mov eax, ebx) BEFORE the cookie call -- so the stub hands back this
    to keep the ABI honest (EAX unchanged across the check).
- Expected verdict EQUAL(state), not EQUAL: store ORDER differs -- ours
  writes the class vptr (0xC43ABC) just after the base init, the exe
  writes its vtable 0x847C24 last (0x40A2EF, after m_idList).  vptr_norm
  zeroes both image-span vptr writes, so the final kept state is identical.
"""

import struct

CASE = {
    'name': 'CAIIdList::CAIIdList',
    'short': 'CAIIdList::ctor',
    'exe': 0x40A280,
    'ours': ('map', '??0CAIIdList@@QAE@VCResRef@@@Z'),
    'convention': 'thiscall',
    'this_class': 'CAIIdList',
    'this_size': 0x40,
    'members': ('m_fileName', 'm_idList', 'm_faster', 'm_pIdArray',
                'm_nArray'),
    'field_mapped': False,
    # ctors store their OWN image's vtable (0x847C24/0x847C28 exe vs ours'
    # live vtables) plus the empty-CString static ptr into m_fileName --
    # all own-image-span values the two images can never agree on.  norm
    # zeroes them; the comparison still asks "was an own-image pointer
    # stored at 0 / 0x14 / 0x18" and the store ORDER still differs (ours'
    # class vptr lands mid-ctor, the exe's last at 0x40A2EF), so this row
    # lands EQUAL(state), not EQUAL.
    'vptr_norm': True,
    'extra': {
        'gchitin_orig': 0x8CF6D8,
        'gchitin_ours': ('map', 'g_pChitin'),
        'loadlist_orig': 0x40A4D0,      # frozen: CAIIdList::LoadList(BOOL)
        'loadlist_ours': ('map', '?LoadList@CAIIdList@@QAEXH@Z'),
        'gro_orig': 0x786DF0,           # frozen: CDimm::GetResObject
        'gro_ours': ('map',
                     '?GetResObject@CDimm@@QAEPAVCRes@@ABVCResRef@@GH@Z'),
        'req_orig': 0x77E610,           # frozen: CRes::Request
        'req_ours': ('map', '?Request@CRes@@QAEHXZ'),
        'cancel_orig': 0x77E370,        # frozen: CRes::CancelRequest
        'cancel_ours': ('map', '?CancelRequest@CRes@@QAEHXZ'),
        'secchk_ours': ('map', '@__security_check_cookie@4'),
    },
    'returns': 'ptr',       # both sides return this (mov eax, e<this>)
}


def build(side, inp, pe, addrs, ctx):
    import layout
    from machine import BLK_LO, BLK_PTR, Machine, blk_alloc
    BLK_PTR[0] = BLK_LO                    # same block addresses both sides

    size = max(CASE['this_size'], ctx.get('our_end') or 0)
    this = blk_alloc(size)
    chitin = blk_alloc(0x400)
    fakeres = blk_alloc(0x20)              # non-NULL pRes pointee (unread)

    # by-value CResRef arg = two 4-byte pushes (lowest address = dword 0)
    a0 = blk_alloc(4)
    a1 = blk_alloc(4)
    m = Machine(side, pe, addrs[side], 'thiscall', this, CASE['this_size'],
                [('id0', a0, 4, 'val'), ('id1', a1, 4, 'val')])
    m.set_arg('id0', 0, struct.pack('<I', inp['d0']))
    m.set_arg('id1', 0, struct.pack('<I', inp['d1']))

    # GetResObject reads CDimm at g_pChitin+0x542 on BOTH sides (the stub
    # only records the pointer, but keep the subobject mapped either way).
    m.uc.mem_write(addrs['gchitin_' + side], struct.pack('<I', chitin))

    def stub(name, addr, conv, nargs, pop, masks=None, **kw):
        d = {'name': name, 'kind': 'code', 'addr': addr, 'conv': conv,
             'nargs': nargs, 'pop': pop}
        if masks is not None:
            d['arg_masks'] = masks
        d.update(kw)
        m.add_stub(d)

    stub('CAIIdList::LoadList(BOOL)', addrs['loadlist_' + side], 'thiscall',
         1, 4, default={'ret': 0})
    stub('CDimm::GetResObject', addrs['gro_' + side], 'thiscall', 3, 12,
         masks=[0, None, None],
         default={'ret': fakeres if inp['found'] else 0})
    stub('CRes::Request', addrs['req_' + side], 'thiscall', 0, 0,
         default={'ret': 0})
    stub('CRes::CancelRequest', addrs['cancel_' + side], 'thiscall', 0, 0,
         default={'ret': 0})
    if side == 'ours':
        # EAX must survive the cookie check: our epilogue computes the
        # return (mov eax, ebx, 0x4718C2) BEFORE call @__security_check_
        # cookie@4 (0x4718D7) and never reloads it, but the stub engine
        # always writes EAX=ret -- so hand back this explicitly.
        stub('@__security_check_cookie@4', addrs['secchk_ours'], 'cdecl',
             0, 0, default={'ret': this}, inline_ok=True)
    return m


SETS = {
    # arg == 8 zero bytes: exe's two inline dword compares both pass ->
    # the identical-to-empty fast path (no op==-vs-empty, no GetResObject),
    # straight to the tail LoadList(0); ours' op!=(arg, cResRef) with an
    # empty cResRef skips the same way.
    'a1-empty-resref': dict(d0=0x00000000, d1=0x00000000, found=False),
    # non-empty arg, GetResObject -> NULL: the empty arm (pRes stays 0,
    # cResRef reset to "", bLoading stays 0).
    'a2-nonempty-null': dict(d0=0x30315241, d1=0x00003030,   # "AR1000"
                             found=False),
    # non-empty arg, GetResObject -> fake CRes: the success arm (pRes =
    # fake, bLoading = 1, CRes::Request(pRes), cResRef = arg through the
    # two-arg op=).
    'a3-nonempty-found': dict(d0=0x30315241, d1=0x00003030, found=True),
    # dword0 zero, dword1 junk: exe's FIRST compare passes and its SECOND
    # fails (both compares exercised -> not-identical fall-through), then
    # op==-vs-empty fails -> GetResObject arm; ours' op!= mismatch at
    # byte 4 reaches the same arms.  GetResObject -> NULL.
    'a4-zero-then-junk': dict(d0=0x00000000, d1=0x41414141, found=False),
    # not driven: the CancelRequest arm -- the ctor's pRes is 0 at entry on
    # both sides, so the cancel-block guard always skips it (the stub stays
    # wired as insurance; see docstring).
}
