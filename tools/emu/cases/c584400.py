"""emu case 0x584400 CLUAConsole::GetCommandWord() -> CString (by value).

Trivial accessor: the console's current command word (member CString at
this+4) copied into the caller's hidden return buffer.  32 bytes
(0x584400-0x58441F): thiscall with a by-value CString return -- the
caller pushes the hidden retbuf, the body runs the CString copy ctor
(exe 0x7FC98F) with that buffer as its `this` and &this->field_4 as the
source, and `ret 4` drops the buffer pointer.  ours (map 0x668CF0) is
the same shape through the ILT to ??0CString@@QAE@ABV0@@Z (map
0x8FBB20): lea eax,[ecx+4] BEFORE clobbering ecx, mov ecx,[ebp+8]
(retbuf), push eax, call, mov eax,[ebp+8], ret 4.

Notes:

1. HIDDEN-RETBUF ABI -- the single Machine arg IS the caller's return
   buffer ('ref', 4 bytes); returns:'ptr' normalizes EAX to the same
   blk token on both sides (per-side bump-cursor reset, c4a4fc0
   idiom).  The compared copy-ctor call carries args [retbuf,
   this+4] on both sides -- that IS the observable semantics (dest =
   caller's buffer, src = &m_sCommandWord) -- plus its ret (= retbuf).
2. The copy ctor is stubbed under ONE name per side with
   machine.py's assign_ecx action -- the documented copy-ctor
   reduction: store the 4-byte word at stack_args[0] (the source
   CString's m_pchData, read via [src]) through ECX (the retbuf) and
   return ECX.  The exe bump path (dest=src ptr + IAT
   InterlockedIncrement at [0x847138]) and ours' two internal
   compat-mfc helpers reduce to exactly this store; the nRefs dance is
   out of scope by symmetric construction, so the CStringData block is
   planted read-only and never written.
3. The exe zeroes the dead ecx spill slot at [esp+8] before the call
   (restored into ECX by the pop -- pure ABI residue, not a retbuf
   write); that store lands in the 'stack' region which keep() drops,
   ours' /GS-style push ecx slot is the same kind of noise.  The
   only KEPT write-seq divergence is the exe's intermediate retbuf
   zero-store ([arg:retbuf]=0 before the stub's data store) -- VC6
   hidden-slot init our MSVC 2022 build does not emit; final state,
   calls and ret are identical, so these sets verdict EQUAL(state)
   (still EQUAL; documented, not waived).
4. field_0 is planted 0xDEADBEEF to prove neither body touches the
   rest of the console object; this_size 0x40 (member at +0x3C, no
   vftable -- the class has no base and no virtuals, dtor comments in
   src/CLUAConsole.cpp).
"""

import struct

# exe listing literals (0x584400 listing; docs/evidence/584400.md).
EXE_CC = 0x7FC98F      # CString::CString(const CString&) -- bump path
EXE_IAT_INC = 0x847138  # __imp__InterlockedIncrement@4 (not fired: stub)

FIELD_0_SENTINEL = 0xDEADBEEF

CASE = {
    'name': 'CLUAConsole::GetCommandWord',
    'short': 'console command-word accessor: hidden retbuf + CString '
             'copy ctor from this+4',
    'exe': 0x584400,
    'ours': ('map', '?GetCommandWord@CLUAConsole@@QAE?AVCString@@XZ'),
    'convention': 'thiscall',
    'this_class': 'CLUAConsole',
    'this_size': 0x40,
    'members': (),
    'field_mapped': False,
    'vptr_norm': False,
    'extra': {
        'cc': EXE_CC,
        'cc_ours': ('map', '??0CString@@QAE@ABV0@@Z'),
    },
    'returns': 'ptr',
}


def build(side, inp, pe, addrs, ctx):
    from machine import BLK_LO, BLK_PTR, Machine, blk_alloc

    a = lambda n: addrs[n if side == 'orig' else n + '_ours']
    BLK_PTR[0] = BLK_LO  # per-side bump reset (c4a4fc0 idiom)
    this = blk_alloc(CASE['this_size'])
    retbuf = blk_alloc(4)

    m = Machine(side, pe, addrs[side], 'thiscall', this, CASE['this_size'],
                [('retbuf', retbuf, 4, 'ref')])

    # CStringData plant (nRefs, nDataLength, nAllocLength, chars): the
    # member CString at this+4 is just the m_pchData pointer = data+12
    # (c502b40 fixture).  Read-only by construction (note 2).
    name = inp['word']
    n = len(name)
    data = blk_alloc(12 + n + 1)
    m.uc.mem_write(data, struct.pack('<iii', inp['nrefs'], n, n)
                   + name + b'\0')
    m.uc.mem_write(this + 4, struct.pack('<I', data + 12))
    # dead-command-id sentinel: neither body may touch it (note 4).
    m.uc.mem_write(this + 0, struct.pack('<I', FIELD_0_SENTINEL))

    # The ONE call both sides make: CString copy ctor, hidden retbuf
    # as ECX-this, &this->field_4 as the stack arg (note 1); assign_ecx
    # performs the documented copy-ctor reduction (note 2).
    m.add_stub({'name': 'CString::CString(const CString&)', 'kind': 'code',
                'addr': a('cc'), 'conv': 'thiscall', 'nargs': 1,
                'pop': 4, 'action': 'assign_ecx'})
    return m


SETS = {
    # plain shared (nRefs==1) command word
    'word': dict(word=b'Explosion', nrefs=1),
    # multi-ref string: the copy must take the buffer pointer without
    # touching the refcount (the stub is symmetric -- neither side bumps)
    'multi-ref': dict(word=b'Explosion', nrefs=4),
    # longer word (no real console word is this long; just a different
    # data pointer value in the retbuf)
    'longer': dict(word=b'CreateItem', nrefs=1),
    # empty string: m_pchData still points at a real (empty) CStringData
    'empty': dict(word=b'', nrefs=1),
}
