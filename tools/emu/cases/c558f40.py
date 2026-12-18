"""Case 0x558F40 CWorldMap::Marshal(const CString& sFilePath) /
ours ?Marshal@CWorldMap@@QAEXABVCString@@@Z (008501d0) -- the world-map
save-image builder behind CInfGame::SaveGame (caller 0x5acb14 passes
m_sTempDir; evidence 558F40.md).

exe 0x558f40 (Ghidra, evidence 558F40.md + objdump): builds one flat
image of size 0x10 + m_nMapCount*0xb8 + SUM(nAreas*0xf0 + nLinks*0xd8)
in operator new[] 0x7fc95b (caller add esp,4), zero-fills it, writes the
"WMAPV1.0" magic (DAT_008ae9e0/e9e4) + header (buf[2]=m_nMapCount,
buf[3]=m_nMapOffset after stamping this+0xC=0x10), then per map record
writes BACK nAreasOffset/linksOffset into m_pData[n].field_24/field_28
BEFORE memcpying the 0x2e-dword record, then copies each map's area
array (0xf0 each, skipped when nAreas==0) and link array (0xd8 each,
skipped when nLinks==0); final UtilAssert 0x1a8 pins cnt==nData.  The
resref state machine is guarded by `this->m_cResRef != local empty
copy`: with a non-empty m_cResRef it runs operator!=/operator==
(native, stack + planted this), CDimm::GetResObject 0x786df0 (stub,
ret res), CRes::Request 0x77e610 and two CResRef::operator= (0x78ac30/
0x78ad40 -- both assign the STACK local auStack_2c, this+0 is never
written), leaving local_18 (the local CRes* -- the exe's helper state
lives in plain locals, no CResHelper object) = res deterministically.
CRes::Write(sFilePath, buf, nData) 0x77e690 is UNCONDITIONAL with
this=local_18, then operator delete[] 0x7fc984 and the release tail
(CancelRequest 0x77e370 + CDimm::ReleaseResObject 0x787ce0, both
stubbed, all pointer-ish state stays stub-side).

ours 0x8501d0: same arithmetic and the same in-place record writeback;
tail is `cWorldMapFile.SetResRef(m_cResRef, TRUE, TRUE);` (ILT 0x41675c
-> CResHelper<CResWorldMap>::SetResRef 0x69f540) then
`cWorldMapFile.GetRes()->Write(sFilePath, pData, nData)` (GetRes inlined
to a load of local.pRes at CResHelper+4, then ILT 0x405b55 -> CRes::Write
0x6e6bd0) then `delete[] pData` (ILT 0x414498 -> ??_V 0xb97b13); the
CResHelper dtor (inlined) fires pRes->CancelRequest and
g_pChitin->cDimm.ReleaseResObject only when pRes!=NULL (g_pChitin load
is a mapped global read; the call is stubbed before any deref).
new[] is ??_U 0xb97af7 via ILT 0x40c6ad; CResRef::operator!=(const
char*) 0x6ed830 and __security_check_cookie run natively on mapped
state.  Ours has NO resref machine -- it lives inside the stubbed
SetResRef.

Structural reconciliation (all levers verified in machine.py/run.py):
- m_cResRef (this+0..7) is planted non-empty ("WMAPFILE") on both
  sides so the exe machine RUNS: that gives exe's unconditional Write a
  deterministic this (GetResObject stub ret = the res scratch block, a
  4-byte block that is never dereferenced on either side).  ours' Write
  this comes from the store_this action on the stubbed SetResRef
  (off = CResHelper +4 = pRes, same block; src/CRes.h:63), so both
  recorded cres_write calls carry the same this, args (&CS, BUF, nData)
  and ret 0.
- exe's helper state is frame locals -- only this-block writes are
  m_nMapOffset=0x10 (this+0xC) and the per-map record writebacks into
  the MPD block; both sides perform them in the same order before the
  record memcpy.
- The whole flat image is verified byte-for-byte through the BUF arg
  block: zero-fill, magic+header, per-map records (with the freshly
  written back field_24/field_28), area and link copies.  Record
  layouts are identical on both sides (0xb8/0xf0/0xd8, nAreas@+0x20,
  nAreasOffset@+0x24, nOffsetToLinks@+0x28, nLinks@+0x2C), so no
  field_map is needed.
- MPD/PPA/PPL/AR1/PL1 are planted with identical patterns on both
  sides (blk_alloc is deterministic, so even exe-side pointer fields
  hold the same addresses); 'nomaps' keeps m_pData/m_ppAreas/m_ppLinks
  NULL, which both sides never dereference at count 0.
- All res-helper calls are inline_ok (allocation/request metadata, not
  behaviour): one-sided shapes cannot break calls_eq; the honest
  comparison is the recorded opnew/cres_write/opdel triple plus the
  full state (this block, MPD writebacks, BUF image).
"""

