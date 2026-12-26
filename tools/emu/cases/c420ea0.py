"""CASE 0x420EA0 CAITrigger::Read(const CString&) -> void
(ours ?Read@CAITrigger@@QAEXABVCString@@@Z; thiscall ret 4 -- both sides).

Call-stream case: every callee is out of scope for this row (CString
machinery, CAIUtil statics, sscanf, CAIObjectType::Read), so each is
stubbed plain-ret on BOTH sides under one shared name and equality =
the recorded call stream with _norm'd receivers/args.  Receivers for
the frame temporaries normalize to STACK* on both sides (all stack
addresses collapse to one token); member receivers stay precise
('blk+0x4e', 'blk+0x52', 'blk+0x6', 'this', 'blk+0x2', 'blk+0x42',
'blk+0x46', 'blk+0x4a').

Paired-and-compared callees (exe addr @ call site / ours ILT -> map symbol):
- CString::ctor_copy 0x7FC98F @0x420EDF + @0x421012 /
  ILT 0x413fe8 -> ??0CString@@QAE@ABV0@@Z @0x488C7E + @0x488D5B, 2v2:
  sMutableData(sData) -- both sides reuse the reference-arg slot in place
  (exe eax=[esp+0x28], ours push [ebp+8]) -- and the v2 copy for the
  by-value pass to CAIObjectType::Read.  Arg token 'arg:line' for the
  first call on both sides.
- CString::ctor_lit 0x7FCC88 @0x420EF8/@0x420FD3 / ILT 0x40c7fc ->
  ??0CString@@QAE@PBD@Z @0x488C94/@0x488D3C, 2v2: the two "OB\n" toks.
  The literal lives in different .rdata slots (exe 0x8a64cc vs ours
  in-image literal) so the arg is compared via arg_cstr -> 'cstr:OB\n'
  (machine.py derefs the pointed-to bytes in each mapped image).
- CAIUtil::ReadTo 0x421260 @0x420F07 (add esp,0x10 = 4 stack args) /
  ILT 0x40e12e -> ?ReadTo@CAIUtil@@SA?AVCString@@AAV2@V2@H@Z @0x488CA1,
  1v1: (ret-ptr, &s, tok, FALSE) all stack/0 on both sides.
- sscanf 0x7E7B99 @0x420F46 / ILT 0x41b8f6 -> _sscanf @0x488CC3, 1v1:
  dest order is identical -- this, +2, +0x42, +0x46, +0x4a (exe pushes
  @0x420F2B-0x420F44, ours @0x488CA6-0x488CC0) -- and the fmt literal is
  compared via arg_cstr -> 'cstr:%d %ld %ld %ld %ld ' (exe 0x8a6a6c;
  ours' literal was fixed to the same text, 834412f4b).  Both sides pop
  0: real __cdecl imports.  The exe caller pushes 7 args (28) and
  cleans only 24 (`add esp,0x18` @0x420F4B), leaving one INTENTIONAL
  4-byte residue slot that the next block consumes IN PLACE: `mov
  ecx,esp` @0x420F4E (2 bytes, 8b cc -- the listing drops it as
  undecodable, PeImage bytes confirm) makes that slot the receiver of
  ctor_ch#1's in-place CString temp (`mov [esp+0x14],esp` @0x420F50
  tracks it), and ReadBetween#1 reads it as its by-value 3rd arg
  ([esp+0xc] at entry) before `add esp,0xc` @0x420F6C cleans
  pushes+slot together.  A stdcall pop-4 stub would erase the residue:
  esp drifts +4 through the rest of the body and the epilogue ret 4
  pops the line-arg value (the observed eip=0x12000060 fault).  Arg0 is
  arg_masks[0]=0: the v1 CString object's m_pchData slot.  The exe's VC6
  prologue pre-constructs its frame CStrings as empties ([0x8c1758]
  loads -> arg0 0x008c176c), ours direct-inits v1 from the sret so the
  slot is uninitialized stack; the real ReadTo fills v1 before sscanf
  reads it on both sides, so the pre-state is invisible to semantics
  and masked to 0 (fixture convention, not a stepped-around diff).
- CString::ctor_ch 0x7FA7C1 @0x420F58/@0x420F95 / ILT 0x40f81c ->
  ??0CString@@QAE@DH@Z @0x488CD1/@0x488D06, 2v2: the two '"' toks (0x22, 1).
- CAIUtil::ReadBetween 0x421390 @0x420F67/@0x420FA4/@0x420FE2 (add esp,0xc
  = 3 stack args) / ILT 0x413dea -> ?ReadBetween@CAIUtil@@SA?AVCString@@
  AAV2@V2@@Z @0x488CDE/@0x488D13/@0x488D49, 3v3: (ret, &s, tok) all stack.
- CAIObjectType::Read 0x40D450 @0x42101A / ILT 0x41a7da ->
  ?Read@CAIObjectType@@QAEXVCString@@@Z @0x488D63, 1v1: receiver this+6
  on both sides, arg = & the esp copy temp (STACK*).

inline_ok (call COUNTS differ as pure compiler convention, dropped):
- CString::op=CString exe 0x7FCD07 x4 (v1 = ReadTo ret @0x420F19,
  m_string1 @0x420F78, m_string2 @0x420FB5, v2 assign @0x420FF4) vs ours
  ILT 0x40ac63 -> ??4CString@@QAEAAV0@ABV0@@Z x2 (@0x488CEE +0x4E,
  @0x488D23 +0x52): the exe two-steps v1/v2 through the returned temp
  (op= from the sret + temp dtor); ours direct-inits them from the sret.
- CString::dtor exe 0x7FCC1A x7 vs ours ILT 0x420266 -> ??1CString@@QAE@XZ
  x5 (@0x488CFA/@0x488D2F retbufs, @0x488D6B/@0x488D73/@0x488D7B v2/v1/
  sMutableData): VC6 destructs the caller-side by-value CString args
  itself (tok dtors @0x420F85/@0x420FC2/@0x421001); modern MSVC leaves
  that to the callee (stubbed away here); the other delta is the two
  retbuf temps ours elides by direct init.

The 'line' arg cell holds the empty-data sentinel 0: every CString callee
is stubbed plain-ret, so nothing ever dereferences the CString object
behind the reference; the case verifies call shape and control flow, not
string contents.  Exe SEH prologue/cookie writes and ours' try-state
stores ([ebp-4]) drop as stack-region writes.

Expected verdict: EQUAL -- matching compared call stream, final state the
zeroed this block on both sides, void return.
"""
CASE = {
    'name': 'CAITrigger::Read',
    'short': 'read: full call-stream parity, 7 compared callee pairs + 2 inline_ok convention pairs',
    'exe': 0x420EA0,
    'ours': ('map', '?Read@CAITrigger@@QAEXABVCString@@@Z'),
    'convention': 'thiscall',
    'this_class': 'CAITrigger',
    'this_size': 0x56,           # exe sizeof, pinned by src/CAITrigger.h static_asserts
    'members': (),               # all callees stubbed; nothing derefs the members
    'field_mapped': False,
    'vptr_norm': False,          # no own-image pointer stores on either side
    'returns': 'void',
    'extra': {
        'ctor_copy_orig': 0x7FC98F,
        'ctor_copy_ours': ('map', '??0CString@@QAE@ABV0@@Z'),
        'ctor_lit_orig': 0x7FCC88,
        'ctor_lit_ours': ('map', '??0CString@@QAE@PBD@Z'),
        'readto_orig': 0x421260,
        'readto_ours': ('map', '?ReadTo@CAIUtil@@SA?AVCString@@AAV2@V2@H@Z'),
        'sscanf_orig': 0x7E7B99,
        'sscanf_ours': ('map', '_sscanf'),
        'ctor_ch_orig': 0x7FA7C1,
        'ctor_ch_ours': ('map', '??0CString@@QAE@DH@Z'),
        'readbetween_orig': 0x421390,
        'readbetween_ours': ('map', '?ReadBetween@CAIUtil@@SA?AVCString@@AAV2@V2@@Z'),
        'otype_read_orig': 0x40D450,
        'otype_read_ours': ('map', '?Read@CAIObjectType@@QAEXVCString@@@Z'),
        'op_assign_orig': 0x7FCD07,
        'op_assign_ours': ('map', '??4CString@@QAEAAV0@ABV0@@Z'),
        'dtor_orig': 0x7FCC1A,
        'dtor_ours': ('map', '??1CString@@QAE@XZ'),
    },
}


