"""Differential emu case: CLUAConsole::EncodeCommandWord (exe 0x5844E0).

Vanilla: file-scope helper `CString EncodeCommandWord(CString sText)` --
the debug-console cheat-word obfuscator.  Per byte i: c' = (c+8)*2 written
back through SetAt(i, c'); returns a copy of the transformed string.
Ours: free function with the same friendly name, identical byte math
(`add al,8; add al,al` both sides; b'\\x80' -> 0x10 on both, signed-char
C++ wrap included).

ABI observation (finding, harmless, unobservable in-emu): the exe body
exits `ret 0x8` -- callee pops the hidden sret slot AND the by-value
CString slot -- despite the __cdecl mangling
`?EncodeCommandWord@@YA?AVCString@@V1@@Z`; ours compiles true cdecl
(`ret`, caller pops).  BOTH sides destroy the by-value param in the
CALLEE (MSVC UDT-by-value rule: exe dtor 0x7FCC1A on [esp+0x1c], ours
dtor on [ebp+0xc] -- same slot, same rule).  The harness pushes args and
RET_MAGIC and only reads EAX after the target's ret (machine.py
Machine.start) -- there is no ESP-cleanup expectation, so the divergence
never surfaces.  Bonus: the shipped exe has ZERO references to 0x5844E0
(scanned: no e8 call, no e9 jmp, no push-imm/mov-imm anywhere) -- the
vanilla helper is dead code; ours keeps it live.

SetAt runs NATIVE on both sides (no stub, deliberately):
- exe SetAt 0x7FD114 first calls helper 0x7FCBC3, which tests the
  CStringData refcount `cmp [esi-0xc],1 / jle` -- plant() writes
  nRefs=1, the helper takes the `jle` no-op path (pop/pop/ret), and
  SetAt degenerates to `mov BYTE PTR [eax+edx],cl`: one real byte write
  into the planted blob.
- ours inlines the identical byte write (no SetAt call at all).
So the encode transform itself is the compared observable: the state
write sequence (region, off, 1, byte') must match byte-for-byte.

Stubbed callees (RECORDED on both sides; args normalize identically):
- cc   CString::CString(const CString&) on the return path
  `sret <- param` (exe 0x7FC98F; ours reaches the real body through an
  ILT thunk).  `assign_ecx` + deref: stores the param slot's VALUE
  (blob ptr) through ECX (= sret), returns ECX.  this=sret is the same
  blk address on both sides; the stack arg normalizes to 'STACK*', so
  the call record is comparable (unlike c5840e0, where the temp lived
  on per-side frames).  Its [sret] = blob store is a compared state
  write into the 'arg:sret' region.
- dtor ~CString() on the by-value param slot (exe 0x7FCC1A; ours via
  ILT thunk).  Plain stub; this = &paramSlot -> 'STACK*' both sides.

Fixture: the by-value CString parameter is a pointer to its data block,
so the stack slot carries blob+12 and plant() writes the 12-byte
CStringData header (nRefs=1, nDataLength=len, nAlloc=0x40) + data + NUL
at blob+12-12 = blob -- the exe's length read [eax-8] then sees
nDataLength.  0x100 zero bytes after the NUL keep later blk allocations
from touching this blob's payload.
"""

import struct

CASE = {
    'name': 'CLUAConsole::EncodeCommandWord',
    'short': 'EncodeCommandWord',
    'exe': 0x5844E0,
    'ours': 'EncodeCommandWord',
    'convention': 'cdecl',
    'this_class': None,
    'this_size': 0,
    'members': (),
    'field_mapped': False,
    'returns': 'u32',
    'extra': {
        'cc_orig': 0x7FC98F,
        'cc_ours': ('map', '??0CString@@QAE@ABV0@@Z'),
        'dtor_orig': 0x7FCC1A,
        'dtor_ours': ('map', '??1CString@@QAE@XZ'),
    },
}

SETS = {
    'set1-firstaid': dict(cmd=b'firstaid'),
    'set2-hans': dict(cmd=b'HANS'),
    'set3-empty': dict(cmd=b''),
    'set4-highbyte': dict(cmd=b'\x80'),
    'set5-xyzzy': dict(cmd=b'xyzzy'),
}


def build(side, inp, pe, addrs, ctx):
    from machine import BLK_LO, BLK_PTR, Machine, blk_alloc

    BLK_PTR[0] = BLK_LO
    n = len(inp['cmd'])
    sret = blk_alloc(4)
    blob = blk_alloc(25 + n)
    m = Machine(side, pe, addrs[side], 'cdecl', 0, 0, [
        ('sret', sret, 4, 'ref'),
        ('sText', blob + 12, 4, 'ref'),
    ])

    def plant(ptr, data):
        # CStringData header (nRefs=1, nDataLength, nAlloc) + data + NUL.
        m.uc.mem_write(ptr - 12, struct.pack('<iii', 1, len(data), 0x40)
                       + data + b'\0')
    plant(blob + 12, inp['cmd'])
    m.uc.mem_write(blob + 12 + n + 1, bytes(0x100))

    # Return-path copy ctor: sret <- param slot (both sides).
    m.add_stub({'name': 'cc', 'kind': 'code', 'addr': addrs['cc_' + side],
                'conv': 'thiscall', 'action': 'assign_ecx', 'deref': True,
                'nargs': 1, 'pop': 4})
    # Callee-side dtor of the by-value param slot (both sides).
    m.add_stub({'name': 'dtor', 'kind': 'code',
                'addr': addrs['dtor_' + side], 'conv': 'thiscall',
                'nargs': 0, 'pop': 0, 'default': {'ret': 0}})
    return m
