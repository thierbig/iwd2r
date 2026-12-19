"""CDimm::Release (exe 0x787BA0) - refcount drop and free-list recycling:
int thiscall(CRes* pRes).  --pRes->field_40 (+0x40); hitting 0 subtracts
pRes->nSize (+0x14) from this->field_29C (+0x29C) @0x787BB1.  count == 0
AND flags bit 0x100 @0x787BC9 -> the dump arm: flags &= ~0x100, Dump(pRes,
1, 0) (0x785C10; third arg is the just-reloaded count, i.e. 0), then if
pRes->m_pDimmKeyTableEntry (+0x10) != NULL @0x787BE2,
SetID(entry->nID [+0xC]) (0x77E630); return 0 (early arm, 0x787BF4).
Else the free-list arm: field_44 (+0x44) != 0 @0x787BFF skips the list
block; otherwise EnterCS(g_pChitin+0x2FC) (IAT 0x8472CC) @0x787C0D; flag
0x08 set @0x787C1C -> straight to LeaveCS; m_pCurrentList (+0xC) non-NULL
@0x787C22 -> RemoveAt(m_pCurrentListPos) (ecx = the list, arg [+0x48];
call 0x7FB3E3 -- ecx-preserved thiscall: ecx is loaded with
m_pCurrentList at 0x787C22 and untouched at the call) and NULL both +0xC
and +0x48; flags bit 0x04|0x10 @0x787C3A -> m_pCurrentList = &m_lFreed
(this+0xB2), m_pCurrentListPos = AddTail(pRes) (0x7FBE4E), flags |= 0x08;
LeaveCS(+0x2FC) (IAT 0x8472C8) @0x787C5A.  Tail @0x787C6D (also reached
when count != 0 or 0x100 set): gate (m_nID [+0x4C] >> 20) < m_nResFiles
(+0xE2) AND (m_nID & 0xFFF00000) < 0xFC000000 -> pResFile =
m_ppResFiles[+0xEC][id >> 20]; EnterCS(g_pChitin+0x35C); refcount
(m_nRefCount [+8]) <= 1 -> CloseFile() (0x78A080) + m_nRefCount = 0, else
--m_nRefCount; LeaveCS(+0x35C).  Returns 0 on every path.
ours ?Release@CDimm@@QAEHPAVCRes@@@Z, src/CDimm.cpp:2019 (arm-for-arm).

Fixture: this = CDimm blob in the COMPARED blk band (field_29C / m_lFreed
/ m_nResFiles / m_ppResFiles observed); pRes a blk blob (field_40 count,
field_44, nSize, flags, m_pCurrentList, m_pCurrentListPos, m_nID); the
CResFile blob (m_nRefCount +8) and the CDimmKeyTableEntry blob (nID +0xC)
are blk blobs behind the pointer fields.  m_lFreed / RemoveAt node memory
are never dereferenced: AddTail/RemoveAt are stubbed on BOTH sides (the
exe addresses are real function bodies, not E9 thunks -- first bytes 8b/56
verified; the RemoveAt identity rests on the ecx-preservation chain
0x787C22 -> 0x787C29 and the unlink shape of 0x7FB3E3: arg-vs-head [ecx+4]
/ tail [ecx+8] compares feeding node next/prev relinks).

Waivers (all listing-verified):
1. Dump / SetID / RemoveAt / AddTail / CloseFile stubbed on BOTH sides
   (exe addrs above / ours map symbols) -- all five are non-virtual
   direct calls on both sides; per-set planted rets drive nothing except
   AddTail's POSITION store into m_pCurrentListPos (0x20078000 on both
   sides, so the [+0x48] write compares equal).
2. 0x7FB3E3 / 0x7FBE4E hooked directly (see docstring: real bodies).
3. Enter/LeaveCriticalSection stubbed inline_ok on both sides; both pass
   pointers into the shared chitin blob (+0x2FC and +0x35C), exe through
   IAT slots 0x8472CC / 0x8472C8, ours through its platform wrappers
   ?EnterCriticalSection@@YAXPAUCRITICAL_SECTION@@@Z /
   ?LeaveCriticalSection@@YAXPAUCRITICAL_SECTION@@@Z (c789710 pattern).
4. Ours-only @__security_check_cookie inline_ok keep_eax (c781E60
   precedent).
"""
import struct
from pathlib import Path

