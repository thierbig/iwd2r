"""0x5D0E90 CInfinity::InitViewPort(const CRect&) -- the (re)initialiser
that re-derives the tile-visible window and re-requests VRAM tiles after
an area/WED (re)load.  Ours src/CInfinity.cpp `// 0x5D0E90`.

Shape, from the exe listing /tmp/t110/exe5D0E90.txt:
gate byte [this+0x2c] bWEDDemanded (0x5D0E96) -> xor eax/ret 4 when 0.
Copies arg1 left/top to +0x30/+0x34 (nOffsetX/Y, dead stores -- zeroed
again at 0x5D0F4B/0x5D0F4E) and the 16 rect bytes to +0x48 rViewPort.
Enters/leaves the area critical section via IAT 0x8472CC/0x8472C8 on
[this+0x1c2 m_pArea]+0x1fc, sets byte +0x15f m_bResizedViewPort=1.
Tile-window sizes at 0x5D0F02-0x5D0F22: cdq/and edx,0x3f/add/sar 6/inc
= MSVC codegen for Width()/64+1 -- plain truncating signed division,
same as ours' `rRect.Width() / 64 + 1` (no ceil semantics; s2 drives a
negative width/height to pin it).  Fills +0x58..+0x74 (rVRamRect and
field_68..74) with -1, zeroes +0x30/34/40/44/88/8C/90/94/164/168.
CancelRequestRect(field_15E) 0x5CD2E0, DetachVRamRect() 0x5CDA70 --
STUBBED both sides: the real ones need surface state out of scope here,
and the stubs must preserve the fixture's +0x90/+0x94 (nCurrentX/Y)
because the next block reads them.  0x5D0F9C-0x5D0FD5: nCurrentTileX/Y
= nCurrentX/Y / 64 (cdq/and/add/sar = truncating signed div), nOffsetX/Y
= nCurrentX/Y % 64 (and 0x8000003f/jns/dec/or 0xffffffc0/inc = signed %
with C semantics) -- ours' `/ 64` and `% 64` match term for term; s2
drives negative nCurrentX/Y so any sign mismatch surfaces in the
RequestRect args and the recorded member writes.
VRAM gate at 0x5D0FE4-0x5D0FF6: ebx = [[[g_pChitin 0x8CF6D8]+0x3c4
pActiveEngine]+4 pVidMode]+0x67c m_nVRamSurfaces (NULL warp -> 0),
edi = word [0x8BA320] CVidMode::word_8BA320;  jle (<=) -> branch B
RequestRect(nCurrentTileX-3, nCurrentTileY-3, nCurrentTileX+
nVisibleTilesX+2, nCurrentTileY+nVisibleTilesY+2) whose eax/ecx carry
the /64 results from the previous block (0x5D1010-0x5D1027);  jg ->
branch A RequestRect(0, 0, nTilesX, nTilesY) reloading +0x38/+0x3c
(0x5D1004-0x5D100E).  Both arms call 0x5CFE80 (4 stack args).  Tail:
+0x24 bRefreshVRamRect=1, +0x28 bInitialized=1, return 1.

Stubs: crit-section IAT slots are 'iat' stubs (arg deref-checked: both
sides must pass their own m_pArea->field_1fc).  CancelRequestRect/
DetachVRamRect/RequestRect are 'code' stubs; RequestRect's four int
args are THE check for both branch arms' argument arithmetic.
"""

import struct
from pathlib import Path

CASE = {
    'name': 'CInfinity::InitViewPort',
    'short': 'viewport re-init: gate, tile window, request branch',
    'exe': 0x5D0E90,
    'ours': 'CInfinity::InitViewPort',
    'convention': 'thiscall',
    'this_class': 'CInfinity',
    'this_size': 0x1D0,
    'members': ('bRefreshVRamRect', 'bInitialized', 'bWEDDemanded',
                'nOffsetX', 'nOffsetY', 'nTilesX', 'nTilesY',
                'nNewX', 'nNewY', 'rViewPort',
                'rVRamRect', 'field_68', 'field_6C', 'field_70', 'field_74',
                'nVisibleTilesX', 'nVisibleTilesY',
                'nCurrentTileX', 'nCurrentTileY', 'nCurrentX', 'nCurrentY',
                'field_15E', 'm_bResizedViewPort', 'm_ptCurrentPosExact',
                'm_pArea'),
    'field_mapped': True,
    'extra': {
        'entercrit_orig': 0x8472CC,   # IAT slot: EnterCriticalSection
        'leavecrit_orig': 0x8472C8,   # IAT slot: LeaveCriticalSection
        'cancel_orig': 0x5CD2E0,      # CInfinity::CancelRequestRect(BYTE)
        'detach_orig': 0x5CDA70,      # CInfinity::DetachVRamRect()
        'request_orig': 0x5CFE80,     # CInfinity::RequestRect(i,i,i,i)
        'gchitin_orig': 0x8CF6D8,     # g_pChitin
        'word8ba320_orig': 0x8BA320,  # CVidMode::word_8BA320 (WORD)
        'entercrit_ours': ('map',
                           '?EnterCriticalSection@@YAXPAUCRITICAL_SECTION'
                           '@@@Z'),
        'leavecrit_ours': ('map',
                           '?LeaveCriticalSection@@YAXPAUCRITICAL_SECTION'
                           '@@@Z'),
        'cancel_ours': ('map', '?CancelRequestRect@CInfinity@@QAEHE@Z'),
        'detach_ours': ('map', '?DetachVRamRect@CInfinity@@QAEHXZ'),
        'request_ours': ('map', '?RequestRect@CInfinity@@QAEHHHHH@Z'),
        'gchitin_ours': ('map', '?g_pChitin@@3PAVCChitin@@A'),
        'word8ba320_ours': ('map', '?word_8BA320@CVidMode@@2FA'),
    },
    'returns': 'u32',
}

