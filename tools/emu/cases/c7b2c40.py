"""0x7B2C40 CVidBitmap::CVidBitmap(CResRef, BOOL, unsigned short)
(evidence docs/evidence/7B2C40.md).

Both sides: default-construct the CVidImage base (0xA0 bytes + vtable) and
the CResHelper<CResBitmap, 1> member base (pRes = 0, bLoading = 0, cResRef =
empty), default-construct field_B2 (CString), then run the SetResRef(&arg,
1, 1) walk inline (exe) / through the out-of-line COMDAT (ours): the
identical-to-empty fast path skips everything; else the pRes == 0 cancel
block is skipped (the ctor always has pRes == 0 here); else arg != "" picks
CDimm::GetResObject(&arg, 1, 1) through g_pChitin+0x542 -- NULL back -> the
empty arm (pRes stays 0, cResRef reset to ""), a resource back -> pRes = it,
bLoading = 1, CRes::Request(pRes), cResRef = arg through the two-arg op=.
Either way the tail stores m_bDoubleSize (dword arg 3 -> 0xB6) and
m_nBitCount (low word of arg 4 -> 0xB0) and returns this.

Sets drive every reachable arm: the all-zero arg (exe's two inline dword
compares both pass -> the identical-to-empty fast path straight to the tail
stores), a non-empty arg with GetResObject -> NULL (empty arm) and -> a
fake CRes (success arm), and a dword0-zero/dword1-junk arg that passes
exe's first compare but fails its second (both compares exercised -> the
not-identical fall-through; ours' byte-compare op!= mismatches at byte 4
and reaches the same arms).

Fixture notes:
- The by-value CResRef arg is the first two of four 4-byte pushes (lowest
  address = dword 0), all passed as 'val' blocks (resref dwords, BOOL
  bDoubleSize, ushort nBitCount -- the exe reads only its low word at
  0x7B2D82) -- no fixture writes beyond that.
- No this-member fixtures: the ctor initializes the whole object.  CASE
  ['members'] lists the three direct members only so class_layout cross-
  checks our /* 00xx */ annotations against the PDB on every run; the
  template-base members (bLoading 0xA0, pRes 0xA4, cResRef 0xA8) are NOT
  listed -- exe_offsets_dir cannot walk the CResHelper base (c792fb0
  precedent) -- and need no fixtures either since the ctor writes them.
- GetResObject never dereferences the returned NULL/fake pointer here (the
  ctor only stores it), so the fake resource is an unread 0x20 block; the
  chitin block exists so the g_pChitin load and the +0x542 subobject stay
  mapped (same block address both sides).
- The CVidImage base ctor runs REAL both sides (exe 0x7ACA60 / ours
  ??0CVidImage@@QAE@XZ): unstubbed, so neither side records it; it zeroes
  the 0xA0 base and stores each side's own vtable (vptr_norm zeroes that).
- Stub waivers, none hiding a ported-logic diff:
  - exe INLINES CResHelper<CResBitmap, 1>::SetResRef into the ctor; ours
    runs the out-of-line COMDAT 0x4DD9F0.  Standing c52f760 waiver: same
    writes, verified arm-for-arm against the exe inline flow (0x7B2CB2-
    0x7B2D79): fast-path entry compare (exe's two inline dwords at
    0x7B2CA2/0x7B2CB2 vs ours' op!=(ABV0) at 0x4DDA0E), pRes guard,
    op-vs-empty (exe op==(PBD) 0x7B2CF5 on the je-negated path vs ours
    op!=(PBD) 0x4DDA43 -- complemented compares, same branch truth),
    CancelRequest, arg != "" -> GetResObject 1/1 -> pRes/bLoading=1/
    Request, two-arg op= (0x7B2D79 vs 0x4DDA84, same sret copy_ecx2
    shape), empty arm pRes=0 + op=(PBD) (0x7B2D07 vs 0x4DDAA4).  CResRef
    ops run REAL both sides (no stubs, no records): ours' default ctor
    0x6F0BB0 and op=(PBD) 0x6F0CB0 are one 8-byte zero movq like the
    exe's 0x78A960 / 0x78AD40 (which copies from the 8-zero static
    0x8C5CF8 both pushes use as ""), ours' op=(CResRef&) 0x6F0BC0 copies
    exactly two dwords like the exe's 0x78AC30, ours' op!=(ABV0)
    0x6F0E00 / op!=(PBD) 0x6F0E60 byte-compare like the exe's inline
    dwords / 0x78AB40.
  - exe also INLINES the CString default ctor (0x7B2C96: mov [esi+0xB2],
    [0x8C1758] -- its own-image empty-string static); ours calls the
    compat CString shim 0x9008C0 (through 0x416176) which stores our
    own-image static.  Both writes are own-image-span values vptr_norm
    zeroes, so field_B2 compares 0 vs 0 with no strings lane (the
    m_fileName precedent in c40a280).
  - CVidPalette::SetType stubbed BOTH sides (exe 0x7BEF30 / ours
    ?SetType@CVidPalette@@QAEXG@Z): the video-lane leaf below both
    CVidPalette ctors -- ours' 0x846294 calls [edx+0xdc] through the
    g_pChitin object (DirectDraw CreatePalette), the exe's calls its own
    DDraw path; the emu has no video stack.  Its own field writes are
    skipped symmetrically; the ctors' direct field writes stay real.
    The type arg compares at its USHORT width (arg_masks [None, 0xffff]):
    the exe's VC6 codegen loads it with a 16-bit mov ax, word [0x85e848]
    (0x7ACA78) that leaves eax's high word holding the SEH-registration
    fs:[0] value and pushes the full 32 bits (0x7ACA82 -- sub-dword upper
    bits are ABI-unspecified); ours movzx-extends to a clean 0.  Both
    WORD values are 0 (byte-verified in both file images).
  - vptr_keep_members (m_cPalette, m_paletteAffects): the palette ctor's
    0xffffff rgbGlobalTint store lands at this+0x14 and the image ctor's
    0xffffff m_paletteAffects store at this+0x28; ours' image span is
    ~9MB so vptr_norm would zap ours' two stores while keeping the exe's
    (its span is smaller).  Both structs are non-polymorphic -- no real
    vptr lives in the exempted ranges -- so those stores compare by value.
  - CDimm::GetResObject stubbed BOTH sides (exe 0x786DF0 / ours map):
    reaches into the live resource manager; masks stack arg 0 (the
    &cNewResRef pointer -- each frame's own stack address); args 1,1 are
    literal ints on both sides.
  - CRes::Request stubbed BOTH sides (exe 0x77E610 / ours map): the
    shared leaf below both SetResRef shapes; writes nothing, returns 0.
  - CRes::CancelRequest stubbed BOTH sides as insurance (0 args): NOT
    driven -- the ctor's pRes is 0 at entry on both sides, so the guard
    always skips the cancel block.
  - ours-only @__security_check_cookie@4 inline_ok (our /GS; absent in
    VC6).  The stub engine always writes EAX, and our epilogue computes
    the return value (mov eax, ebx) before the cookie call -- so the
    stub hands back this to keep the ABI honest (EAX unchanged across
    the check); inside the void SetResRef COMDAT EAX is dead.
- Expected verdict EQUAL(state), not EQUAL: store ORDER differs -- ours
  writes its class/base vptr during the real CVidImage ctor early, the
  exe's SEH prologue + vtable writes land in a different order; vptr_norm
  zeroes both image-span vptr/static writes, so the final kept state is
  identical.
"""