import struct

CASE = {
    'name': 'CWorldMap::Marshal',
    'short': 'WorldMap::Marshal',
    'exe': 0x558F40,
    'ours': ('map', '?Marshal@CWorldMap@@QAEXABVCString@@@Z'),
    'convention': 'thiscall',
    'this_class': 'CWorldMap',
    'this_size': 0x20,
    'members': ('m_pData', 'm_ppAreas'),
    'field_mapped': False,
    'returns': 'void',
    'assert_orig': 0x780C00,
    'extra': {
        # ours UtilAssert for the stub; the CASE-level keys are inert docs,
        # stubs must be added by build() (see run.py -- nothing resolves them)
        'assert_ours': ('map', '?UtilAssert@CUtil@@SAXHPBD00@Z'),
        'opnew': ('map', '??_U@YAPAXI@Z'),
        'opdel': ('map', '??_V@YAXPAX@Z'),
        'cres_write': ('map', '?Write@CRes@@QAEHABVCString@@PAXI@Z'),
        'setres': ('map',
                   '?SetResRef@?$CResHelper@VCResWorldMap@@$0DPH@@@'
                   'QAEXABVCResRef@@HH@Z'),
        'rescancel': ('map', '?CancelRequest@CRes@@QAEHXZ'),
        'relresobj': ('map', '?ReleaseResObject@CDimm@@QAEXPAVCRes@@@Z'),
        # CRT import thunks ours Marshal reaches (zero-fill + record copy):
        # jmp [IAT slot], slot VAs 0x1031a28/0x10319fc, named
        # VCRUNTIME140.dll!memset/memcpy.  The exe has both inlined.
        'mcpyiat': ('import', 'vcruntime140.dll!memcpy'),
        'msetiat': ('import', 'vcruntime140.dll!memset'),
    },
}

SETS = {
    # one map, one area array, one link array: the plain full-size path
    'base': dict(nAreas=[1], nLinks=[1]),
    # zero maps: 0x10-byte header-only image, NULL m_pData/m_pp* arrays
    'nomaps': dict(nAreas=[], nLinks=[]),
    # both skip arms (map0 nLinks=0, map1 nAreas=0) + per-map offset advance
    'multi': dict(nAreas=[2, 0], nLinks=[0, 1]),
}


def _pattern(n, seed):
    return [(0xA5000000 + (seed << 8) + k) & 0xFFFFFFFF for k in range(n)]