SETS = {
    # bWEDDemanded = 0 -> ret 0, no calls, members untouched
    's1-gate-false': {
        'wed': 0, 'vram': 500, 'word': 500,
        'ncx': 193, 'ncy': 64, 'rect': (10, 20, 650, 400),
        'ntiles': (64, 48), 'creq': 7,
    },
    # m_nVRamSurfaces == word_8BA320 (jle boundary) -> branch B, with
    # negative rect width/height AND negative nCurrentX/Y: pins the
    # /64 +%64 sign semantics and the branch-B argument arithmetic
    # (expected args (-4, -5, -1, 0))
    's2-branch-b-eq-neg': {
        'wed': 1, 'vram': 500, 'word': 500,
        'ncx': -70, 'ncy': -130, 'rect': (300, 200, 100, 100),
        'ntiles': (64, 48), 'creq': 7,
    },
    # m_nVRamSurfaces > word_8BA320 -> branch A: full-area request
    # (expected args (0, 0, 64, 48)), positive coords
    's3-branch-a-gt': {
        'wed': 1, 'vram': 501, 'word': 500,
        'ncx': 193, 'ncy': 64, 'rect': (10, 20, 650, 400),
        'ntiles': (64, 48), 'creq': 7,
    },
    # m_nVRamSurfaces < word_8BA320 -> branch B with positive coords
    # (tile 3/2, mod 1/1; expected args (0, -1, 25, 16))
    's4-branch-b-lt-pos': {
        'wed': 1, 'vram': 100, 'word': 500,
        'ncx': 193, 'ncy': 129, 'rect': (0, 0, 1279, 719),
        'ntiles': (64, 48), 'creq': 7,
    },
}

# junk pre-state that every write in the body must overwrite (so the
# recorded member diffs prove each store ran); s1 leaves it intact.
JUNK = {
    'nOffsetX': 333, 'nOffsetY': 444, 'nNewX': 111, 'nNewY': 222,
    'rViewPort': (1, 2, 3, 4), 'rVRamRect': (9, 8, 7, 6),
    'field_68': 21, 'field_6C': 22, 'field_70': 23, 'field_74': 24,
    'nCurrentTileX': 77, 'nCurrentTileY': 88,
    'm_ptCurrentPosExact': (55, 66), 'm_bResizedViewPort': 0,
    'bRefreshVRamRect': 0, 'bInitialized': 0,
}


