"""0x782470 CDimm::RemoveTemporaryKey(const CString& sDirName, CResRef cResRef,
USHORT nType) -- retire one key-table entry and close the temporary add.

exe 0x782470 (thiscall, ret 0x10: sDirName ptr @E+4, 8-byte CResRef by
value @E+8..0xF, nType dword @E+0x10; ~219 bytes, complete); ours
src/CDimm.cpp:130 (RemoveTemporaryKey, 0x4b9780 in the build, same ABI:
ebp+8 sDirName, ebp+0xC..0x13 resref, ebp+0x14 nType).  The body is a
five-step sequence: the m_bTemporaryKeyAdd == TRUE UTIL_ASSERT (exe
0x11d / ours __LINE__ 130 -- legitimate line and __FILE__ divergence),
CRectKeyTable FindKey(cResRef, nType & 0xffff, 1) at this+0x24C (exe
`lea ecx,[edi+0x24c]` 0x78249b / ours `lea ecx,[esi+0x24c]` 0x4b97b6 --
also CONFIRMS CDimm.h's /* 024C */ m_cKeyTable), the pKey != NULL
UTIL_ASSERT, the entry teardown (resRef = "" then pRes/nID/field_10/
nResType/bUpdated), and the flag dance (m_bTemporaryDirAdd gate ->
RemoveFromDirectoryList(sDirName, 0), then m_bTemporaryKeyAdd = FALSE,
return TRUE).

Honest data: the retired entry is one preseeded 24-byte heap blob
(CDimmKeyTableEntry: resRef 8, pRes 4, nID 4, field_10 2, nResType 2,
bUpdated 4 -- src/CDimmKeyTable.h:13) planted in the SAME order on both
sides, so FindKey's stubbed return pointer matches absolutely and the
teardown stores are observed over recognizable bytes.  sDirName rides a
'val' cell holding a planted CString object pointer; the function only
forwards the pointer.  The by-value CResRef arg is two 4-byte 'val'
pushes (lowest address = dword 0, c4369e0 pattern).

Stubbed, forming the compared stream: CDimmKeyTable::FindKey on both
sides (exe 0x78B410 ret 0xc / ours
?FindKey@CDimmKeyTable@@QAEPAUCDimmKeyTableEntry@@ABVCResRef@@HH@Z
-- per-set `rets` picks the found entry or NULL; the hash walk and its
operator== internals are FindKey's own contract, row 0x782470 proves
the call+args: this = blk+0x24c, &cResRef = STACK*, nType raw-equal,
third arg 1) and CDimm::RemoveFromDirectoryList on both sides (exe
0x787D30 / ours ?RemoveFromDirectoryList@CDimm@@QAEHABVCString@@H@Z --
watched: this, the forwarded sDirName ptr ('arg:sDirName' both sides),
0; its return is discarded by both callers).  CUtil::UtilAssert is
stubbed NORETURN on both sides (c4022e0 precedent: an arm that reaches
UtilAssert dies at the call on both sides and compares only the
termination record -- the exe falls through its asserts while ours
int3s after, so the post-assert path is an emulation convention, not
claimed behavior; arg_cstr pins the assert-expression CONTENT, which
matches exactly: exe 0x8b9a70 / ours 'm_bTemporaryKeyAdd == TRUE',
exe 0x8b9a60 / ours 'pKey != NULL', while the line number (exe 0x11d /
0x269c vs ours 130 / 136) and __FILE__ pointer are masked -- legitimate
source-position divergence).

Invisible substrate (inline_ok=True): ours-only @__security_check_cookie
(cdecl, keep_eax) for the epilogue.  The source's `pKey->resRef = "";`
compiles to an out-of-line ??4CResRef@@QAE?AV0@PBD@Z call at 0x4b97c8
(thunk 0x407347 -> 0x6f0b90) while the exe INLINES the 8-byte zero store
(0x7824d1 `mov [ecx],edx` / 0x7824d6 `mov [ecx+4],edx` off its ""
literal 0x8C5CF8, loop breaking at the first NUL).  No stub: ours' real
operator= runs NATIVE (its own two dword zero stores at entry+0/+4 land
byte- and granularity-identical to the exe's inline stores; the dead
ebp-0xC sret temp it writes is in the dropped stack lane).  A copy_ecx2
stub was tried first and read 7 bytes past the 1-byte "" literal into
adjacent .rdata garbage -- the native path is exact.

KNOWN-DIVERGENCE (write-seq only, settles EQUAL(state)): the exe stores
field_10/nResType as two WORDs (0x782511 `mov word [eax+0x10],bx`,
0x782515 `mov word [eax+0x12],0xffff`) while ours fuses the adjacent
halfword constants into one dword (0x4b97db `movl $0xffff0000,0x10(
%edi)`) -- identical bytes (c45fed0/c57e490 fused-store precedent);
every other kept record matches one-for-one, so the hit sets report
EQUAL(state) with the write-seq delta being exactly that store.

Sets: 'hit-dir-add' (flags 1/1, FindKey hit: teardown stores,
RemoveFromDirectoryList called, both flags cleared, ret 1),
'hit-no-dir' (flags 1/0: teardown stores, no RFDL call, key flag
cleared), 'miss-assert' (flags 1/1, FindKey returns NULL -> the
pKey != NULL assert terminates both sides at the identical recorded
termination), 'flag-assert' (m_bTemporaryKeyAdd FALSE -> the first
assert terminates both sides).

Precedents: c4022e0 (UtilAssert noreturn-both-sides), c4286b0
(copy_ecx2 CResRef assign substrate), c786080 (CDimm this fixture,
layout live-checks, security cookie), c4369e0 (by-value CResRef = two
'val' pushes).
"""

