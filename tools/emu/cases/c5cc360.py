"""0x5CC360 CInfinity::CInfinity -- construction wipe under stubbed member ctors.

exe (0x5CC360, 217 instrs): SEH prologue; CSound::CSound 0x7A8BB0
(ecx=this+0xB8); CCriticalSection construct 0x7E6C5E (ecx=this+0x16C);
vtable store; InitializeCriticalSection([0x8472D4]) on this+0x174;
CVidBitmap::CVidBitmap 0x7B2A40 (ecx=this+0x1C6); ~40 scalar/aggregate
wipes (pTileSets[5]=0, pResWED/pVRPool=NULL, rVRamRect=-1s, lightning
frequency/snow chain 0x11C..0x140=-1, GetTickCount -> m_nLastTickCount
0x160, scroll dest 0x18E/0x192=-1, colors 0x1A6..0x1BA, day/night code
bytes 0x15A..0x15F, message screen tail 0x280..0x29C); then an inlined
CVidBitmap SetResRef: the CResRef("") temp's first dword is compared
against the fresh-zero cResRef lane ([ebp+0xA8]) and the whole chain
(operator!=/CancelRequest/operator=/cDimm.GetResObject/CRes::Request)
is skipped on equality.

ours matches 0xCC360 with three deliberate fixture stubs:
- CSound/CVidBitmap/CCriticalSection ctors no-op on BOTH sides (ours'
  CCriticalSection ctor news a std::recursive_mutex -- compat/mfc_sync.h
  -- so stub-both is the chosen approach; the CCriticalSection lane is
  seeded 0/0 like c5cc710 and the InitializeCriticalSection blob tail
  0x174..0x18B is junked on both sides so a no-op stub is proven).
- InitializeCriticalSection IAT stub (exe only): no writes, so the
  blob tail junk survives on both sides.
- GetTickCount IAT stubs BOTH sides with one fixed ret so the
  m_nLastTickCount lane matches exactly.
The CVidBitmap CResHelper lane (bLoading/pRes/cResRef, 0x1C6+0xA0..)
stays zero: exe's compare jumps to 0x5CC6B1 and ours' SetResRef
early-outs on cResRef == CResRef("") (src/CRes.h) -- both no-ops, the
g_pChitin path is never driven on either side.
Color lanes: exe reads byte [0x85E857] (= 0xFF) into 0x1AE/0x1B6; ours
folds CVidPalette::NO_TINT (255, src/CVidPalette.cpp:33) -- same value.
Not compared: each side's own SEH frame and the CResRef("") stack temp.
"""