def build(side, inp, pe, addrs, ctx):
    import layout
    from machine import BLK_LO, BLK_PTR, Machine, blk_alloc

    BLK_PTR[0] = BLK_LO
    pack = struct.pack

    off = ctx['off'][side]
    size = max(CASE['this_size'], ctx.get('our_end') or 0)
    inf = blk_alloc(size)
    rectblk = blk_alloc(16)
    area = blk_alloc(0x400)     # CGameArea: CRITICAL_SECTION field_1fc
    chit = blk_alloc(0x800)     # CChitin: pActiveEngine at +0x3c4
    warp = blk_alloc(0x40)      # CWarp: pVidMode at +4
    vmv = blk_alloc(0x700)      # CVidInf: m_nVRamSurfaces at +0x67c

    m = Machine(side, pe, addrs[side], 'thiscall', inf, size,
                [('rrect', blk_alloc(4), 4, 'val')])
    m.set_arg('rrect', 0, pack('<I', rectblk))
    m.uc.mem_write(rectblk, pack('<4i', *inp['rect']))

    if side == 'ours':
        pdb = Path(pe.path).with_suffix('.pdb')
        chit_off = layout.our_offsets(pdb, 'CChitin')['pActiveEngine'][0]
        warp_off = layout.our_offsets(pdb, 'CWarp')['pVidMode'][0]
        vram_off = layout.our_offsets(pdb, 'CVidInf')['m_nVRamSurfaces'][0]
        cs_off = layout.our_offsets(pdb, 'CGameArea')['field_1FC'][0]
    else:
        chit_off, warp_off, vram_off, cs_off = 0x3C4, 4, 0x67C, 0x1FC

    # member pre-state: junk everywhere the body writes, live inputs
    junk = dict(JUNK)
    junk['bWEDDemanded'] = inp['wed']
    junk['nCurrentX'] = inp['ncx']
    junk['nCurrentY'] = inp['ncy']
    junk['nTilesX'], junk['nTilesY'] = inp['ntiles']
    junk['field_15E'] = inp['creq']
    junk['m_pArea'] = area
    for name, val in junk.items():
        if name == 'm_pArea':
            m.uc.mem_write(inf + off[name], pack('<I', val))
        elif isinstance(val, tuple):
            m.uc.mem_write(inf + off[name], pack('<%di' % len(val), *val))
        elif name in ('field_15E', 'm_bResizedViewPort', 'bRefreshVRamRect',
                      'bInitialized', 'bWEDDemanded'):
            m.uc.mem_write(inf + off[name], bytes([val & 0xFF]))
        else:
            m.uc.mem_write(inf + off[name], pack('<i', val))

    # chain: g_pChitin -> pActiveEngine -> pVidMode -> m_nVRamSurfaces
    m.uc.mem_write(chit + chit_off, pack('<I', warp))
    m.uc.mem_write(addrs['gchitin_' + side], pack('<I', chit))
    m.uc.mem_write(warp + warp_off, pack('<I', vmv))
    m.uc.mem_write(vmv + vram_off, pack('<i', inp['vram']))
    m.uc.mem_write(addrs['word8ba320_' + side],
                   pack('<h', inp['word']))

    # area critical section arg target (content zeros on both sides)
    m.uc.mem_write(inf + off['m_pArea'], pack('<I', area))

    # Enter/LeaveCriticalSection.  The exe calls kernel32 through its IAT
    # slots (0x5D0E9x -> IAT, kind iat, stdcall callee-pops); ours resolves
    # to the platform wrappers ?EnterCriticalSection/?LeaveCriticalSection
    # (iwd2r_platform:threads.obj, iwd2r.map 17646/17654) whose bodies do
    # real compat locking on the struct -- stub their entries so they never
    # run (a zeroed CRITICAL_SECTION drives them into abort paths).  Pointer
    # arg masked: the two sides' CRITICAL_SECTION layouts differ.
    if side == 'orig':
        m.add_stub({'name': 'entercrit', 'kind': 'iat',
                    'addr': addrs['entercrit_orig'], 'conv': 'stdcall',
                    'nargs': 1, 'pop': 4, 'arg_masks': [0], 'ret': 0})
        m.add_stub({'name': 'leavecrit', 'kind': 'iat',
                    'addr': addrs['leavecrit_orig'], 'conv': 'stdcall',
                    'nargs': 1, 'pop': 4, 'arg_masks': [0], 'ret': 0})
    else:
        m.add_stub({'name': 'entercrit', 'kind': 'code',
                    'addr': addrs['entercrit_ours'], 'conv': 'cdecl',
                    'nargs': 1, 'pop': 0, 'arg_masks': [0], 'ret': 0})
        m.add_stub({'name': 'leavecrit', 'kind': 'code',
                    'addr': addrs['leavecrit_ours'], 'conv': 'cdecl',
                    'nargs': 1, 'pop': 0, 'arg_masks': [0], 'ret': 0})

    # CancelRequestRect(BYTE): the arg is field_15E -- record it raw
    m.add_stub({'name': 'cancel', 'kind': 'code',
                'addr': addrs['cancel_' + side], 'conv': 'thiscall',
                'nargs': 1, 'pop': 4, 'default': {'ret': 1}})

    # DetachVRamRect(): stubbed to preserve the fixture's nCurrentX/Y
    # which the following /64 %64 block reads (real bodies are surface-
    # bound; symmetric stubbing keeps the differential honest)
    m.add_stub({'name': 'detach', 'kind': 'code',
                'addr': addrs['detach_' + side], 'conv': 'thiscall',
                'nargs': 0, 'pop': 0, 'default': {'ret': 1}})

    # RequestRect(x1, y1, x2, y2): the four int args ARE the branch
    # arithmetic check; BOOL ret unused by the caller
    m.add_stub({'name': 'request', 'kind': 'code',
                'addr': addrs['request_' + side], 'conv': 'thiscall',
                'nargs': 4, 'pop': 16, 'default': {'ret': 1}})

    return m