import struct
from pathlib import Path

# Frozen exe-side addresses (listing-verified; the exe image never
# changes).  Ours resolves live through the build map by symbol.
EXE = {
    'fk': 0x78B410,    # CDimmKeyTable::FindKey(const CResRef&, int, BOOL)
    'ua': 0x780C00,    # CUtil::UtilAssert(int, char const*, char const*, int)
    'rfdl': 0x787D30,  # CDimm::RemoveFromDirectoryList(const CString&, int)
}

OURS = {
    'entcs': ('map', '?EnterCriticalSection@@YAXPAUCRITICAL_SECTION@@@Z'),
    'levcs': ('map', '?LeaveCriticalSection@@YAXPAUCRITICAL_SECTION@@@Z'),
    'fk': ('map', '?FindKey@CDimmKeyTable@@QAEPAUCDimmKeyTableEntry@@ABVCResRef@@HH@Z'),
    'ua': ('map', '?UtilAssert@CUtil@@SAXHPBD00@Z'),
    'rfdl': ('map', '?RemoveFromDirectoryList@CDimm@@QAEHABVCString@@H@Z'),
    'sec': ('map', '@__security_check_cookie@4'),
}

CASE = {
    'name': 'CDimm::RemoveTemporaryKey',
    'short': 'CDimm::RemoveTemporaryKey',
    'exe': 0x782470,
    'ours': 'CDimm::RemoveTemporaryKey',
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
    # `cmp byte [edi+0x2a5],1` 0x782486 / `cmp byte [edi+0x2a6],1`
    # 0x78251f; key table base `lea ecx,[edi+0x24c]` 0x78249b).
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

    # The retired entry, recognizable so the teardown stores are observed.
    entry = m.preseed_heap(0x18, b'OLDRSRC1' + struct.pack(
        '<IiHHi', 0xDEAD0000, 77, 0x1111, 0x3333, 1), 0x5A)

    rb = inp['res'].encode('latin-1')[:8].ljust(8, b'\0')
    m.uc.mem_write(this + 0x2A5, struct.pack('<B', inp['key_add']))
    m.uc.mem_write(this + 0x2A6, struct.pack('<B', inp['dir_add']))
    m.uc.mem_write(reslo, rb[:4])
    m.uc.mem_write(reshi, rb[4:])
    m.uc.mem_write(ntype, struct.pack('<I', inp['ntype']))
    m.uc.mem_write(sdncell, struct.pack('<I', sdnobj))

    hide = {'inline_ok': True}

    def stub(name, key, nargs, pop, **kw):
        spec = {'name': name, 'kind': 'code', 'addr': a[key],
                'conv': 'thiscall', 'nargs': nargs, 'pop': pop}
        spec.update(kw)
        m.add_stub(spec)

    # --- watched, scripted callees (the compared stream) ---------------
    # FindKey(this+0x24C, &cResRef, nType & 0xffff, 1): per-set rets picks
    # the found entry or NULL.  raw args align on both sides: this =
    # blk+0x24c, &cResRef = STACK*, nType pushed masked on both sides,
    # third arg 1.
    stub('CDimmKeyTable::FindKey', 'fk', 3, 12,
         rets=[entry] if inp['hit'] else [], default={'ret': 0})
    # RemoveFromDirectoryList(sDirName, 0): watched, this + forwarded
    # pointer ('arg:sDirName' both sides) + 0; return discarded.
    stub('CDimm::RemoveFromDirectoryList', 'rfdl', 2, 8,
         default={'ret': 0})

    # --- CUtil::UtilAssert: noreturn on both sides (c4022e0) -----------
    # cdecl 4 args: line masked to 0 (exe 0x11d/0x269c vs ours 130/136 --
    # legitimate source-position divergence; arg_masks are WIDTH masks,
    # value 0 neutralizes: c409090 [0]*11 precedent), __FILE__ ptr masked
    # to 0 (different path), expression ptr via arg_cstr (CONTENT matches
    # exactly), 4th arg 0 compares.  Arms that reach an assert terminate
    # both sides at the identical recorded termination.
    m.add_stub({'name': 'CUtil::UtilAssert', 'kind': 'code', 'addr': a['ua'],
                'conv': 'cdecl', 'nargs': 4, 'pop': 16, 'noreturn': True,
                'arg_masks': [0, 0, None, None],
                'arg_cstr': [None, None, True, None]})

    # --- invisible substrate -------------------------------------------
    if side == 'ours':
        # pKey->resRef = "" is an out-of-line ??4CResRef call here (thunk
        # 0x407347 -> 0x6f0b90): runs NATIVE, no stub -- its two dword
        # zero stores at entry+0/+4 record byte/granularity-identical to
        # the exe's inline stores; the dead ebp-0xC sret temp it writes is
        # in the dropped stack lane.
        m.add_stub({'name': '__security_check_cookie', 'kind': 'code',
                    'addr': a['sec'], 'conv': 'cdecl', 'nargs': 0,
                    'pop': 0, 'default': {'ret': 0}, 'keep_eax': True,
                    **hide})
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
    # Both flags set, FindKey hit: teardown stores + RFDL call + flags
    # cleared + ret 1.  EQUAL(state): the fused field_10/nResType store.
    'hit-dir-add': dict(res='AR4103', ntype=3, key_add=1, dir_add=1,
                        hit=True),
    # Directory flag clear: no RFDL call; key flag still cleared.
    'hit-no-dir': dict(res='AR4103', ntype=3, key_add=1, dir_add=0,
                       hit=True),
    # FindKey miss -> pKey != NULL assert terminates both sides.
    'miss-assert': dict(res='AR4103', ntype=3, key_add=1, dir_add=1,
                        hit=False),
    # m_bTemporaryKeyAdd != TRUE -> the first assert terminates both sides.
    'flag-assert': dict(res='AR4103', ntype=3, key_add=0, dir_add=1,
                        hit=True),
}