CASE = {
    'name': 'CDimm::Release',
    'short': 'CDimm::Release',
    'exe': 0x787BA0,
    'ours': ('map', '?Release@CDimm@@QAEHPAVCRes@@@Z'),
    'convention': 'thiscall', 'this_class': 'CDimm', 'this_size': 0x2A8,
    'members': ('field_29C', 'm_lFreed', 'm_nResFiles', 'm_ppResFiles'),
    'field_mapped': False,
    'extra': {
        'gchitin_orig': 0x8CF6D8,
        'gchitin_ours': ('map', '?g_pChitin@@3PAVCChitin@@A'),
        'dump_orig': 0x785C10,     # CDimm::Dump(CRes*, int, int)
        'dump_ours': ('map', '?Dump@CDimm@@QAEHPAVCRes@@HH@Z'),
        'setid_orig': 0x77E630,    # CRes::SetID(RESID)
        'setid_ours': ('map', '?SetID@CRes@@QAEXI@Z'),
        'remat_orig': 0x7FB3E3,    # CObList-style unlink (see docstring)
        'remat_ours': ('map',
                       '?RemoveAt@?$CList@PAVCObject@@PAV1@@@QAEXPAU__POSITION@@@Z'),
        'addtl_orig': 0x7FBE4E,    # CObList-style AddTail(void*) -> POSITION
        'addtl_ours': ('map',
                       '?AddTail@?$CList@PAVCObject@@PAV1@@@QAEPAU__POSITION@@PAVCObject@@@Z'),
        'clfile_orig': 0x78A080,   # CResFile::CloseFile()
        'clfile_ours': ('map', '?CloseFile@CResFile@@QAEHXZ'),
        'ecs_orig': 0x8472CC,      # EnterCriticalSection IAT slot
        'ecs_ours': ('map', '?EnterCriticalSection@@YAXPAUCRITICAL_SECTION@@@Z'),
        'lcs_orig': 0x8472C8,      # LeaveCriticalSection IAT slot
        'lcs_ours': ('map', '?LeaveCriticalSection@@YAXPAUCRITICAL_SECTION@@@Z'),
        'secchk_ours': ('map', '@__security_check_cookie@4'),
    },
    'returns': 'u32',
}

# count = pRes->field_40 / flags = pRes->dwFlags / f44 = field_44 /
# cur = m_pCurrentList / pos = m_pCurrentListPos / key = key-table entry /
# nid = entry->nID / rid = pRes->m_nID / nrf = m_nResFiles /
# refc = CResFile::m_nRefCount / nsize = pRes->nSize
SETS = {
    # count 2 -> 1: no field_29C subtraction, early arm skipped (count
    # reload != 0), list block skipped (field_44 != 0); tail decrements
    'count-nonzero': dict(count=2, f44=1, rid=0x00100000, nrf=2, refc=3),
    # 0x100 + count 1 -> 0: field_29C -= nSize, dump arm, key entry hit
    'flag100-dump': dict(count=1, flags=0x100, key=1, nid=0x000F4240,
                         nsize=0x40),
    # same but m_pDimmKeyTableEntry == NULL: no SetID
    'flag100-nokey': dict(count=1, flags=0x100, nsize=0x40),
    # free-list recycle via flag 0x04: RemoveAt + AddTail, flags 0x04|0x08,
    # +0xC/+0x48 rewritten; tail then decrements the resfile refcount
    'freed-0x04': dict(count=1, flags=0x04, cur=1, pos=1,
                       rid=0x00100000, nrf=2, refc=3),
    # m_pCurrentList already NULL: AddTail arm only (no RemoveAt, +0xC
    # stays NULL), pos rewritten
    'freed-null-cur': dict(count=1, flags=0x04, pos=1,
                           rid=0x00100000, nrf=2, refc=3),
    # flag 0x10 qualifies for AddTail too; m_nResFiles 0 skips the tail
    'freed-0x10': dict(count=1, flags=0x10, cur=1, pos=1, nrf=0),
    # flag 0x08 already recycled: EnterCS(+0x2FC) / LeaveCS(+0x2FC) only
    'already-flag8': dict(count=1, flags=0x08, f44=0,
                          rid=0x00100000, nrf=2, refc=3),
    # m_nRefCount == 1: CloseFile + m_nRefCount = 0 instead of a decrement
    'resfile-close': dict(count=1, flags=0x08, f44=0,
                          rid=0x00100000, nrf=2, refc=1),
}