def build(side, inp, pe, addrs, ctx):
    from machine import BLK_PTR, BLK_LO, Machine, blk_alloc
    BLK_PTR[0] = BLK_LO
    size = max(CASE['this_size'], ctx.get('our_end') or 0)
    this = blk_alloc(size)
    line = blk_alloc(4)          # the const CString& object: data ptr = 0
    m = Machine(side, pe, addrs[side], 'thiscall', this, CASE['this_size'],
                [('line', line, 4, 'ref')])
    m.set_arg('line', 0, struct_pack(0))

    def stub(name, addr, nargs, pop, conv='thiscall', inline=False, **kw):
        d = {'name': name, 'addr': addr, 'conv': conv,
             'nargs': nargs, 'pop': pop, 'default': {'ret': 0},
             'inline_ok': inline}
        d.update(kw)
        m.add_stub(d)

    which = 'orig' if side == 'orig' else 'ours'
    stub('CString::ctor_copy', addrs['ctor_copy_' + which], 1, 4)
    stub('CString::ctor_lit', addrs['ctor_lit_' + which], 1, 4,
         arg_cstr=[False, True])
    stub('CAIUtil::ReadTo', addrs['readto_' + which], 4, 0, conv='cdecl')
    # both sides: real __cdecl import, pop 0.  The exe caller pushes 7
    # args and `add esp,0x18` @0x420F4B cleans 24, leaving one 4-byte
    # residue slot that `mov ecx,esp` @0x420F4E turns into ctor_ch#1's
    # in-place temp / ReadBetween#1's by-value 3rd arg (add esp,0xc
    # @0x420F6C cleans pushes+slot).  Popping 4 here would erase the
    # residue: esp drifts +4 and the epilogue ret 4 pops the line arg.
    # arg0 masked to 0: v1's m_pchData pre-state (exe empty-data pre-
    # construct vs ours' direct-init retbuf) -- see docstring
    stub('sscanf', addrs['sscanf_' + which], 7, 0, conv='cdecl',
         arg_cstr=[False, True], arg_masks=[0])
    stub('CString::ctor_ch', addrs['ctor_ch_' + which], 2, 8)
    # raw[2] = the tok CString's 4-byte struct (its m_pchData).  The exe
    # constructs the tok temp INTO the sscanf residue slot (mov ecx,esp
    # @0x420F4E) and the real CString ctor writes a CRT-heap m_pchData
    # there; the stubs below don't simulate that write, so the slot keeps
    # stub-call leftovers (exe: the stale 5th dest push of the sscanf,
    # 'blk+0x4a'; ours: a clean 0).  The pointer is image-bound either
    # way -- masked to 0 like the sscanf buffer slot above; what's
    # compared is the call shape (3 slots, sret/ref both STACK*).
    stub('CAIUtil::ReadBetween', addrs['readbetween_' + which], 3, 0,
         conv='cdecl', arg_masks=[None, None, 0])
    stub('CAIObjectType::Read', addrs['otype_read_' + which], 1, 4)
    stub('CString::op=CString', addrs['op_assign_' + which], 1, 4,
         inline=True)
    stub('CString::dtor', addrs['dtor_' + which], 0, 0, inline=True)
    return m


def struct_pack(v):
    import struct
    return struct.pack('<I', v)


SETS = {
    'plain': dict(),
}