import struct

CASE = {
    'name': 'CVidBitmap::CVidBitmap',
    'short': 'CVidBitmap::ctor3',
    'exe': 0x7B2C40,
    'ours': ('map', '??0CVidBitmap@@QAE@VCResRef@@HG@Z'),
    'convention': 'thiscall',
    'this_class': 'CVidBitmap',
    'this_size': 0xBA,
    'members': ('m_nBitCount', 'field_B2', 'm_bDoubleSize'),
    'field_mapped': False,
    # ctors store their OWN image's vtables (exe 0x847xxx / ours' live
    # vtables) plus the empty-CString static ptr into field_B2 -- all
    # own-image-span values the two images can never agree on.  norm
    # zeroes them; the comparison still asks "was an own-image pointer
    # stored at 0x0 / 0xB2" and the store ORDER still differs, so this
    # row lands EQUAL(state), not EQUAL.
    'vptr_norm': True,
    # The palette ctor's 0xffffff rgbGlobalTint store lands at this+0x14
    # (inside m_cPalette, via a dword store fused across rangeColors[4..6]
    # + its pad byte) and the image ctor's 0xffffff m_paletteAffects store
    # at this+0x28.  ours' image span is ~9MB (it covers 0x00ffffff), the
    # exe's is not, so vptr_norm zaps ours' two stores and keeps the exe's
    # -- a harness artifact, not a ported diff.  Neither struct is
    # polymorphic (no vptr lives inside), so compare both members by value.
    'vptr_keep_members': ('m_cPalette', 'm_paletteAffects'),
    'extra': {
        'gchitin_orig': 0x8CF6D8,
        'gchitin_ours': ('map', 'g_pChitin'),
        'gro_orig': 0x786DF0,           # frozen: CDimm::GetResObject
        'gro_ours': ('map',
                     '?GetResObject@CDimm@@QAEPAVCRes@@ABVCResRef@@GH@Z'),
        'stp_orig': 0x7BEF30,           # frozen: CVidPalette::SetType
        'stp_ours': ('map', '?SetType@CVidPalette@@QAEXG@Z'),
        'req_orig': 0x77E610,           # frozen: CRes::Request
        'req_ours': ('map', '?Request@CRes@@QAEHXZ'),
        'cancel_orig': 0x77E370,        # frozen: CRes::CancelRequest
        'cancel_ours': ('map', '?CancelRequest@CRes@@QAEHXZ'),
        'opnew_orig': 0x7FC95B,         # frozen: operator new (c4a08c0
        'opnew_ours': ('map', '??2@YAPAXI@Z'),  # and 10+ cases pin it)
        'secchk_ours': ('map', '@__security_check_cookie@4'),
        'memset_ours': ('import', 'memset'),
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

    # by-value args = four 4-byte pushes (lowest address = first decl arg)
    a0 = blk_alloc(4)                      # CResRef dword 0
    a1 = blk_alloc(4)                      # CResRef dword 1
    a2 = blk_alloc(4)                      # BOOL bDoubleSize
    a3 = blk_alloc(4)                      # unsigned short nBitCount
    m = Machine(side, pe, addrs[side], 'thiscall', this, CASE['this_size'],
                [('r0', a0, 4, 'val'), ('r1', a1, 4, 'val'),
                 ('dbl', a2, 4, 'val'), ('nbc', a3, 4, 'val')])
    m.set_arg('r0', 0, struct.pack('<I', inp['d0']))
    m.set_arg('r1', 0, struct.pack('<I', inp['d1']))
    m.set_arg('dbl', 0, struct.pack('<I', inp['dbl']))
    m.set_arg('nbc', 0, struct.pack('<I', inp['nbc']))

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

    stub('CVidPalette::SetType', addrs['stp_' + side], 'thiscall', 1, 4,
         masks=[None, 0xffff], default={'ret': 0})
    stub('CDimm::GetResObject', addrs['gro_' + side], 'thiscall', 3, 12,
         masks=[0, None, None],
         default={'ret': fakeres if inp['found'] else 0})
    stub('CRes::Request', addrs['req_' + side], 'thiscall', 0, 0,
         default={'ret': 0})
    stub('CRes::CancelRequest', addrs['cancel_' + side], 'thiscall', 0, 0,
         default={'ret': 0})
    # The CVidImage base ctor's one-time gradient-table init news 0x20000
    # (exe 0x7acba0 call 0x7fc95b).  The exe's VC6 CRT heap needs CRT
    # startup the emu never ran, and ours' ??2@YAPAXI@Z -> malloc reaches
    # its own unwired heap path the same way -- stub operator new BOTH
    # sides with bump_new (bump-alloc + zero + record; c4a08c0
    # precedent); the 0x20000 size arg compares across the call lane.
    stub('operator new', addrs['opnew_' + side], 'cdecl', 1, 0,
         default={'ret': 0, 'action': 'bump_new'}, inline_ok=True)
    if side == 'ours':
        # ours zero-fills the six CVidImage palette arrays through the CRT
        # memset import thunk 0xbc9379 (jmp [__imp_memset]); the emu leaves
        # ours' IAT unwired so that jump lands in unrelocated garbage
        # (ours crashed in present.obj at 0xc3aef0).  The exe zeroes the
        # same six arrays with inline rep stosd -- 'fill' replays the same
        # zero bytes so final_state compares equal; ours-only + inline_ok
        # (the exe's inline never enters the call lane either).
        stub('memset', addrs['memset_ours'], 'cdecl', 3, 0,
             kind='iat', action='fill', inline_ok=True,
             default={'ret': 0})
    if side == 'ours':
        # EAX must survive the cookie check: our epilogue computes the
        # return (mov eax, ebx) BEFORE call @__security_check_cookie@4
        # and never reloads it, but the stub engine always writes EAX=ret
        # -- so hand back this explicitly.
        stub('@__security_check_cookie@4', addrs['secchk_ours'], 'cdecl',
             0, 0, default={'ret': this}, inline_ok=True)
    return m


SETS = {
    # arg == 8 zero bytes: exe's two inline dword compares both pass ->
    # the identical-to-empty fast path (no op-vs-empty, no GetResObject),
    # straight to the tail stores; ours' op!=(arg, cResRef) with an empty
    # cResRef skips the same way.
    'a1-empty-resref': dict(d0=0x00000000, d1=0x00000000, dbl=0, nbc=16,
                            found=False),
    # non-empty arg, GetResObject -> NULL: the empty arm (pRes stays 0,
    # cResRef reset to "", bLoading stays 0).
    'a2-nonempty-null': dict(d0=0x30315241, d1=0x00003030,   # "AR1000"
                             dbl=1, nbc=8, found=False),
    # non-empty arg, GetResObject -> fake CRes: the success arm (pRes =
    # fake, bLoading = 1, CRes::Request(pRes), cResRef = arg through the
    # two-arg op=).
    'a3-nonempty-found': dict(d0=0x30315241, d1=0x00003030, dbl=1, nbc=4,
                              found=True),
    # dword0 zero, dword1 junk: exe's FIRST compare passes and its SECOND
    # fails (both compares exercised -> not-identical fall-through), then
    # op-vs-empty fails -> GetResObject arm; ours' op!= mismatch at
    # byte 4 reaches the same arms.  GetResObject -> NULL.
    'a4-zero-then-junk': dict(d0=0x00000000, d1=0x41414141, dbl=0, nbc=24,
                              found=False),
    # not driven: the CancelRequest arm -- the ctor's pRes is 0 at entry
    # on both sides, so the cancel-block guard always skips it (the stub
    # stays wired as insurance; see docstring).
}