def build(side, inp, pe, addrs, ctx):
    from machine import BLK_LO, BLK_PTR, Machine, blk_alloc

    BLK_PTR[0] = BLK_LO
    pack = struct.pack
    a = lambda n: addrs[n + ('_ours' if side == 'ours' else '_orig')]
    pdb = Path(pe.path).with_suffix('.pdb')

    size = max(CASE['this_size'], ctx.get('our_end') or 0)
    this = blk_alloc(size)
    pres = blk_alloc(0x60)     # CRes: +4 flags / +0xC list / +0x10 entry /
                               # +0x14 nSize / +0x40 count / +0x44 f44 /
                               # +0x48 pos / +0x4C id
    presfile = blk_alloc(0x10)  # CResFile: m_nRefCount at +8
    kentry = blk_alloc(0x20)    # CDimmKeyTableEntry: nID at +0xC
    rfa = blk_alloc(0x10)      # m_ppResFiles: slot 1 = presfile
    m = Machine(side, pe, addrs[side], CASE['convention'], this, size,
                [('pRes', pres, 0x60, 'ref')])

    if side == 'ours':
        import layout
        di = layout.our_offsets(pdb, 'CDimm')
        off_b2 = di['m_lFreed'][0]
        off_29c = di['field_29C'][0]
        off_nrf = di['m_nResFiles'][0]
        off_pprf = di['m_ppResFiles'][0]
        # exe offsets, listing-verified: +0xB2/+0x29C/+0xE2/+0xEC;
        # CRes +4/+0xC/+0x10/+0x14/+0x40/+0x44/+0x48/+0x4C (the walk
        # above reads every one of them)
        assert off_b2 == 0xB2
        assert off_29c == 0x29C
        assert off_nrf == 0xE2
        assert off_pprf == 0xEC
        ri = layout.our_offsets(pdb, 'CRes')
        assert ri['dwFlags'][0] == 4
        assert ri['m_pCurrentList'][0] == 0xC
        assert ri['m_pDimmKeyTableEntry'][0] == 0x10
        assert ri['nSize'][0] == 0x14
        assert ri['field_40'][0] == 0x40
        assert ri['field_44'][0] == 0x44
        assert ri['m_pCurrentListPos'][0] == 0x48
        assert ri['m_nID'][0] == 0x4C
        rf = layout.our_offsets(pdb, 'CResFile')
        assert rf['m_nRefCount'][0] == 8
        ke = layout.our_offsets(pdb, 'CDimmKeyTableEntry')
        assert ke['nID'][0] == 0xC
    else:
        off_b2, off_29c, off_nrf, off_pprf = 0xB2, 0x29C, 0xE2, 0xEC

    # CRes plants (identical both sides)
    m.uc.mem_write(pres + 4, pack('<I', inp.get('flags', 0)))
    m.uc.mem_write(pres + 0x14, pack('<I', inp.get('nsize', 0x20)))
    m.uc.mem_write(pres + 0x40, pack('<I', inp.get('count', 1)))
    m.uc.mem_write(pres + 0x44, pack('<I', inp.get('f44', 0)))
    m.uc.mem_write(pres + 0x48, pack('<I',
                   0x20070010 if inp.get('pos') else 0))
    if inp.get('cur'):
        m.uc.mem_write(pres + 0xC, pack('<I', 0x20070000))
    if inp.get('key'):
        m.uc.mem_write(pres + 0x10, pack('<I', kentry))
        m.uc.mem_write(kentry + 0xC, pack('<I', inp.get('nid', 0)))
    m.uc.mem_write(pres + 0x4C, pack('<I', inp.get('rid', 0x00100000)))

    # CDimm state: resfile table, field_29C, m_nResFiles; slot 1 hosts
    # the CResFile (m_nID >> 20 == 1)
    m.uc.mem_write(this + off_pprf, pack('<I', rfa))
    m.uc.mem_write(rfa + 4, pack('<I', presfile))
    m.uc.mem_write(this + off_nrf, pack('<I', inp.get('nrf', 2)))
    m.uc.mem_write(this + off_29c, pack('<I', 0x1000))
    m.uc.mem_write(presfile + 8, pack('<I', inp.get('refc', 3)))

    # g_pChitin -> chitin blob; crit section state at +0x2FC (list) and
    # +0x35C (refcount) (band is pre-mapped by the harness -- no mem_map,
    # c789710 pattern)
    chitin = 0x10048000
    m.uc.mem_write(chitin + 0x2FC, pack('<I', 0x1004A000))
    m.uc.mem_write(chitin + 0x35C, pack('<I', 0x1004A000))
    m.uc.mem_write(addrs['gchitin_' + side], pack('<I', chitin))

    def stub(name, addr, conv, nargs, pop, **kw):
        d = {'name': name, 'kind': 'code', 'addr': addr, 'conv': conv,
             'nargs': nargs, 'pop': pop}
        d.update(kw)
        m.add_stub(d)

    # COMPARED calls: which free-list / dump / close operations fired.
    # All five are non-virtual direct calls on both sides, so every set
    # fires the same names symmetrically.
    stub('CDimm::Dump', a('dump'), 'thiscall', 3, 12, rets=[0])
    stub('CRes::SetID', a('setid'), 'thiscall', 1, 4, rets=[0])
    stub('CList<CObject*>::RemoveAt', a('remat'), 'thiscall', 1, 4,
         rets=[0])
    stub('CList<CObject*>::AddTail', a('addtl'), 'thiscall', 1, 4,
         rets=[0x20078000])
    stub('CResFile::CloseFile', a('clfile'), 'thiscall', 0, 0, rets=[1])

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
        stub('@__security_check_cookie@4', a('secchk'), 'cdecl', 0, 0,
             inline_ok=True, keep_eax=True)
    return m