CASE = {
    'name': 'CInfinity::CInfinity',
    'short': 'infinity ctor: stubbed member ctors, scalar wipe, empty SetResRef',
    'exe': 0x5CC360,
    'ours': 'CInfinity::CInfinity',
    'convention': 'thiscall',
    'this_class': 'CInfinity',
    'this_size': 0x1D0,
    'members': ('pTileSets', 'pResWED', 'pVRPool', 'pVidMode', 'field_20',
                'bRefreshVRamRect', 'bInitialized', 'bWEDDemanded',
                'nOffsetX', 'nOffsetY', 'nTilesX', 'nTilesY',
                'nNewX', 'nNewY', 'rViewPort', 'rVRamRect',
                'field_68', 'field_6C', 'field_70', 'field_74',
                'nVisibleTilesX', 'nVisibleTilesY', 'nAreaX', 'nAreaY',
                'nCurrentTileX', 'nCurrentTileY', 'nCurrentX', 'nCurrentY',
                'field_98', 'field_9C', 'field_A0', 'field_A4',
                'field_A8', 'field_AC', 'field_B0', 'field_B4',
                'sndThunder',
                'nCurrentLightningFrequency', 'nNextLightningFrequency',
                'field_124', 'nCurrentRainLevel', 'nNextRainLevel',
                'nCurrentSnowLevel', 'field_134', 'field_138', 'field_13C',
                'nTimeToNextThunder', 'nThunderLength',
                'bRenderCallLightning', 'nRenderLightningTimer',
                'cLightningPoint',
                'm_areaType', 'm_renderDayNightCode',
                'm_oldRenderDayNightCode', 'm_dayLightIntensity',
                'm_requestDayNightCode', 'field_15E', 'm_bResizedViewPort',
                'm_nLastTickCount', 'm_ptCurrentPosExact',
                'm_currentPosCritSect',
                'm_autoScrollSpeed', 'm_ptScrollDest', 'field_196',
                'm_nScrollDelay', 'm_bMovieBroadcast',
                'm_bStartLightning', 'm_bStopLightning',
                'm_lightningStrikeProb',
                'm_rgbRainColor', 'm_rgbLightningGlobalLighting',
                'm_rgbOverCastGlobalLighting', 'm_rgbGlobalLighting',
                'm_rgbTimeOfDayGlobalLighting', 'm_rgbTimeOfDayRainColor',
                'm_updateListenPosition', 'm_pArea', 'm_vbMessageScreen',
                'm_strMessageText', 'm_bRenderMessage', 'field_286',
                'm_nMessageEndTime', 'm_bScreenShake',
                'm_screenShakeDelta', 'm_screenShakeDecrease'),
    'field_mapped': True,
    'vptr_norm': True,
    # vptr_norm zap false-positive: ours' image span reaches past
    # 0x1000000, the exe's ends near 0x87xxxx, so the RGB(NO_TINT/white)
    # color dwords (0x00FFFFFF) the ctor stores -- exe 0x5CC518/0x5CC559 --
    # fall INSIDE ours' image range and get zapped to 0 on ours only,
    # faking a DIFF.  Keep these plain-data members compared by value.
    'vptr_keep_members': ('m_rgbGlobalLighting',
                          'm_rgbTimeOfDayGlobalLighting',
                          'm_rgbOverCastGlobalLighting',
                          'm_rgbLightningGlobalLighting',
                          'm_rgbTimeOfDayRainColor',
                          'm_rgbRainColor'),
    'extra': {
        'snd_orig': 0x7A8BB0,         # CSound::CSound
        'snd_ours': ('map', '??0CSound@@QAE@XZ'),
        'vb_orig': 0x7B2A40,          # CVidBitmap::CVidBitmap
        'vb_ours': ('map', '??0CVidBitmap@@QAE@XZ'),
        'cc_orig': 0x7E6C5E,          # CCriticalSection construct
        'cc_ours': ('map', '??0CCriticalSection@@QAE@XZ'),
        'gkt_orig': 0x847300,         # GetTickCount IAT slot (exe)
        'gkt_ours': ('import', 'GetTickCount'),
        'mal_ours': ('import', 'malloc'),
        'gtt_ours': ('map', '?GetTickCount@@YAIXZ'),
    },
    'returns': 'void',
}

JUNK = {
    'pResWED': 0x1111, 'pVRPool': 0x2222, 'pVidMode': 0x3333,
    'field_20': 0x7, 'bRefreshVRamRect': 0x9, 'bInitialized': 0xB,
    'bWEDDemanded': 0xD,
    'nOffsetX': 11, 'nOffsetY': 13, 'nTilesX': 15, 'nTilesY': 17,
    'nNewX': 19, 'nNewY': 23,
    'nVisibleTilesX': 43, 'nVisibleTilesY': 47,
    'nAreaX': 53, 'nAreaY': 59,
    'nCurrentTileX': 61, 'nCurrentTileY': 67, 'nCurrentX': 71,
    'nCurrentY': 73,
    'field_98': 0x9898, 'field_9C': 0x9C9C, 'field_A0': 0xA0A0,
    'field_A4': 0xA4A4, 'field_A8': 0xA8A8, 'field_AC': 0xACAC,
    'field_B0': 0xB0B0, 'field_B4': 0xB4B4,
    'nCurrentLightningFrequency': 0x11C1, 'nNextLightningFrequency': 0x1201,
    'field_124': 0x1241, 'nCurrentRainLevel': 0x1281,
    'nNextRainLevel': 0x12C1, 'nCurrentSnowLevel': 0x1301,
    'field_134': 0x1341, 'field_138': 0x1381, 'field_13C': 0x13C1,
    'nTimeToNextThunder': 0x1401, 'nThunderLength': 0x1441,
    'bRenderCallLightning': 0x1481, 'nRenderLightningTimer': 0x14C1,
    'field_68': 0x681, 'field_6C': 0x6C1, 'field_70': 0x701,
    'field_74': 0x741, 'field_196': 0x1961,
    'm_nLastTickCount': 0x1601,
    'm_bStartLightning': 0x19C1, 'm_bStopLightning': 0x1A01,
    'm_rgbRainColor': 0x1A61, 'm_rgbLightningGlobalLighting': 0x1AA1,
    'm_rgbOverCastGlobalLighting': 0x1AE1, 'm_rgbGlobalLighting': 0x1B21,
    'm_rgbTimeOfDayGlobalLighting': 0x1B61, 'm_rgbTimeOfDayRainColor': 0x1BA1,
    'm_updateListenPosition': 0x1BE1, 'm_pArea': 0x1C21,
    'm_strMessageText': 0x2801, 'm_nMessageEndTime': 0x2881,
    'm_bScreenShake': 0x28C1,
}
JUNK_BYTES = {
    'm_nScrollDelay': 0x51, 'm_bMovieBroadcast': 0x52,
    'm_lightningStrikeProb': 0x53, 'm_bRenderMessage': 0x54,
    'm_renderDayNightCode': 0x55, 'm_oldRenderDayNightCode': 0x56,
    'm_dayLightIntensity': 0x57, 'm_requestDayNightCode': 0x58,
    'field_15E': 0x59, 'm_bResizedViewPort': 0x5A,
}
JUNK_WORDS = {'m_areaType': 0x1581, 'm_autoScrollSpeed': 0x18C1,
              'field_286': 0x2861}
