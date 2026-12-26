"""0x7B2A40 CVidBitmap::CVidBitmap() -- the arg-less ctor
(evidence docs/evidence/7B2A40.md).  Clone of c7b2ad0 (the 2-arg ctor)
minus the whole SetResRef walk: this ctor has no CResRef arg, so the
exe never reaches GetResObject/Request/CancelRequest -- plain `ret`
at 0x7B2ACA, no stack args.

Exe flow (0x7B2A40-0x7B2ACA): SEH frame (push -1 / 0x845918 / fs:[0]),
call 0x7ACA60 (CVidImage base ctor, real both sides), CResRef default
ctor 0x78A960 on cResRef (+0xA8) then op=(PBD) 0x78AD40 copying the
8-zero empty static 0x8C5CF8, bLoading (+0xA0) = 0 at 0x7B2A90,
field_B2 (+0xB2) = [0x8C1758] (the exe's own-image empty-CString static)
at 0x7B2A96-0x7B2A9C, pRes (+0xA4) = 0 -- TWICE: 0x7B2A85 inside the
op= call window and again 0x7B2AA6 (VC6 emits the CResHelper base's
pRes store in both the inlined base ctor and the init list; ours emits
it once -- a store-ORDER difference, the EQUAL(state) rationale below),
m_nBitCount (word +0xB0) = 8 at 0x7B2AAC, m_bDoubleSize (+0xB6) = 0 at
0x7B2AB5, return this.  The `mov ecx, [esp+0x18]` at 0x7B2AA2 is the
saved fs:[0] for the SEH teardown (0x7B2AC0 mov fs:[0],ecx), NOT an
arg.  Ours' source body is just the two member stores; the base/member
ctors (CVidImage, CResHelper<CResBitmap,1>, field_B2 CString) run
implicitly and are compiled in.

Sets: the ctor takes no input and reads no machine state -- its statics
(0x8C5CF8, 0x8C1758) are its own image's constants, the one allocation
(bump_new) is deterministic -- so one set covers the whole body.

Stub waivers, none hiding a ported-logic diff (all inherited from the
validated c7b2ad0/c7b2c40 fixtures; the SetResRef-walk stub pairs are
simply absent -- no GetResObject/Request/CancelRequest call exists in
this body on either side):
- CVidPalette::SetType stubbed BOTH sides (exe 0x7BEF30 / ours map):
  the video-lane leaf below both CVidPalette ctors -- ours' 0x846294
  calls [edx+0xdc] through the g_pChitin object (DirectDraw
  CreatePalette), the exe's calls its own DDraw path; the emu has no
  video stack.  Its own field writes are skipped symmetrically; the
  ctors' direct field writes stay real.  The type arg compares at its
  USHORT width (arg_masks [None, 0xffff]): the exe's VC6 codegen loads
  it with a 16-bit mov ax, word [0x85e848] (0x7ACA78) that leaves eax's
  high word holding the SEH fs:[0] value and pushes the full 32 bits
  (0x7ACA82 -- sub-dword upper bits are ABI-unspecified); ours
  movzx-extends to a clean 0.  Both WORD values are 0.
- operator new stubbed BOTH sides, action bump_new (exe 0x7FC95B / ours
  ??2@YAPAXI@Z): the CVidImage base ctor's one-time gradient-table init
  news 0x20000 (exe call at 0x7ACBA0); neither CRT heap is wired in the
  emu (c4a08c0 precedent).  The 0x20000 size arg compares across the
  call lane.
- memset ours-only, iat, action fill, inline_ok: ours zero-fills the
  six CVidImage palette arrays through the CRT memset import thunk
  0xBC9379 (jmp [__imp_memset]) -- the emu leaves ours' IAT unwired --
  while the exe zeroes the same arrays with inline rep stosd; 'fill'
  replays the same zero bytes.
- ours-only @__security_check_cookie@4 inline_ok (our /GS; absent in
  VC6).  The stub engine always writes EAX, and our epilogue computes
  the return (mov eax, ebx) before the cookie call -- so the stub hands
  back this to keep the ABI honest.
- CResRef ops run REAL both sides (no stubs, no records): ours' default
  ctor 0x6F0BB0 and op=(PBD) 0x6F0CB0 are one 8-byte zero movq like the
  exe's 0x78A960 / 0x78AD40; ours' compat CString shim (0x9008C0
  through 0x416176) stores our own-image empty static where the exe
  inlines mov [esi+0xB2], [0x8C1758] (0x7B2A96).  Both field_B2 stores
  are own-image-span values vptr_norm zeroes (the m_fileName precedent
  in c40a280), so they compare 0 vs 0.
- vptr_keep_members (m_cPalette, m_paletteAffects): the palette ctor's
  0xffffff rgbGlobalTint store lands at this+0x14 and the image ctor's
  0xffffff m_paletteAffects store at this+0x28; ours' image span is
  ~9MB so vptr_norm would zap ours' two stores while keeping the exe's
  (its span is smaller).  Both structs are non-polymorphic -- no real
  vptr lives in the exempted ranges -- so those stores compare by value.
- The chitin block + g_pChitin fixture stays wired (same block address
  both sides) as insurance for the CVidImage-ctor path's g_pChitin
  load on either side; nothing dereferences it here (no SetResRef walk).
- Expected verdict EQUAL(state), not EQUAL: store ORDER differs -- ours
  writes its class/base vptr during the real CVidImage ctor early, the
  exe's SEH prologue + vtable writes land in a different order, and the
  exe's duplicated pRes store has no ours-side twin; vptr_norm zeroes
  both image-span vptr/static writes, so the final kept state is
  identical.
"""

