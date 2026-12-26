"""0x781100 CUtil::Find(sString, ch, start) [static, cdecl].

Substring search over a VC6 CString with a DBCS-aware skip arm
(src/CUtil.cpp).  Exe listing (0x781100):

- gate BEFORE the loop: 0x781100 loads g_pChitin (0x8CF6D8), 0x78110B
  reads the DBCS flag at [g_pChitin+0x1A0]; when set, 0x781117 calls
  IsDBCSLeadByte on the SEARCH CHAR (ebx, IAT slot 0x8472AC) and a hit
  (jne 0x78116A) returns -1 without scanning.  A lead-byte ch never
  matches -- the exe gates on ch, not on the string.
- loop 0x781122: edi = &sString, esi = start, ebp = [m_pchData-8]
  (VC6 CStringData nDataLength); start >= len -> -1.  Per char the flag
  is re-read (0x781133) and IsDBCSLeadByte(s[i]) short-circuits to the
  skip arm (0x78115B inc esi + 0x781165 inc esi = two-byte advance);
  otherwise s[i] is compared against bl and a hit returns esi
  (0x781172 mov eax,esi).  Miss path: or eax,-1 at 0x78116D.  Plain
  ret -- callee pops nothing (cdecl).
- The string is read-only: Find writes nothing anywhere, so every set
  lands EQUAL(state) via empty state-diffs with the gate/scan/skip
  arms proven by the scripted IsDBCSLeadByte sequences below.

Fixtures (both sides identical, all case-owned):

- the CString object is the 'sString' arg cell ('ref'): [cell] =
  m_pchData -> a VC6 CStringData block (nRefs -1 at pch-12, nDataLength
  at pch-8, nAllocLength at pch-4, chars at pch), the layout both
  compilers' inlined GetLength/operator[] read (c410b40 recipe).
- g_pChitin is repointed at a case block with the flag byte planted at
  +0x1A0 (exe literal; ours' CChitin::field_1A0 asserted == 0x1a0 via
  the PDB at build time).
- IsDBCSLeadByte is hooked on both sides (exe at the IAT slot
  0x8472AC, stdcall; ours at the win32_stubs shim ?IsDBCSLeadByte@@YAHE@Z,
  cdecl), inline_ok (the hook addresses differ), with a per-set scripted
  'rets' sequence: the same calls in the same order consume the same
  values on both sides (gate-on-ch first, then the string bytes), so
  any control-flow divergence shows up as a ret or call-count diff.

Set 'dbcs-lead-ch' is the stub-ret FLIP: ret 1 on the gate call drives
the exe straight to the -1 path (0x781120 jne 0x78116A) and ours to the
added gate; 'dbcs-skip' drives the two-byte advance arm (lead 1 on the
0x81 byte at index 0, hit at index 2).
"""

import struct
from pathlib import Path

CASE = {
    'name': 'CUtil::Find',
    'short': 'CUtil::Find',
    'exe': 0x781100,
    'ours': 'CUtil::Find',
    'convention': 'cdecl',
    'this_class': None,
    'this_size': 8,
    'members': (),
    'field_mapped': False,
    'extra': {
        'gchitin': 0x8CF6D8,          # exe g_pChitin (read at 0x781100)
        'gchitin_ours': ('map', '?g_pChitin@@3PAVCChitin@@A'),
        'isdbcs': 0x8472AC,           # exe IAT slot of IsDBCSLeadByte
        'isdbcs_ours': ('map', '?IsDBCSLeadByte@@YAHE@Z'),
    },
    'returns': 'u32',
}


def build(side, inp, pe, addrs, ctx):
    from machine import BLK_LO, BLK_PTR, Machine, blk_alloc
    a = lambda n: addrs[n if side == 'orig' else n + '_ours']
    pdb = Path(pe.path).with_suffix('.pdb')

    BLK_PTR[0] = BLK_LO
    anchor = blk_alloc(8)
    cs = blk_alloc(4)              # the CString object: [cs] = m_pchData
    chb = blk_alloc(4)
    stb = blk_alloc(4)
    s = inp['str']
    sdata = blk_alloc(12 + len(s))  # VC6 CStringData header + chars
    pch = sdata + 12
    chitin = blk_alloc(0x1B0)

    if side == 'ours':
        import layout
        flag_rel = layout.our_offsets(pdb, 'CChitin')['field_1A0'][0]
        assert flag_rel == 0x1A0, 'CChitin::field_1A0 == 0x1a0'
    else:
        flag_rel = 0x1A0           # exe reads [g_pChitin+0x1a0] at 0x78110B

    m = Machine(side, pe, addrs['orig' if side == 'orig' else 'ours'],
                'cdecl', anchor, 8,
                [('sString', cs, 4, 'ref'),
                 ('ch', chb, 4, 'val'),
                 ('start', stb, 4, 'val')])
    m.set_arg('sString', 0, struct.pack('<I', pch))
    m.set_arg('ch', 0, struct.pack('<B', inp['ch']))
    m.set_arg('start', 0, struct.pack('<i', inp['start']))

    m.uc.mem_write(sdata, struct.pack('<iii', -1, len(s), len(s)))
    m.uc.mem_write(pch, s)
    m.uc.mem_write(a('gchitin'), struct.pack('<I', chitin))
    m.uc.mem_write(chitin + flag_rel, struct.pack('<B', inp['dbcs_flag']))

    m.add_stub({'name': 'IsDBCSLeadByte',
                'kind': 'iat' if side == 'orig' else 'code',
                'addr': a('isdbcs'),
                'conv': 'stdcall' if side == 'orig' else 'cdecl',
                'nargs': 1, 'pop': 4 if side == 'orig' else 0,
                'inline_ok': True,
                'rets': inp['dbcs_rets']})
    return m


SETS = {
    # DBCS flag off: straight scan, no import call on either side
    'plain-find':   dict(str=b'aXbXe', ch=0x58, start=0, dbcs_flag=0,
                         dbcs_rets=[0]),
    'plain-notfound': dict(str=b'aXbXe', ch=0x5A, start=0, dbcs_flag=0,
                           dbcs_rets=[0]),
    'plain-start':  dict(str=b'aXbXe', ch=0x58, start=3, dbcs_flag=0,
                         dbcs_rets=[0]),
    # DBCS on, no lead bytes: gate(ch) + per-char calls, hit at index 1
    'dbcs-scan':    dict(str=b'aXbXe', ch=0x58, start=0, dbcs_flag=1,
                         dbcs_rets=[0, 0, 0]),
    # FLIP: gate call returns 1 -> both sides bail to -1 before scanning
    'dbcs-lead-ch': dict(str=b'aXbXe', ch=0x58, start=0, dbcs_flag=1,
                         dbcs_rets=[1]),
    # lead byte at index 0: two-byte advance arm, hit at index 2
    'dbcs-skip':    dict(str=b'\x81aXbe', ch=0x58, start=0, dbcs_flag=1,
                         dbcs_rets=[0, 1, 0]),
}
