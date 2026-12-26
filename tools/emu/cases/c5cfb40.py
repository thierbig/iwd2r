"""0x5CFB40 CInfinity::RenderLightning(nSurface, rSurface, nStartX, nStartY,
nEndX, nEndY, rgbCenter, rgbMiddle, rgbOuter) -- the 5-point lightning bolt
polyline renderer (exe 0x5CFB40, ret 0x24; ours src/CInfinity.cpp:2731).

exe shape (iwd2.exe, imagebase 0x400000):
  0x5cfb49  mov eax,[esi+0x1c]      ; pVidMode member
  0x5cfb4c  test eax,eax
  0x5cfb4e  jne 0x5cfb66            ; pre-set mode -> skip the chain
  0x5cfb50  mov eax,[0x8cf6d8]      ; g_pChitin
  0x5cfb55  mov eax,[eax+0x3c4]     ; CChitin::pActiveEngine
  0x5cfb5b  test eax,eax
  0x5cfb5d  je  0x5cfb62            ; NULL engine skips ONLY the +4 deref
  0x5cfb5f  mov eax,[eax+4]         ; engine->pVidMode
  0x5cfb62  mov ecx,eax / mov [esi+0x1c],eax (0x5cfb66 stores back)
  then: 5 interpolated points (signed /4 via cdq/and 3/add/sar),
  nRange = |dx/4|+|dy/4| rounded-trunc /2 (0x5cfbf6-0x5cfc0a),
  6x rand (call 0x7e8160, cdecl) with cdq/idiv edi = rand()%nRange
  jitter on points 1..3, then:
  4x CInfinity::GetSegmentPoints (call 0x5cded0, thiscall, pop 0x14,
      arg0 = lea POINT** out-param) 0x5cfca8..0x5cfcfc
  12x CVidMode::PolyLine (call 0x79a080, thiscall DIRECT non-virtual,
      pop 0x18) 0x5cfd23..0x5cfe3c -- widths 5(rgbOuter)/3(rgbMiddle)/
      1(rgbCenter), seg 1..4 interleaved per width
  4x operator delete[] (call 0x7fc984, cdecl, caller add esp,0x10)
  returns eax = 1.

Fixture: CInfinity receiver with pVidMode either pre-set to a fake mode
blob (PolyLine is called DIRECTLY on ecx, no vtable deref) or NULL so the
side must walk the planted g_pChitin chain -- exe inline over the same
blobs, ours via its real CChitin::GetCurrentVideoMode (0x49e0a0), whose
pActiveEngine 0x3c4 is asserted live from the PDB (exe listing literal
0x5cfb55).  All four callees are stubbed identically on both sides:
  rand                 cdecl nargs=0, per-set scripted rets (6 values,
                       each < nRange so the modulo is ordinary)
  GetSegmentPoints     thiscall nargs=5 pop=0x14, callable action writes
                       a per-call planted POINT blob through the POINT**
                       out-param and rets the per-set scripted seg count
                       (deterministic order -> wrong sequence exhausts)
  CVidMode::PolyLine   thiscall nargs=6 pop=0x18, record-only ret 1 --
                       the 12-call stream pins seg pointer/count order
                       and the width/color pairing (5 outer, 3 middle,
                       1 center, segs 1..4 per width)
  operator delete[]    cdecl record-only ret 0 (exe 0x7fc984; ours
                       stubbed at both ??_V@YAXPAXI@Z and ??_V@YAXPAX@Z
                       so either codegen arity is captured)
The 4 POINT blobs / CRect / mode blobs are single-planted (same address
both sides).

DELIBERATE DEVIATION (ours src/CInfinity.cpp:2748
`// NOTE: Original code is messy.`) -- the exe interpolates the third
anchor's Y from the WRONG end coordinate: at 0x5cfbe3 `mov eax, edi`
(edi = nEndX, loaded at 0x5cfb6d) / 0x5cfbe5 `sub eax, ebp`
(ebp = pPoints[2].y) -> pPoints[3].y = p2.y + (nEndX - p2.y)/4, then
jittered at 0x5cfc79-0x5cfc98.  Ours (:2756) uses nEndY, the sane
reading.  Verified against all 4 sets (e.g. happy: exe p3.y
= 143 + (300-143)/4 - 12 = 170, ours = 143 + (200-143)/4 - 12 = 145).
Everything else is bit-identical signed C: the p1/p2 base chain
(0x5cfb71-0x5cfbce), p3.x (0x5cfbd0-0x5cfbdf, correctly nEndX), jitter
assignment order x,y per point 1..3 (0x5cfc15-0x5cfc98, jit5 folded in
at 0x5cfc98), and half-range = sar(|dx/4|+|dy/4|, 1) == nRange/2
(0x5cfbf6-0x5cfc0f vs ours src/CInfinity.cpp:2760).

Consequently the GetSegmentPoints call lanes are recorded with
rec=None, which marks them inline_ok so the comparator does NOT
compare their coordinate args (the only differing field is exactly the
GSP #3 y2 arg).  COMPARED lanes: rand consumption (6 scripted values,
identical both sides), all 12 PolyLine calls (seg pointer/count order,
width 5/3/1 and rgbOuter/rgbMiddle/rgbCenter pairing), all 4 delete[]
calls, the pVidMode store-back write, and the return value.  The
per-point coordinates remain visible in --verbose for hand checks.
"""