JUNK_VP = (29, 31, 37, 41)          # rViewPort
JUNK_RVR = (1, 2, 3, 4)             # rVRamRect
JUNK_CLP = (5, 6)                   # cLightningPoint
JUNK_CPE = (7, 8)                   # m_ptCurrentPosExact
JUNK_SD = (9, 10)                   # m_ptScrollDest
JUNK_SSD = (11, 12)                 # m_screenShakeDelta
JUNK_SSDC = (13, 14)                # m_screenShakeDecrease
ALT = {                             # set C: prove stores are constants
    'm_dayLightIntensity': 0x77, 'm_strMessageText': 0xF00D,
    'm_rgbGlobalLighting': 0xBEEF, 'nThunderLength': 0xABCD,
}


SETS = {
    'A': {'junk': 1},
    'B': {'junk': 0},                     # clean: 0 -> value transitions
    'C': {'junk': 1, 'alt': 1},           # prove stores are constants
}


def build(side, inp, pe, addrs, ctx):
    import struct
    from machine import BLK_LO, BLK_PTR, Machine, blk_alloc
    p = struct.pack
    BLK_PTR[0] = BLK_LO
    off = ctx['off'][side]
    size = max(CASE['this_size'], ctx.get('our_end') or 0)
    inf = blk_alloc(size)

    m = Machine(side, pe, addrs[side], 'thiscall', inf, size, [])

    if inp.get('junk'):
        add = 0x10000 if inp.get('alt') else 0
        for name, val in JUNK.items():
            m.uc.mem_write(inf + off[name], p('<I', (val + add) & 0xFFFFFFFF))
        for name, val in JUNK_BYTES.items():
            m.uc.mem_write(inf + off[name],
                           p('<B', ((val + (0x10 if inp.get('alt') else 0))
                                    & 0xFF)))
        for name, val in JUNK_WORDS.items():
            m.uc.mem_write(inf + off[name],
                           p('<H', ((val + add) & 0xFFFF)))
        m.uc.mem_write(inf + off['rViewPort'], p('<4i', *JUNK_VP))
        m.uc.mem_write(inf + off['rVRamRect'], p('<4i', *JUNK_RVR))
        m.uc.mem_write(inf + off['cLightningPoint'], p('<2i', *JUNK_CLP))
        m.uc.mem_write(inf + off['m_ptCurrentPosExact'], p('<2i', *JUNK_CPE))
        m.uc.mem_write(inf + off['m_ptScrollDest'], p('<2i', *JUNK_SD))
        m.uc.mem_write(inf + off['m_screenShakeDelta'], p('<2i', *JUNK_SSD))
        m.uc.mem_write(inf + off['m_screenShakeDecrease'],
                       p('<2i', *JUNK_SSDC))
        m.uc.mem_write(inf + off['pTileSets'],
                       p('<5I', 0x10001, 0x10002, 0x10003, 0x10004, 0x10005))
        if inp.get('alt'):
            for name, val in ALT.items():
                m.uc.mem_write(inf + off[name], p('<I', val))
        # sndThunder (CSound, +0xB8) and the CRITICAL_SECTION blob tail
        # (+0x174..+0x18B): junked so the no-op ctor stubs and the
        # InitializeCriticalSection IAT stub are proven to write nothing.
        m.uc.mem_write(inf + off['sndThunder'], p('<II', 0x51515151,
                                                  0x52525252))
        m.uc.mem_write(inf + off['m_currentPosCritSect'] + 8,
                       p('<6I', 0x771, 0x772, 0x773, 0x774, 0x775, 0x776))
    # CCriticalSection lane seeded 0/0 (vptr + handle): exe's zapped
    # vtable store lands on the 0 seed; ours' stubbed ctor writes
    # nothing (c5cc710 rule).
    m.uc.mem_write(inf + off['m_currentPosCritSect'], p('<II', 0, 0))
    # scratch block ours' inlined CC ctor newses (see malloc stub below)
    mtxblk = blk_alloc(0x100)
    # m_vbMessageScreen (+0x1C6) stays zero: CVidBitmap ctor stubbed,
    # and the CResHelper lane zeros drive both sides' empty-SetResRef
    # skip paths.

    m.add_stub({'name': 'CSound::CSound', 'kind': 'code',
                'addr': addrs['snd_' + side], 'conv': 'thiscall',
                'nargs': 0, 'pop': 0})
    m.add_stub({'name': 'CVidBitmap::CVidBitmap', 'kind': 'code',
                'addr': addrs['vb_' + side], 'conv': 'thiscall',
                'nargs': 0, 'pop': 0})
    # exe: call 0x7E6C5E takes ONE stack arg (push ebx, 0x5CC395->0x5CC39C)
    # and pops it (ret 4); ours' CCriticalSection ctor is plain thiscall
    # with no stack args, so the pops differ per side.
    # exe-only call lane (ours inlines the CC ctor); inline_ok keeps the
    # compared call sequence aligned on [CSound, CVidBitmap].
    m.add_stub({'name': 'CCriticalSection::CCriticalSection', 'kind': 'code',
                'addr': addrs['cc_' + side], 'conv': 'thiscall',
                'nargs': 1 if side == 'orig' else 0,
                'pop': 4 if side == 'orig' else 0,
                'inline_ok': True})
    if side == 'orig':
        # exe's ctor calls InitializeCriticalSection directly on
        # this+0x170 (0x5CC3AB).  COMPARED-AROUND COMPAT DEVIATION: ours'
        # CCriticalSection (compat/mfc_sync.h) news a std::recursive_mutex
        # (the malloc stub below) and stores THAT heap pointer in the
        # handle slot; the exe keeps a plain CRITICAL_SECTION there, whose
        # real kernel handle InitializeCriticalSection would store.  The
        # Python stub mirrors ours' slot store on the exe side so the
        # deliberate difference drops out of the state compare -- only the
        # pointer VALUE is compared, not its meaning.  The store must
        # happen at run time via a recorded write: final_state replays
        # write logs onto pre-run snapshots, so a fixture pre-seed is
        # invisible.  rec=None keeps the call out of the compared lane.
        cc_handle = inf + off['m_currentPosCritSect'] + 4

        def _init_cs(machine, raw):
            machine.uc.mem_write(cc_handle, p('<I', mtxblk))
            machine._rec_write(cc_handle, 4, mtxblk)
            return 1, None

        m.add_stub({'name': 'InitializeCriticalSection', 'kind': 'iat',
                    'addr': 0x8472D4, 'conv': 'cdecl',
                    'nargs': 1, 'pop': 4, 'action': _init_cs,
                    'inline_ok': True})
    else:
        # ours: CCriticalSection ctor is INLINED into the CInfinity ctor
        # and news a std::recursive_mutex (compat/mfc_sync.h deviation).
        # operator new's real body runs, then calls the unbound CRT
        # malloc import (byte-crawl, Task 183 pattern) -> stub it to
        # hand back scratch the recursive_mutex init can scribble on.
        m.add_stub({'name': 'malloc', 'kind': 'iat',
                    'addr': addrs['mal_ours'], 'conv': 'cdecl',
                    'nargs': 1, 'pop': 0, 'default': {'ret': mtxblk},
                    'inline_ok': True})
    # exe-only call lane; plain 'ret' is dead on stubs, default feeds the
    # fixed tick through, and inline_ok keeps the call lanes aligned.
    m.add_stub({'name': 'GetTickCount', 'kind': 'iat',
                'addr': addrs['gkt_' + side], 'conv': 'cdecl',
                'nargs': 0, 'pop': 0, 'default': {'ret': 0x21234567},
                'inline_ok': True})
    if side == 'ours':
        # ours routes m_nLastTickCount through the platform wrapper
        # ?GetTickCount@@YAIXZ (clock.obj) which consults the replay
        # layer behind an unbound import; the exe calls the raw IAT
        # slot.  Stub the wrapper to the SAME fixed tick so both sides
        # store 0x21234567 and the replay lane stays out of the compare.
        m.add_stub({'name': 'platform::GetTickCount', 'kind': 'code',
                    'addr': addrs['gtt_ours'], 'conv': 'cdecl',
                    'nargs': 0, 'pop': 0, 'default': {'ret': 0x21234567},  # lint: ok fixed tick value, not an address
                    'inline_ok': True})
    return m