import struct

CASE = {
    'name': 'CVidBitmap::CVidBitmap',
    'short': 'CVidBitmap::ctor0',
    'exe': 0x7B2A40,
    'ours': ('map', '??0CVidBitmap@@QAE@XZ'),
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
    # (inside m_cPalette) and the image ctor's 0xffffff m_paletteAffects
    # store at this+0x28.  ours' image span is ~9MB (it covers
    # 0x00ffffff), the exe's is not, so vptr_norm zaps ours' two stores
    # and keeps the exe's -- a harness artifact, not a ported diff.
    # Neither struct is polymorphic (no vptr lives inside), so compare
    # both members by value.
    'vptr_keep_members': ('m_cPalette', 'm_paletteAffects'),
    'extra': {
        'gchitin_orig': 0x8CF6D8,
        'gchitin_ours': ('map', 'g_pChitin'),
        'stp_orig': 0x7BEF30,           # frozen: CVidPalette::SetType
        'stp_ours': ('map', '?SetType@CVidPalette@@QAEXG@Z'),
        'opnew_orig': 0x7FC95B,         # frozen: operator new (c4a08c0
        'opnew_ours': ('map', '??2@YAPAXI@Z'),  # and 10+ cases pin it)
        'secchk_ours': ('map', '@__security_check_cookie@4'),
        'memset_ours': ('import', 'memset'),
    },
    'returns': 'ptr',       # both sides return this (exe 0x7B2ABB mov eax,esi)
}


def build(side, inp, pe, addrs, ctx):
    import layout
    from machine import BLK_LO, BLK_PTR, Machine, blk_alloc
    BLK_PTR[0] = BLK_LO                    # same block addresses both sides

    size = max(CASE['this_size'], ctx.get('our_end') or 0)
    this = blk_alloc(size)
    chitin = blk_alloc(0x400)              # insurance; nothing derefs it here

    m = Machine(side, pe, addrs[side], 'thiscall', this, CASE['this_size'], [])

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
    # The CVidImage base ctor's one-time gradient-table init news 0x20000
    # (exe 0x7ACBA0 call 0x7FC95B).  Both CRT heaps are unwired in the emu;
    # stub operator new BOTH sides with bump_new (bump-alloc + zero +
    # record; c4a08c0 precedent); the 0x20000 size arg compares across the
    # call lane.
    stub('operator new', addrs['opnew_' + side], 'cdecl', 1, 0,
         default={'ret': 0, 'action': 'bump_new'}, inline_ok=True)
    if side == 'ours':
        # ours zero-fills the six CVidImage palette arrays through the CRT
        # memset import thunk 0xBC9379 (jmp [__imp_memset]); the emu leaves
        # ours' IAT unwired so that jump lands in unrelocated garbage
        # (ours crashed in present.obj at 0xc3aef0 in the c7b2ad0 work).
        # The exe zeroes the same six arrays with inline rep stosd -- 'fill'
        # replays the same zero bytes so final_state compares equal;
        # ours-only + inline_ok (the exe's inline never enters the call
        # lane either).
        stub('memset', addrs['memset_ours'], 'cdecl', 3, 0,
             kind='iat', action='fill', inline_ok=True,
             default={'ret': 0})
        # EAX must survive the cookie check: our epilogue computes the
        # return (mov eax, ebx) BEFORE call @__security_check_cookie@4
        # and never reloads it, but the stub engine always writes EAX=ret
        # -- so hand back this explicitly.
        stub('@__security_check_cookie@4', addrs['secchk_ours'], 'cdecl',
             0, 0, default={'ret': this}, inline_ok=True)
    return m


SETS = {
    # no input at all: the arg-less ctor reads no machine state, its two
    # image statics (0x8C5CF8, 0x8C1758) are constants, and the one
    # allocation is deterministic (bump_new) -- one set is whole-body
    # coverage.
    'default': dict(),
}