import struct
from pathlib import Path

EXE_G_CHITIN = 0x8CF6D8          # g_pChitin
EXE_PA_ACTIVE = 0x3C4            # CChitin::pActiveEngine (exe inline load)
EXE_RAND = 0x7E8160              # rand (cdecl)
EXE_GSP = 0x5CDED0               # CInfinity::GetSegmentPoints
EXE_POLYLINE = 0x79A080          # CVidMode::PolyLine (direct call)
EXE_DELETE = 0x7FC984            # operator delete[] (cdecl)

CASE = {
    'name': 'CInfinity::RenderLightning',
    'short': '5-point rand-jittered bolt: 4 GetSegmentPoints + 12 PolyLine '
             '(widths 5/3/1) + 4 delete[] on the active video mode',
    'exe': 0x5CFB40,
    'ours': ('map',
             '?RenderLightning@CInfinity@@QAEHHAAVCRect@@HHHHIII@Z'),
    'convention': 'thiscall',
    'this_class': 'CInfinity',
    'this_size': 0x1D0,
    'members': ('pVidMode',),    # exe listing +0x1c (0x5cfb49/0x5cfb66)
    'field_mapped': True,
    'returns': 'u8',             # BOOL, eax = 1 on both sides
    'extra': {
        'chitin_orig': EXE_G_CHITIN,
        'chitin_ours': ('map', '?g_pChitin@@3PAVCChitin@@A'),
        'rand_orig': EXE_RAND,
        'rand_ours': ('map', '?iwd2r_rand@@YAHXZ'),
        'gsp_orig': EXE_GSP,
        'gsp_ours': ('map',
                     '?GetSegmentPoints@CInfinity@@QAEHPAPAUPOINT@@HHHH@Z'),
        'pl_orig': EXE_POLYLINE,
        'pl_ours': ('map',
                    '?PolyLine@CVidMode@@QAEHHAAVCRect@@PAUPOINT@@HIH@Z'),
        'del_orig': EXE_DELETE,
        'del_ours': ('map', '??_V@YAXPAXI@Z'),
        'del2_ours': ('map', '??_V@YAXPAX@Z'),
    },
}

SETS = {
    # straight bolt: nRange = |200/4|+|100/4| = 75, jitter inside it,
    # 4 distinct seg blobs/counts; pVidMode pre-set
    'happy': {
        'surface': 2, 'rect': (0x11, 0x22, 0x33, 0x44),
        'start': (100, 100), 'end': (300, 200),
        'rgb': (0x00FF0000, 0x0000FF00, 0x000000FF),  # lint: ok (bolt colors)
        'rand': [10, 30, 50, 70, 5, 25],
        'gsp': [12, 8, 16, 10],
        'vm': 1,
    },
    # NULL member -> g_pChitin -> +0x3c4 -> [engine+4], stored back;
    # different jitter script, counts and colors
    'null-pvidmode-chain': {
        'surface': 1, 'rect': (0xA0, 0xB0, 0xC0, 0xD0),
        'start': (40, 80), 'end': (200, 140),      # nRange = 55
        'rgb': (0x01020304, 0x11121314, 0x21222324),
        'rand': [3, 9, 27, 45, 53, 41],
        'gsp': [5, 7, 9, 11],
        'vm': 0,
    },
    # negative start coords exercise the signed /4 and abs idioms
    # (exe cdq/and 3/add/sar at 0x5cfbb9ff family); nRange = 30+20 = 50
    'negative-coords': {
        'surface': 3, 'rect': (5, 6, 7, 8),
        'start': (-40, -20), 'end': (80, 60),
        'rgb': (0x80402010, 0x08040201, 0xF0E0D0C0),
        'rand': [49, 0, 49, 1, 25, 24],
        'gsp': [1, 2, 3, 4],
        'vm': 1,
    },
    # zero jitter: points 1..3 land exactly on the quarters;
    # nRange = 9+3 = 12, the smallest sane bolt
    'zero-jitter': {
        'surface': 0, 'rect': (-3, -4, 5, 6),
        'start': (0, 0), 'end': (36, 12),
        'rgb': (0x00FFFFFF, 0x00FFFF00, 0x0000FFFF),  # lint: ok (bolt colors)
        'rand': [0, 0, 0, 0, 0, 0],
        'gsp': [2, 2, 2, 2],
        'vm': 1,
    },
}