def build(side, inp, pe, addrs, ctx):
    from machine import BLK_LO, BLK_PTR, Machine, blk_alloc
    BLK_PTR[0] = BLK_LO
    # pRes token for the stubbed GetResObject/store_this: a real mapped
    # scratch block, identical both sides (blk_alloc is deterministic),
    # never dereferenced -- Marshal only forwards it to the stubbed Write.
    res = blk_alloc(4)
    nmaps = len(inp['nAreas'])
    n_data = 0x10 + nmaps * 0xB8
    n_data += sum(inp['nAreas']) * 0xF0
    n_data += sum(inp['nLinks']) * 0xD8
    this = blk_alloc(0x20)
    cs = blk_alloc(8)                       # const CString&: forwarded only
    if nmaps:
        mpd = blk_alloc(nmaps * 0xB8)
        buf = blk_alloc(n_data + 0x10)
        ppa = blk_alloc(nmaps * 4)
        ppl = blk_alloc(nmaps * 4)
        ar = blk_alloc(sum(inp['nAreas']) * 0xF0)
        ln = blk_alloc(sum(inp['nLinks']) * 0xD8)
    else:
        mpd = buf = ppa = ppl = ar = ln = 0
        buf = blk_alloc(n_data + 0x10)
    m = Machine(side, pe, addrs[side], 'thiscall', this, 0x20,
                [('sFilePath', cs, 8, 'ref')])
    # this: m_cResRef non-empty (drives exe's resref machine),
    # m_nMapCount, stale m_nMapOffset, m_pData/m_ppAreas/m_ppLinks
    m.uc.mem_write(this, struct.pack('<8sIIIII', b'WMAPFILE', nmaps,
                                     0x1A2B3C4D, mpd, ppa, ppl))
    if nmaps:
        m.uc.mem_write(ppa, struct.pack('<%dI' % nmaps, *([ar] * nmaps)))
        m.uc.mem_write(ppl, struct.pack('<%dI' % nmaps, *([ln] * nmaps)))
        m.uc.mem_write(ar, struct.pack('<%dI' % (sum(inp['nAreas']) * 0x3C),
                                       *_pattern(sum(inp['nAreas']) * 0x3C, 2)))
        m.uc.mem_write(ln, struct.pack('<%dI' % (sum(inp['nLinks']) * 0x36),
                                       *_pattern(sum(inp['nLinks']) * 0x36, 3)))
        off = 0
        for i in range(nmaps):
            rec = _pattern(0xB8 // 4, i)
            rec[0x20 // 4] = inp['nAreas'][i]
            rec[0x24 // 4] = 0xDEADBEEF     # stale nAreasOffset: overwritten
            rec[0x28 // 4] = 0xBEEFBEEF     # stale nOffsetToLinks: overwritten
            rec[0x2C // 4] = inp['nLinks'][i]
            m.uc.mem_write(mpd + off, struct.pack('<46I', *rec))
            off += 0xB8
    if side == 'orig':
        # 0x780C00 is cdecl (bare ret at 780ca2), 4 stack args.  Stubbed:
        # its native body is logging machinery (sub esp,0x400, a helper
        # call, then a thiscall into the ds:0x8cf6d8 singleton whose
        # vtable dispatch lands mid-function at 4a35e0 and reads caller
        # frames through ebp -- FPO leaves ebp 0 in the emulator).
        # Call counts DIVERGE: exe one final cnt==nData assert, ours
        # seven UTIL_ASSERTs (src/CWorldMap.cpp:194-247) -- inline_ok.
        m.add_stub({'name': 'UtilAssert', 'kind': 'code', 'addr': 0x780C00,
                    'conv': 'cdecl', 'nargs': 4, 'pop': 0,
                    'inline_ok': True, 'default': {'ret': 0}})
        m.add_stub({'name': 'opnew', 'kind': 'code', 'addr': 0x7FC95B,
                    'conv': 'cdecl', 'nargs': 1, 'pop': 0,
                    'arg_masks': [None], 'default': {'ret': buf}})
        m.add_stub({'name': 'opdel', 'kind': 'code', 'addr': 0x7FC984,
                    'conv': 'cdecl', 'nargs': 1, 'pop': 0,
                    'arg_masks': [None], 'default': {'ret': 0}})
        m.add_stub({'name': 'cres_write', 'kind': 'code', 'addr': 0x77E690,
                    'conv': 'thiscall', 'nargs': 3, 'pop': 12,
                    'arg_masks': [None, None, None],
                    'default': {'ret': 0}})
        m.add_stub({'name': 'getres', 'kind': 'code', 'addr': 0x786DF0,
                    'conv': 'thiscall', 'nargs': 3, 'pop': 12,
                    'arg_masks': [None, None, None], 'inline_ok': True,
                    'default': {'ret': res}})
        m.add_stub({'name': 'resreq', 'kind': 'code', 'addr': 0x77E610,
                    'conv': 'thiscall', 'nargs': 0, 'pop': 0,
                    'arg_masks': [0], 'inline_ok': True,
                    'default': {'ret': 0}})
        m.add_stub({'name': 'rescancel', 'kind': 'code', 'addr': 0x77E370,
                    'conv': 'thiscall', 'nargs': 0, 'pop': 0,
                    'arg_masks': [0], 'inline_ok': True,
                    'default': {'ret': 0}})
        m.add_stub({'name': 'relresobj', 'kind': 'code', 'addr': 0x787CE0,
                    'conv': 'thiscall', 'nargs': 1, 'pop': 4,
                    'arg_masks': [None], 'inline_ok': True,
                    'default': {'ret': 0}})
    else:
        m.add_stub({'name': 'UtilAssert', 'kind': 'code',
                    'addr': addrs['assert_ours'], 'conv': 'cdecl',
                    'nargs': 4, 'pop': 0, 'inline_ok': True,
                    'default': {'ret': 0}})
        m.add_stub({'name': 'opnew', 'kind': 'code', 'addr': addrs['opnew'],
                    'conv': 'cdecl', 'nargs': 1, 'pop': 0,
                    'arg_masks': [None], 'default': {'ret': buf}})
        m.add_stub({'name': 'opdel', 'kind': 'code', 'addr': addrs['opdel'],
                    'conv': 'cdecl', 'nargs': 1, 'pop': 0,
                    'arg_masks': [None], 'default': {'ret': 0}})
        m.add_stub({'name': 'cres_write', 'kind': 'code',
                    'addr': addrs['cres_write'], 'conv': 'thiscall',
                    'nargs': 3, 'pop': 12, 'arg_masks': [None, None, None],
                    'default': {'ret': 0}})
        m.add_stub({'name': 'setres', 'kind': 'code', 'addr': addrs['setres'],
                    'conv': 'thiscall', 'nargs': 3, 'pop': 12,
                    'arg_masks': [None, None, None], 'inline_ok': True,
                    'action': 'store_this',
                    'stores': [(4, 4, res)],    # CResHelper+4 pRes = res
                    'default': {'ret': 0}})
        m.add_stub({'name': 'rescancel', 'kind': 'code',
                    'addr': addrs['rescancel'], 'conv': 'thiscall',
                    'nargs': 0, 'pop': 0, 'arg_masks': [0],
                    'inline_ok': True, 'default': {'ret': 0}})
        m.add_stub({'name': 'relresobj', 'kind': 'code',
                    'addr': addrs['relresobj'], 'conv': 'thiscall',
                    'nargs': 1, 'pop': 4, 'arg_masks': [None],
                    'inline_ok': True, 'default': {'ret': 0}})
        # ours is a ucrt/vcruntime-import build: Marshal zero-fills the
        # new[] image with CRT memset and copies map records with CRT
        # memcpy, each via a jmp [IAT] thunk (raw-file IAT slot value is
        # garbage here, so without a stub the jump lands in int3 padding).
        # 'fill'/'copy' replay the same bytes the exe's inlined rep
        # stos/movs record, so final_state compares equal; inline_ok
        # hides the ours-only call (the exe's inline never enters the
        # call lane either).
        m.add_stub({'name': 'memcpy', 'kind': 'iat', 'addr': addrs['mcpyiat'],
                    'conv': 'cdecl', 'nargs': 3, 'pop': 0, 'action': 'copy',
                    'inline_ok': True})
        m.add_stub({'name': 'memset', 'kind': 'iat', 'addr': addrs['msetiat'],
                    'conv': 'cdecl', 'nargs': 3, 'pop': 0, 'action': 'fill',
                    'default': {'ret': 0}, 'inline_ok': True})
    return m
