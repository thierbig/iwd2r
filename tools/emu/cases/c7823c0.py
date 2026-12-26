"""0x7823C0 CDimm::AddTemporaryKey(const CString& sDirName, CResRef cResRef,
USHORT nType) -- open a temporary key-table add for one directory.

exe 0x7823C0 (thiscall, ret 0x10: sDirName ptr @E+4, 8-byte CResRef by
value @E+8..0xF, nType dword @E+0x10); ours src/CDimm.cpp:98
(AddTemporaryKey, 0x4b48b0 in the build, same ABI: ebp+8 sDirName,
ebp+0xC..0x13 resref, ebp+0x14 nType).  The body mirrors the exe
step-for-step: the m_bTemporaryKeyAdd == FALSE UTIL_ASSERT (exe
`test al,al; je` 0x7823c4..0x7823cc, call 0x7823df / ours
`cmpb $0,0x2a5(%esi); jne` 0x4b48b6, call thunk 0x4069ec -- legitimate
line and __FILE__ divergence: exe 0xec/0xf9 vs ours 102/115),
FindDirectoryInDirectoryList(sDirName) at exe 0x7823ee (`call 0x786080`)
/ ours 0x4b48c4 (thunk 0x41a5cd -> 0x4b7130), the DIMM_NOT_IN_DIRECTORY_LIST
(== 0x50, src/CDimm.h:9) branch -- not-found: m_bTemporaryDirAdd = 1
(exe 0x7823fd / ours 0x4b48d3) + AddToDirectoryList(sDirName, 0) at exe
0x782404 (`call 0x782240`) / ours 0x4b48da (thunk 0x405f10 ->
0x4b4970); found: flag = 0 (exe 0x78240b / ours 0x4b48e1), a SECOND
FindDirectoryInDirectoryList at exe 0x782415 / ours 0x4b48eb, the
dirValue != 0x50 UTIL_ASSERT (exe 0x782432 / ours 0x4b4942), the AddKey
argument build -- exe 0x78244b..0x78244e pushes (~idx)<<20 (not edi /
shl edi,0x14 at 0x782446/0x782448), nType raw, resref dwords -- / ours
0x4b48f6..0x4b4908 (not %eax / shl $0x14 / push id,nType,d1,d0, NO
copy ctor: both sides forward the by-value param dwords directly),
CDimmKeyTable::AddKey(cResRef, nType, (~idx)<<20) at this+0x24C (exe
`lea ecx,[esi+0x24c]` 0x78244f, call 0x78aef0 / ours
`lea 0x24c(%esi)` 0x4b48f8, call thunk 0x405105 -> 0x4bc2c0 -- also
CONFIRMS CDimm.h's /* 024C */ m_cKeyTable), then m_bTemporaryKeyAdd = 1
(exe 0x78245a / ours 0x4b4910), return 1, ret 0x10 (exe 0x782468 /
ours 0x4b491e).  No security cookie on either side.

Stubbed, forming the compared stream: CDimm::FindDirectoryInDirectoryList
on both sides (exe 0x786080 -- row 0x786080 proves the call: this, the
forwarded sDirName ptr, callee pops 4; per-set `rets` scripts the index
or the 0x50 sentinel), CDimm::AddToDirectoryList on both sides (exe
0x782240 / ours ?AddToDirectoryList@CDimm@@QAEHABVCString@@H@Z -- sDirName
'arg:sDirName' both sides + 0; return discarded by both callers: exe
0x782404 jumps past eax, ours 0x4b48da likewise) and CDimmKeyTable::AddKey
on both sides (exe 0x78AEF0 / ours ?AddKey@CDimmKeyTable@@QAEHVCResRef@@GI@Z
-- raw args align: resref d0, resref d1, nType full-dword push both sides
(exe `mov eax,[esp+0x18]` 0x78243a / ours `push 0x14(%ebp)` 0x4b4902),
(~idx)<<20 dword both sides; small planted nType keeps the USHORT slot
raw-equal).  CUtil::UtilAssert stubbed NORETURN on both sides
(c4022e0 precedent: the exe falls through its asserts while ours int3s
after, so the post-assert path is an emulation convention, not claimed
behavior; arg_cstr pins the expression CONTENT -- exe 0x8b9a44 / ours
'm_bTemporaryKeyAdd == FALSE', exe 0x8b99f0 / ours 'dirValue !=
DIMM_NOT_IN_DIRECTORY_LIST' -- while line (exe 0xec/0xf9 vs ours
102/115) and __FILE__ pointer are masked).

Honest data: sDirName rides a 'val' cell holding a planted CString
object pointer (c782470 pattern); the by-value CResRef arg is two 4-byte
'val' pushes (lowest address = dword 0, c4369e0 pattern); m_cKeyTable
rides this+0x24C as in c782470 (this fixture shape is RemoveTemporaryKey's
cloned and restubbed).

Sets: 'new-dir' (key_add 0, FindDir rets [0x50, 3]: dir add branch runs
-- flag 1 + AddToDirectoryList -- then the rescan finds idx 3, AddKey
gets (~3)<<20 = 0xffc00000, ret 1), 'existing-dir' (rets [7, 7]: no
dir add, flag 0, AddKey (~7)<<20, ret 1), 'idx0' (rets [0, 0]: AddKey
(~0)<<20 = 0xfff00000, ret 1), 'assert-flag' (m_bTemporaryKeyAdd set ->
the first assert terminates both sides), 'assert-miss' (rets [0x50,
0x50]: dir add branch runs, the rescan still misses -> the second assert
terminates both sides).

Precedents: c782470 (this fixture shape: CDimm this, layout live-checks
0x2A5/0x2A6/0x24C, UtilAssert noreturn, by-value CResRef = two 'val'
pushes), c786080 (FindDirectoryInDirectoryList contract), c4022e0
(UtilAssert noreturn-both-sides).
"""