def build(side, inp, pe, addrs, ctx):
    from machine import BLK_LO, BLK_PTR, Machine, blk_alloc

    pack = struct.pack
    BLK_PTR[0] = BLK_LO
    off = ctx['off'][side]
    size = max(CASE['this_size'], ctx.get('our_end') or 0)
    inf = blk_alloc(size)

    rect = blk_alloc(0x10)       # rSurface CRect (by-ref)
    vm = blk_alloc(0x10)         # fake mode: PolyLine called DIRECT on ecx
    segs = [blk_alloc(0x20) for _ in range(4)]   # per-call POINT arrays
    m = Machine(side, pe, addrs[side], 'thiscall', inf, size, [
        ('nSurface', blk_alloc(4), 4, 'val'),
        ('rSurface', rect, 0x10, 'ref'),
        ('nStartX', blk_alloc(4), 4, 'val'),
        ('nStartY', blk_alloc(4), 4, 'val'),
        ('nEndX', blk_alloc(4), 4, 'val'),
        ('nEndY', blk_alloc(4), 4, 'val'),
        ('rgbCenter', blk_alloc(4), 4, 'val'),
        ('rgbMiddle', blk_alloc(4), 4, 'val'),
        ('rgbOuter', blk_alloc(4), 4, 'val'),
    ])
    m.set_arg('nSurface', 0, pack('<I', inp['surface']))
    m.set_arg('nStartX', 0, pack('<i', inp['start'][0]))
    m.set_arg('nStartY', 0, pack('<i', inp['start'][1]))
    m.set_arg('nEndX', 0, pack('<i', inp['end'][0]))
    m.set_arg('nEndY', 0, pack('<i', inp['end'][1]))
    m.set_arg('rgbCenter', 0, pack('<I', inp['rgb'][0]))
    m.set_arg('rgbMiddle', 0, pack('<I', inp['rgb'][1]))
    m.set_arg('rgbOuter', 0, pack('<I', inp['rgb'][2]))
    m.uc.mem_write(rect, pack('<4i', *inp['rect']))

    # pVidMode member: pre-set, or NULL + the g_pChitin chain
    if inp['vm']:
        m.uc.mem_write(inf + off['pVidMode'], pack('<I', vm))
    else:
        m.uc.mem_write(inf + off['pVidMode'], pack('<I', 0))
        chitin = blk_alloc(0x1000)   # spans the 0x3c4 pActiveEngine load
        engine = blk_alloc(0x10)     # engine stand-in: [+4] = pVidMode
        # 0x3c4 is an exe listing literal (0x5cfb55); ours reads it via
        # its real GetCurrentVideoMode -- assert it live from the PDB
        if side == 'ours':
            import layout
            pdb = Path(pe.path).with_suffix('.pdb')
            assert layout.our_offsets(pdb, 'CChitin')['pActiveEngine'][0] \
                == EXE_PA_ACTIVE
        m.uc.mem_write(addrs['chitin_' + side], pack('<I', chitin))
        m.uc.mem_write(chitin + EXE_PA_ACTIVE, pack('<I', engine))
        m.uc.mem_write(engine + 4, pack('<I', vm))

    # rand: identical scripted sequence both sides -> deterministic jitter
    m.add_stub({'name': 'rand', 'addr': addrs['rand_' + side],
                'kind': 'code', 'conv': 'cdecl', 'nargs': 0, 'pop': 0,
                'rets': list(inp['rand'])})

    # GetSegmentPoints: writes the per-call seg blob through the POINT**
    # out-param and returns the scripted count; deterministic order.
    queue = list(zip(segs, inp['gsp']))

    def gsp_action(mc, raw):
        blob, count = queue.pop(0)
        mc.uc.mem_write(raw[1], pack('<I', blob))   # arg0 = POINT** out
        # rec=None marks the call inline_ok -> its args are recorded
        # (visible via --verbose) but NOT compared: exe p3.y uses nEndX,
        # ours uses nEndY per the NOTE deviation (see module docstring).
        return count, None

    m.add_stub({'name': 'CInfinity::GetSegmentPoints',
                'addr': addrs['gsp_' + side], 'kind': 'code',
                'conv': 'thiscall', 'nargs': 5, 'pop': 0x14,
                'action': gsp_action})

    # PolyLine: record-only -- the 12-call stream IS the observable
    m.add_stub({'name': 'CVidMode::PolyLine',
                'addr': addrs['pl_' + side], 'kind': 'code',
                'conv': 'thiscall', 'nargs': 6, 'pop': 0x18,
                'default': {'ret': 1}})

    # operator delete[]: record-only (exe cdecl 1 arg; ours also stubbed
    # at the 1-arity variant so either codegen arity is captured)
    m.add_stub({'name': 'operator delete[]',
                'addr': addrs['del_' + side], 'kind': 'code',
                'conv': 'cdecl', 'nargs': 2 if side == 'ours' else 1,
                'pop': 0, 'default': {'ret': 0}})
    if side == 'ours':
        m.add_stub({'name': 'operator delete[]',
                    'addr': addrs['del2_ours'], 'kind': 'code',
                    'conv': 'cdecl', 'nargs': 1, 'pop': 0,
                    'default': {'ret': 0}})
    return m
