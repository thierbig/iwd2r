"""0x78A900 CResFile::UnCache -- release one cache count under the
res-cache critical section, then hand the index to CResCache.

void CResFile::UnCache()
thiscall; plain `ret` (0 stack args).

exe 0x78A900 (listing-verified): `mov eax,[0x8cf6d8]` 0x78a900
g_pChitin; `add eax,0x35c` &CRITICAL_SECTION 0x78a906; EnterCS through
IAT 0x8472cc 0x78a90e; `mov eax,[esi+0xc]` 0x78a914 m_nCacheCount;
`cmp eax,1 / ja 0x78a925` 0x78a917-0x78a91a -- > 1: `dec eax; mov
[esi+0xc],eax` 0x78a925-0x78a926, else `mov dword ptr [esi+0xc],0`
0x78a91c (the <=1 -> 0 arm); LeaveCS through IAT 0x8472c8 0x78a936;
`mov edx,[esi+0x10]` 0x78a941 m_nIndex; `lea ecx,[eax+0x632]`
(&cDimm.cResCache) 0x78a945; `call 0x78c130` 0x78a94b
(CResCache::AccessFileInCache(UINT), callee pops the arg -- no caller
esp fixup before `pop esi; ret` 0x78a950-0x78a951).

ours 0x6efee0 (disasm-verified, ?UnCache@CResFile@@QAEXXZ): g_pChitin
[0xecc280] +0x35c, EnterCS cdecl call 0x4124ae 0x6efeee; the SAME
branch folded branchless -- `mov ecx,1; cmp ecx,eax; lea edx,[eax-1];
sbb eax,eax; and eax,edx` 0x6efef6-0x6eff02 (CF set iff 1 < count, so
count > 1 ? count-1 : 0, identical semantics) -- then ONE store `mov
[esi+0xc],eax` 0x6eff04, exactly like the exe's single store per arm;
LeaveCS cdecl 0x40e39f, both CS arg pushes cleaned by `add esp,8`
0x6eff1d; `push [esi+0x10]` 0x6eff20 m_nIndex (IDENTICAL +0x10 offset);
`lea ecx,[ecx+0x632]` 0x6eff23; `call 0x40b91f` 0x6eff29 (ILT ->
?AccessFileInCache@CResCache@@QAEXI@Z 0x6eb1d0, callee pops).

The chitin offsets match the exe exactly (+0x35C cs, cDimm.cResCache
+0x632, m_nCacheCount +0xC, m_nIndex +0x10) -- the case drives both
sides' real loads/stores against one planted chitin blob and one this
blob, so any ours-side layout drift lands as a DIFF.  AccessFileInCache
is a watched symmetric stub (both sides always fire it; the compared
stream pins the m_nIndex argument token); its real body (the live
chitin key-table walk) is out of fixture reach.

Sets: 'unc-zero' (count 0 -> stays 0), 'unc-one' (count 1 -> the <=1
arm, -> 0), 'unc-many' (count 5 -> decrement, -> 4); m_nIndex planted
per set so the stub arg compares real values.

Precedents: c789950 (same-shape fixture: g_pChitin ('map') plant +
fixed chitin band 0x10048000 + IAT-vs-cdecl EnterCriticalSection/
LeaveCriticalSection stub pair + ours PDB member-offset asserts),
c787ba0 (CloseFile/ watched-callee stub shape).
"""

import struct
from pathlib import Path

CASE = {
    'name': 'CResFile::UnCache',
    'short': 'CResFile::UnCache',
    'exe': 0x78A900,
    'ours': ('map', '?UnCache@CResFile@@QAEXXZ'),
    'convention': 'thiscall',
    'this_class': 'CResFile',
    'this_size': 0x3C,
    'members': ('m_nCacheCount', 'm_nIndex'),
    'field_mapped': False,
    'extra': {
        'gchitin_orig': 0x8CF6D8,
        'gchitin_ours': ('map', '?g_pChitin@@3PAVCChitin@@A'),
        'ecs_orig': 0x8472CC,      # EnterCriticalSection IAT slot
        'ecs_ours': ('map',
                     '?EnterCriticalSection@@YAXPAUCRITICAL_SECTION@@@Z'),
        'lcs_orig': 0x8472C8,      # LeaveCriticalSection IAT slot
        'lcs_ours': ('map',
                     '?LeaveCriticalSection@@YAXPAUCRITICAL_SECTION@@@Z'),
        'afc_orig': 0x78C130,      # CResCache::AccessFileInCache(UINT)
        'afc_ours': ('map', '?AccessFileInCache@CResCache@@QAEXI@Z'),
    },
    'returns': 'void',
}

# cc = m_nCacheCount (this+0xC) / idx = m_nIndex (this+0x10)
SETS = {
    'unc-zero': dict(cc=0, idx=0x2A),
    'unc-one': dict(cc=1, idx=0x31),
    'unc-many': dict(cc=5, idx=0x4D),
}


def build(side, inp, pe, addrs, ctx):
    from machine import BLK_LO, BLK_PTR, Machine, blk_alloc

    BLK_PTR[0] = BLK_LO
    pack = struct.pack
    a = lambda n: addrs[n + ('_ours' if side == 'ours' else '_orig')]
    pdb = Path(pe.path).with_suffix('.pdb')

    size = max(CASE['this_size'], ctx.get('our_end') or 0)
    this = blk_alloc(size)

    if side == 'ours':
        import layout
        rf = layout.our_offsets(pdb, 'CResFile')
        assert rf['m_nCacheCount'][0] == 0xC, rf
        assert rf['m_nIndex'][0] == 0x10, rf

    m = Machine(side, pe, addrs[side], CASE['convention'], this, size, [])

    m.uc.mem_write(this + 0xC, pack('<I', inp['cc']))
    m.uc.mem_write(this + 0x10, pack('<I', inp['idx']))

    # g_pChitin -> fixed band blob (pre-mapped by the harness, c789710
    # pattern); CRITICAL_SECTION at +0x35C, cDimm.cResCache at +0x632
    chitin = 0x10048000
    m.uc.mem_write(a('gchitin'), pack('<I', chitin))

    def stub(name, addr, conv, nargs, pop, **kw):
        d = {'name': name, 'kind': 'code', 'addr': addr, 'conv': conv,
             'nargs': nargs, 'pop': pop}
        d.update(kw)
        m.add_stub(d)

    if side == 'orig':
        stub('ecs', a('ecs'), 'stdcall', 1, 4, kind='iat', inline_ok=True,
             default={'ret': 0})
        stub('lcs', a('lcs'), 'stdcall', 1, 4, kind='iat', inline_ok=True,
             default={'ret': 0})
    else:
        stub('ecs', a('ecs'), 'cdecl', 1, 0, inline_ok=True,
             default={'ret': 0})
        stub('lcs', a('lcs'), 'cdecl', 1, 0, inline_ok=True,
             default={'ret': 0})

    # --- watched callee (the compared stream) ---------------------------
    # AccessFileInCache(m_nIndex); void return, callee pops the arg.
    stub('CResCache::AccessFileInCache', a('afc'), 'thiscall', 1, 4,
         default={'ret': 0})

    return m