import struct
from pathlib import Path

# Frozen exe-side addresses (listing-verified; the exe image never
# changes).  Ours resolves live through the build map by symbol.
EXE = {
    'fdl': 0x786080,   # CDimm::FindDirectoryInDirectoryList(const CString&)
    'ua': 0x780C00,    # CUtil::UtilAssert(int, char const*, char const*, int)
    'adtl': 0x782240,  # CDimm::AddToDirectoryList(const CString&, BOOL)
    'ak': 0x78AEF0,    # CDimmKeyTable::AddKey(CResRef, USHORT, RESID)
}

OURS = {
    'entcs': ('map', '?EnterCriticalSection@@YAXPAUCRITICAL_SECTION@@@Z'),
    'levcs': ('map', '?LeaveCriticalSection@@YAXPAUCRITICAL_SECTION@@@Z'),
    'fdl': ('map', '?FindDirectoryInDirectoryList@CDimm@@QAEHABVCString@@@Z'),
    'ua': ('map', '?UtilAssert@CUtil@@SAXHPBD00@Z'),
    'adtl': ('map', '?AddToDirectoryList@CDimm@@QAEHABVCString@@H@Z'),
    'ak': ('map', '?AddKey@CDimmKeyTable@@QAEHVCResRef@@GI@Z'),
}

CASE = {
    'name': 'CDimm::AddTemporaryKey',
    'short': 'CDimm::AddTemporaryKey',
    'exe': 0x7823C0,
    'ours': 'CDimm::AddTemporaryKey',
    'convention': 'thiscall',
    'this_class': 'CDimm',
    'this_size': 0x2A8,
    'members': ('m_cKeyTable',),
    'field_mapped': False,
    'extra': {**{k + '_orig': v for k, v in EXE.items()},
              **{k + '_ours': v for k, v in OURS.items()}},
    'returns': 'u32',
}


