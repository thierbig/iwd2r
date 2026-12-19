"""emu case 0x4E7290 CImmunitiesWeapon::Unmarshal(BYTE* data, ULONG nSize).

exe (listing-verified /tmp/task118/4E7290.txt, 0x4E7290..0x4E733D): divides
nSize by sizeof(CWeaponIdentification)=14 (magic mul + a real `div 0xe` for
the remainder), asserts nSize % 14 == 0 (UtilAssert 0x780C00), then for each
of nSize/14 records: operator new 14 bytes (0x7FC95B, `add esp,4` caller),
zero-inits the node (word[eax], dword[eax+2/+6/+a]), copies the 14-byte
record from data + i*14 (3 dwords + word), and AddTail()s it (0x7FBE4E) into
this CPtrList member.  `this` is only ever forwarded to AddTail, so a fresh
scratch block suffices; the function returns void (`ret 8`).

ours (src/CImmunities.cpp:235, compiled body 0x61c580 in our build): same
magic divide, same per-element loop; the zero-init runs through our real
CWeaponIdentification default ctor (0x61b440) whose stores are exactly the
exe's inlined ones, and the record copy is field-by-field (word@0, dword@2,
dword@6, dword@0xa) instead of the exe's struct-copy granularity (dword@0/4/8,
word@0xc) -- both cover the same touching 14-byte span, which run.py's
touching-write coalescing merges into equal write sets.

Stubbed on both sides:
- operator new `bump_new` (exe 0x7FC95B / ours ??2@YAPAXI@Z): identical fixed
  bump order -> identical node addresses, so the per-element write streams and
  the AddTail argument streams line up exactly.
- CPtrList::AddTail (exe 0x7FBE4E / ours ?AddTail@CPtrList@@QAEPAU__POSITION@@PAX@Z),
  default ret 0 -- the return value is unused by both callers.

Deliberately undriven:
- the UtilAssert arm (nSize % 14 != 0): its arguments embed per-binary
  constants (exe pushes line 0x2EA=746; ours' compiled arm 0x61c600 pushes
  0xEF=239, our own __LINE__, plus a different file string), and the shapes
  diverge (exe falls through to the loop guard; ours' UTIL_ASSERT arm ends in
  int3), so no set drives it.
- the operator-new NULL-return arms on both sides (exe 0x4e72d5 -> `xor
  eax,eax; ret 8`, ours 0x61c5cf -> `xor ecx,ecx; ret 8`): bump_new never
  returns NULL and the arms return uninitialized heap-less garbage (UB on the
  real path too -- AddTail would copy from a null node); not copied.
"""

import struct

CASE = {
    'name': 'CImmunitiesWeapon::Unmarshal',
    'short': 'CImmunitiesWeapon-Unmarshal',
    'exe': 0x4E7290,
    'ours': ('map', '?Unmarshal@CImmunitiesWeapon@@QAEXPAEI@Z'),
    'convention': 'thiscall',
    'this_class': None,
    'this_size': 0x10,
    'members': (),
    'field_mapped': False,
    'returns': 'void',
    'extra': {
        'nw': 0x7FC95B,
        'nw_ours': ('map', '??2@YAPAXI@Z'),
        'at': 0x7FBE4E,
        'at_ours': ('map', '?AddTail@CPtrList@@QAEPAU__POSITION@@PAX@Z'),
    },
}


def build(side, inp, pe, addrs, ctx):
    from machine import Machine, blk_alloc

    a = lambda n: addrs[n if side == 'orig' else n + '_ours']
    data = inp['data']
    blob = blk_alloc(max(len(data), 1))
    nsz = blk_alloc(4)
    this = blk_alloc(0x10)
    m = Machine(side, pe, addrs[side], 'thiscall', this, 0x10,
                [('data', blob, max(len(data), 1), 'ref'),
                 ('nSize', nsz, 4, 'val')])
    m.uc.mem_write(blob, data)
    m.set_arg('nSize', 0, struct.pack('<I', inp['nSize']))
    m.add_stub({'name': 'operator_new', 'kind': 'code', 'addr': a('nw'),
                'conv': 'cdecl', 'nargs': 1, 'pop': 0,
                'arg_masks': [None], 'action': 'bump_new'})
    m.add_stub({'name': 'CPtrList::AddTail', 'kind': 'code', 'addr': a('at'),
                'conv': 'thiscall', 'nargs': 1, 'pop': 4,
                'arg_masks': [None], 'default': {'ret': 0},
                'inline_ok': True})
    return m


def _elems(n):
    out = bytearray()
    for i in range(n):
        for j in range(14):
            out.append((i * 0x21 + j * 0x0B + (i << 4)) & 0xFF)
    return bytes(out)


SETS = {
    'count0': dict(data=b'', nSize=0),
    'one': dict(data=bytes.fromhex('3412efcdab89674523019abcdef0'), nSize=14),
    'three': dict(data=_elems(3), nSize=42),
    'six': dict(data=_elems(6), nSize=84),
}
