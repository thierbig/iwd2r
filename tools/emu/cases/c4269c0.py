"""Emu case 0x4269C0 CBaldurChitin::GetPanicCDStrings.

exe: void GetPanicCDStrings(CString& s1, CString& s2, CString& s3),
thiscall, ret 0xc (vanilla iwd2.exe listing addresses throughout).
Straight-line: three unconditional blocks, each FetchString ->
CString::operator= -> ~CString into the caller's out CString, then a
tail that Empties a stray local B and dtors local A.  Signature is
identical on both sides: ?GetPanicCDStrings@CBaldurChitin@@UAEXAAVCString@@00@Z.

exe shape (S = entry_esp - 0x78; SEH frame; local A at S+4 seeded from
the empty-string static 0x8c1758/0x8c176c, stray local B at S+8):
- per block i (strrefs 0x50ea/0x50eb/0x50ec = 20714/20715/20716,
  engine global [0x8cf6dc] read fresh each block):
  0x4269de..0x426a28 block 1: push &A / push 0x50ea / lea
  ecx,[edx+0x1cac] / call 0x7941d0 CBaldurEngine::FetchString
  (thiscall (strref, CString& out), ret 8 -- writes the result CString
  into A); then 0x426a34 lea eax,[esp+8] (&A) / push eax / lea
  ecx,<temp1 at S+0> / call 0x7fc98f CString::CString(const CString&)
  (ret 4, EAX=&temp); then mov ecx,[esp+0x80] (arg1 slot = caller's
  s1 pointer) / push eax (&temp) / call 0x7fcd07 CString::operator=
  (ret 4); lea ecx,<temp1> / call 0x7fcc1a ~CString.
  Block 2 @0x426a73: same but the copy-ctor temp2 lives in the DEAD
  ARG1 HOME S+0x7c (lea ecx,[esp+0x84] @0x426a67) and the operator=
  dest comes from [esp+0x84] (arg2 slot) @0x426a79.
  Block 3 @0x426ac1: temp3 also in the dead arg1 home (lea
  ecx,[esp+0x84] @0x426ab5), dest from [esp+0x88] (arg3 slot).
- tail: 0x426ae3 lea ecx,[esp+0xc] (B) / call 0x7a8e20 CString::Empty;
  0x426af4 lea ecx,[esp+8] (A) / call 0x7fcc1a ~CString; restore fs;
  add esp,0x78; ret 0xc.

ours shape (0x48d3f0, iwd2r.map; ebp = E-4; SEH frame; T1 at ebp-0x10):
- block 1 @0x48d413: lea eax,[ebp-0x10] / push 0x50ea / push eax /
  call 0x41dfd9 (ILT thunk -> 0x4910a0 ?FetchString@CBaldurEngine@@SA?AVCString@@I@Z
  -- STATIC, returns CString BY VALUE through the hidden sret slot at
  [esp+4], strref at [esp+8], callee pops 0, caller cleans with
  `add esp,8` @0x48d421, EAX=sret) / mov ecx,[ebp+8] (s1) / push eax
  (&T1) / call 0x40ac5e (ILT thunk -> 0x8fc790 ??4CString@@QAEAAV0@ABV0@@Z
  operator=, ret 4) / lea ecx,[ebp-0x10] / call 0x420239 (thunk ->
  0x8fc780 ??1CString@@QAE@XZ, pop 0).
  Block 2 @0x48d443: the fetch temp T2 is the DEAD ARG1 HOME ebp+8
  (lea eax,[ebp+8]) -- the same dead-arg-home temp reuse the VC6 exe
  shows -- strref 0x50eb, dest [ebp+0xc] (s2).
  Block 3 @0x48d473: temp3 at dead arg2 home ebp+0xc, strref 0x50ec,
  dest [ebp+0x10] (s3).
- epilog @0x48d49c: restore fs / mov esp,ebp / pop ebp / ret 0xc.  No
  tail Empty/extra dtor (those are exe-only locals A/B).

Stub contract:
- CString_Fetch: exe 0x7941d0 thiscall nargs 2 pop 8 vs ours' static
  sret-returning cdecl nargs 2 pop 0 -- genuinely different ABIs and
  calling conventions, so inline_ok=True drops the call records while
  action store_arg (machine.py, new) does the real work: store the
  canned CString pointer through the stack-arg out pointer.  The
  strref argument is numerically IDENTICAL on both sides (0x50ea/
  0x50eb/0x50ec), so it stays unmasked in the record as a cross-check
  that the three literals match; the out-pointer arg (a stack address
  on both sides, different frames) is masked, and the store lands in
  the stack region -> dropped from the write lane on both sides.
- CString_assign (exe 0x7fcd07 / ours ??4CString@@QAEAAV0@ABV0@@Z
  0x8fc790 via thunk 0x40ac5e): shared name, thiscall nargs 1 pop 4,
  action assign_ecx deref=True (reads [stack_args[0]] = source
  m_pchData, stores through ECX = dest, retval=ECX).  inline_ok=True;
  the comparison is carried entirely by the KEPT write
  [outblk_i] <- cannedptr_i (out CStrings are case-planted blocks with
  identical addresses on both sides; the canned pointers come from the
  identical-order bump allocator, so cannedptr_i matches too).  The
  source pointer read is what makes the exe's copy-ctor visible: see
  next.
- CString_copy (exe-only 0x7fc98f): the exe's copy ctor temp must hold
  the canned pointer or the exe's operator= reads dead stack.  Same
  assign_ecx deref=True action models it exactly: ECX=&temp,
  stack_args[0]=&A -> temp.m_pchData = A.m_pchData = the canned pointer
  the fetch stub stored.  Its write lands in the stack region
  (dropped); inline_ok=True.  Ours has no copy-ctor call (sret fills
  T1 directly).
- CString_dtor (exe 0x7fcc1a / ours ??1CString@@QAE@XZ): shared name,
  plain ret pop 0, inline_ok=True -- the exe dtors 4 objects (A + 3
  temps), ours 3 (the temps); the counts differ, so the call records
  drop out.
- exe-only plain-ret inline_ok stubs: CString_ctor_B 0x7a8bb0 (default
  ctor of stray local B, pop 0) and CString_empty_B 0x7a8e20 (Empty on
  B, pop 0).  B's storage is never read.
- arg_masks: fetch this-side ECX masked to 0 (exe computes this from
  the BSS-zero g_pBaldurChitin + 0x1cac, ours is static); operator= /
  copy-ctor keep ECX (case-planted, identical) and mask nothing else
  except the exe copy-ctor's source (a stack address).  No global
  preseed needed: [0x8cf6dc] is read-only here.

Plants:
- three out-CString blocks (0x10 each) + the canned text buffers,
  allocated in one fixed order so the bump addresses are identical on
  both sides; buffer contents planted with plain uc.mem_write
  (unrecorded -- only the POINTER value flows into the kept write).
- no this-fields: the body never derefs this on either side.
"""
import struct