def build(side, inp, pe, addrs, ctx):
    from machine import BLK_LO, BLK_PTR, Machine, blk_alloc

    BLK_PTR[0] = BLK_LO
    src = EXE if side == 'orig' else OURS
    suffix = '_orig' if side == 'orig' else '_ours'
    a = {k: addrs[k + suffix] for k in src}

    # Flag offsets live-checked against the build PDB (exe literals:
    # first-assert read `test al,[esi+0x2a5]` 0x7823c4, dir-flag stores
    # 0x7823fd/0x78240b, key-flag store 0x78245a; key table base
    # `lea ecx,[esi+0x24c]` 0x78244f).
    if side == 'ours':
        import layout
        pdb = Path(pe.path).with_suffix('.pdb')
        di = layout.our_offsets(pdb, 'CDimm')
        assert di['m_bTemporaryKeyAdd'][0] == 0x2A5, di['m_bTemporaryKeyAdd']
        assert di['m_bTemporaryDirAdd'][0] == 0x2A6, di['m_bTemporaryDirAdd']
        assert di['m_cKeyTable'][0] == 0x24C, di['m_cKeyTable']

    size = max(CASE['this_size'], ctx.get('our_end') or 0)
    this = blk_alloc(size)
    sdncell = blk_alloc(4)      # sDirName 'val' cell: holds the object ptr
    sdnobj = blk_alloc(12)      # planted CString object {m_pchData=NULL}
    reslo = blk_alloc(4)        # by-value CResRef dword 0
    reshi = blk_alloc(4)        # by-value CResRef dword 1
    ntype = blk_alloc(4)        # nType dword (raw-equal both sides)

    m = Machine(side, pe, addrs[side], CASE['convention'], this, size,
                [('sDirName', sdncell, 4, 'val'),
                 ('resLo', reslo, 4, 'val'), ('resHi', reshi, 4, 'val'),
                 ('nType', ntype, 4, 'val')])

    rb = inp['res'].encode('latin-1')[:8].ljust(8, b'\0')
    m.uc.mem_write(this + 0x2A5, struct.pack('<B', inp['key_add']))
    m.uc.mem_write(this + 0x2A6, struct.pack('<B', 0))
    m.uc.mem_write(reslo, rb[:4])
    m.uc.mem_write(reshi, rb[4:])
    m.uc.mem_write(ntype, struct.pack('<I', inp['ntype']))
    m.uc.mem_write(sdncell, struct.pack('<I', sdnobj))

    def stub(name, key, nargs, pop, **kw):
        spec = {'name': name, 'kind': 'code', 'addr': a[key],
                'conv': 'thiscall', 'nargs': nargs, 'pop': pop}
        spec.update(kw)
        m.add_stub(spec)

    # --- watched, scripted callees (the compared stream) ---------------
    # FindDirectoryInDirectoryList(this, sDirName): per-set rets scripts
    # the directory index or the 0x50 sentinel; default = miss.
    stub('CDimm::FindDirectoryInDirectoryList', 'fdl', 1, 4,
         rets=list(inp['fdl_rets']), default={'ret': 0x50})
    # AddToDirectoryList(sDirName, 0): watched; return discarded by both
    # callers.
    stub('CDimm::AddToDirectoryList', 'adtl', 2, 8, default={'ret': 1})
    # AddKey(this+0x24C, cResRef, nType, (~idx)<<20): watched, raw args.
    stub('CDimmKeyTable::AddKey', 'ak', 4, 16, default={'ret': 1})

    # --- CUtil::UtilAssert: noreturn on both sides (c4022e0) -----------
    # cdecl 4 args: line masked to 0 (exe 0xec/0xf9 vs ours 102/115 --
    # legitimate source-position divergence), __FILE__ ptr masked to 0
    # (different path), expression ptr via arg_cstr (CONTENT matches),
    # 4th arg 0 compares.  Arms that reach an assert terminate both
    # sides at the identical recorded termination.
    m.add_stub({'name': 'CUtil::UtilAssert', 'kind': 'code', 'addr': a['ua'],
                'conv': 'cdecl', 'nargs': 4, 'pop': 16, 'noreturn': True,
                'arg_masks': [0, 0, None, None],
                'arg_cstr': [None, None, True, None]})
    # DEVIATION: ours takes the key table's lock. Ours only, so the calls are
    # stubbed but not compared.
    if side == 'ours':
        for name, key in (('EnterCriticalSection', 'entcs'),
                          ('LeaveCriticalSection', 'levcs')):
            m.add_stub({'name': name, 'kind': 'code', 'addr': a[key],
                        'conv': 'cdecl', 'nargs': 1, 'pop': 0,
                        'default': {'ret': 0}, 'inline_ok': True})

    return m


SETS = {
    # First scan misses -> dir add branch (flag 1 + AddToDirectoryList);
    # rescan finds idx 3 -> AddKey(~3<<20), key flag set, ret 1.
    'new-dir': dict(res='AR4103', ntype=3, key_add=0, fdl_rets=(0x50, 3)),
    # First scan finds idx 7 -> flag 0, no AddToDirectoryList; rescan
    # still 7 -> AddKey(~7<<20), ret 1.
    'existing-dir': dict(res='AR4103', ntype=3, key_add=0, fdl_rets=(7, 7)),
    # idx 0 exercises the ~0<<20 = 0xfff00000 id.
    'idx0': dict(res='AR4103', ntype=3, key_add=0, fdl_rets=(0, 0)),
    # m_bTemporaryKeyAdd != FALSE -> the first assert terminates both.
    'assert-flag': dict(res='AR4103', ntype=3, key_add=1, fdl_rets=()),
    # Dir add branch runs, rescan still misses -> the second assert
    # terminates both sides.
    'assert-miss': dict(res='AR4103', ntype=3, key_add=0, fdl_rets=(0x50, 0x50)),
}