# exe literals (vanilla iwd2.exe)
EXE_FETCH = 0x7941D0   # CBaldurEngine::FetchString(unsigned, CString&)
EXE_ASSIGN = 0x7FCD07  # CString::operator=(const CString&)
EXE_DTOR = 0x7FCC1A    # CString::~CString
EXE_COPY = 0x7FC98F    # CString::CString(const CString&)
EXE_CTOR = 0x7A8BB0    # CString::CString()      (stray local B)
EXE_EMPTY = 0x7A8E20   # CString::Empty          (stray local B)

CASE = {
    'name': 'CBaldurChitin::GetPanicCDStrings',
    'short': 'panic CD strings: 3x FetchString->operator=->dtor into '
             'caller out CStrings',
    'exe': 0x4269C0,
    'ours': ('map',
             '?GetPanicCDStrings@CBaldurChitin@@UAEXAAVCString@@00@Z'),
    'convention': 'thiscall',
    'this_class': 'CBaldurChitin',
    'this_size': 0x4F80,
    'members': (),
    'field_mapped': False,
    'extra': {
        'fetch': EXE_FETCH,
        'fetch_ours': ('map',
                       '?FetchString@CBaldurEngine@@SA?AVCString@@I@Z'),
        'assign': EXE_ASSIGN,
        'assign_ours': ('map', '??4CString@@QAEAAV0@ABV0@@Z'),
        'dtor': EXE_DTOR,
        'dtor_ours': ('map', '??1CString@@QAE@XZ'),
        'copy': EXE_COPY,
        'ctor': EXE_CTOR,
        'empty': EXE_EMPTY,
    },
    'returns': 'void',
}


def build(side, inp, pe, addrs, ctx):
    from machine import BLK_LO, BLK_PTR, Machine, blk_alloc

    BLK_PTR[0] = BLK_LO  # identical block addresses on both sides
    this_size = max(CASE['this_size'], ctx.get('our_end') or 0)
    this = blk_alloc(this_size)

    # caller out-CStrings: planted blocks, identical addresses on both
    # sides; aliasing per the set (bit0: s2==s1, bit1: s3==s2)
    o1 = blk_alloc(0x10)
    o2 = o1 if inp.get('alias', 0) & 1 else blk_alloc(0x10)
    o3 = o2 if inp.get('alias', 0) & 2 else blk_alloc(0x10)
    # canned FetchString results; 'same' maps all three strrefs to b1
    b1 = blk_alloc(8)
    b2 = b1 if inp.get('same') else blk_alloc(8)
    b3 = b1 if inp.get('same') else blk_alloc(8)
    m = Machine(side, pe, addrs[side], 'thiscall', this, this_size,
                [('out1', o1, 4, 'val'), ('out2', o2, 4, 'val'),
                 ('out3', o3, 4, 'val')])
    m.uc.mem_write(b1, inp.get('t1', b'media\x00\x00\x00'))
    m.uc.mem_write(b2, inp.get('t2', b'place\x00\x00'))
    m.uc.mem_write(b3, inp.get('t3', b'drive\x00\x00'))
    m.set_arg('out1', 0, struct.pack('<I', o1))
    m.set_arg('out2', 0, struct.pack('<I', o2))
    m.set_arg('out3', 0, struct.pack('<I', o3))

    # strref keys are identical on both sides: 0x50ea/0x50eb/0x50ec
    vals = {0x50EA: b1, 0x50EB: b2, 0x50EC: b3}

    if side == 'orig':
        m.add_stub({'name': 'CString_Fetch', 'kind': 'code',
                    'addr': addrs['fetch'], 'conv': 'thiscall',
                    'nargs': 2, 'pop': 8, 'action': 'store_arg',
                    'k': 1, 'sref': 0, 'vals': vals,
                    'arg_masks': [0, None, 0], 'inline_ok': True,
                    'default': {'ret': 0}})
    else:
        m.add_stub({'name': 'CString_Fetch', 'kind': 'code',
                    'addr': addrs['fetch_ours'], 'conv': 'cdecl',
                    'nargs': 2, 'pop': 0, 'action': 'store_arg',
                    'k': 0, 'sref': 1, 'vals': vals,
                    'arg_masks': [0, None], 'inline_ok': True,
                    'default': {'ret': 0}})

    # shared operator=: ECX = dest out-CString, stack_args[0] = source
    # CString&; reads [src] (the canned pointer) and stores it through
    # ECX -- the kept write lane
    m.add_stub({'name': 'CString_assign', 'kind': 'code',
                'addr': addrs['assign'] if side == 'orig'
                else addrs['assign_ours'],
                'conv': 'thiscall', 'nargs': 1, 'pop': 4,
                'action': 'assign_ecx', 'deref': True,
                'arg_masks': [None, 0], 'inline_ok': True,
                'default': {'ret': 0}})

    # shared dtor: exe dtors 4 objects, ours 3 -> inline_ok
    m.add_stub({'name': 'CString_dtor', 'kind': 'code',
                'addr': addrs['dtor'] if side == 'orig'
                else addrs['dtor_ours'],
                'conv': 'thiscall', 'nargs': 0, 'pop': 0,
                'arg_masks': [0], 'inline_ok': True,
                'default': {'ret': 0}})

    if side == 'orig':
        # copy ctor temp2/temp3: ECX=&temp (dead arg home),
        # stack_args[0]=&A -> temp.m_pchData = A.m_pchData (canned)
        m.add_stub({'name': 'CString_copy', 'kind': 'code',
                    'addr': addrs['copy'], 'conv': 'thiscall',
                    'nargs': 1, 'pop': 4, 'action': 'assign_ecx',
                    'deref': True, 'arg_masks': [None, 0],
                    'inline_ok': True, 'default': {'ret': 0}})
        # stray local B: default ctor + Empty, storage never read
        m.add_stub({'name': 'CString_ctor_B', 'kind': 'code',
                    'addr': addrs['ctor'], 'conv': 'thiscall',
                    'nargs': 0, 'pop': 0, 'arg_masks': [0],
                    'inline_ok': True, 'default': {'ret': 0}})
        m.add_stub({'name': 'CString_empty_B', 'kind': 'code',
                    'addr': addrs['empty'], 'conv': 'thiscall',
                    'nargs': 0, 'pop': 0, 'arg_masks': [0],
                    'inline_ok': True, 'default': {'ret': 0}})

    return m


SETS = {
    # straight-line function, no branch arms: three unconditional
    # blocks -- the sets cover output aliasing and canned-content edges
    'base': dict(),
    # s2 == s1: block 2's store overwrites block 1's
    'alias-12': dict(alias=1),
    # s3 == s2 (s1 separate)
    'alias-23': dict(alias=2),
    # all three out params are the same object
    'alias-all': dict(alias=3),
    # all three fetches return the same canned buffer
    'same-text': dict(same=1),
}
