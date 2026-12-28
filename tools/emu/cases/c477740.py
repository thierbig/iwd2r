"""CGameArea::Render (0x477740) — per-frame area render.

Shape: BeginListManipulation -> CInfinity::Render (2x, +1 under keyscroll)
-> PostRender -> CCacheStatus fade block ([0x8D0BA8] guard -> ClearAll,
SetFade(FALSE,0) inlined as two byte stores V+0x48/V+0x49, [0x8F85BC]=3)
-> [0x8F2700]=0 -> state==0 highlight arm (DrawHighlightRect) / state==3
ellipse arm (DrawEllipse, sqrt/__ftol native in both mapped images)
-> tile walk (m_lTiledObjects -> CheckTileState) -> 4 vert walks over
m_lVertSort/Back/Flight (GetShare w/ rc==5 retry, GetType vtbl+4, posZ
[obj+0xE] signed, flags [obj+0xA2]&0x10 vs options [game+0x4482],
CGameObject::Render vtbl+0x4C) -> RENDER_MESSAGESCREEN ([0x851988]==2)
early-out -> portraits (bound [area+0x1ED], count word [game+0x3846],
id dword [game+0x382E+n*4], RenderDamageArrow, ReleaseShare)
-> !byte[EW+0x13E] -> StartTime, [area+0x3DA]=0, EndListManipulation; ret 8.
Ours' port (src/CGameArea.cpp Render) is call-faithful.

MEASURED (oracle emu, 2026-12-20): see docs/evidence/477740.md.

Waivers:
- Verdicts land EQUAL(state): both sides store runtime image globals
  (CInfTileSet::m_nTextures=0 every set; s03 adds dword_8D0BA8 1->0 and
  dword_8F85BC 0->3) at per-side RVAs, so the raw write-sequence compare
  (literal tuple compare, per-side image-region writes kept) cannot match;
  final_state replays this/arg/heap only, so sets still compare. Statics
  are preset identically pre-start (write hook registers at start()).
- drawhl arg1 / drawel arg2: refs to stack locals, per-side addresses
  differ, so the rectangle and the axes they point at are recorded in
  their place (s13: the +0.5 of 0x477D0B). &m_moveDest (drawel arg1) and the
  CRect member compare unmasked - offsets converged.
- exe inlines CInfGame::GetObjectArray as `add ecx,0x372C` and
  CBaldurChitin::GetObjectGame as [baldur+0x1C54]; ours' real getters are
  out-of-line -> ours-only inline_ok hooks goa_ours/gobjgame_ours.
- exe inlines CVidMode::SetFade(FALSE,0) as byte stores V+0x48/V+0x49
  (preset 0 -> stores are 0->0, final_state unchanged); ours calls its
  real out-of-line SetFade -> ours-only sfade_ours hook (V from
  gcv_ours; exe reaches V via [chitin+0x3C4]->[+4] inlined).
- StartTime receiver masked [0]: exe inlines GetWorldTimer as
  [game+0x1B78]; ours' GetWorldTimer out-of-line -> gwm_ours -> W.
- options read converges arithmetically: exe tests dword [game+0x4482],
  ours tests m_cOptions+m_bStaticAnimations; planted same value both sides.
- exe inlines GetState as word [game+0x1B96] and GetCharacterId as
  dword [game+0x382E+n*4]; ours' out-of-line -> gstate_ours/gcid_ours.
- fake vtable: GetType at vtbl+4, CGameObject::Render at vtbl+0x4C
  (STUB_PAGE+0x800 window); obj vptrs point there both sides.
- MFC CList lists are walked inline both sides; single node {0,0,data}
  per list, head at list_base+4.
- EnterCriticalSection/LeaveCriticalSection: exe calls them via IAT
  slots 0x8472CC/0x8472C8 whose file bytes are non-code (the real bodies
  pull VC6 CRT startup tables that are NULL in the emu world - UNMAPPED
  read at 0x4a34ce, c5840e0 class); the slot VAs get iat stubs (stdcall,
  callee pops the CS address - arg masked, per-image area). Ours calls
  the compat shims ?Enter/LeaveCriticalSection@@YAXPAUCRITICAL_SECTION@@@Z
  (cdecl, caller cleans via `add esp,4` after an ILT thunk) -> code stubs
  at the map symbols. No CS state is touched by Render. sqrt/__ftol are
  native code in each side's mapped image - no stub.
"""
import struct
from pathlib import Path

CASE = {
    'name': 'CGameArea::Render',
    'short': 'CGameArea::Render drives CInfinity render + sprite walks',
    'exe': 0x477740,
    'ours': 'CGameArea::Render',
    'convention': 'thiscall',
    'this_class': 'CGameArea',
    'this_size': 0xC00,
    'members': (),
    'field_mapped': False,
    'vptr_norm': True,
    'strings': [],
    'extra': {
        'cinfrender_orig': 0x5CEFD0,
        'cinfrender_ours': ('map', '?Render@CInfinity@@QAEIPAVCVidMode@@HHPAVCVisibilityMap@@@Z'),
        'postrender_orig': 0x5CEDE0,
        'postrender_ours': ('map', '?PostRender@CInfinity@@QAEHPAVCVidMode@@HPAVCSearchBitmap@@@Z'),
        'drawhl_orig': 0x5CDDC0,
        'drawhl_ours': ('map', '?DrawHighlightRect@CInfinity@@QAEHABVCRect@@IE@Z'),
        'drawel_orig': 0x5CDC60,
        'drawel_ours': ('map', '?DrawEllipse@CInfinity@@QAEHABVCPoint@@ABVCSize@@I@Z'),
        'checktile_orig': 0x54E5B0,
        'checktile_ours': ('map', '?CheckTileState@CTiledObject@@QAEXAAVCInfinity@@@Z'),
        'clearall_orig': 0x5CBF30,
        'clearall_ours': ('map', '?ClearAll@CVRamPool@@QAEXXZ'),
        'getshare_orig': 0x599A50,
        'getshare_ours': ('map', '?GetShare@CGameObjectArray@@QAEEHEPAPAVCGameObject@@I@Z'),
        'releaseshare_orig': 0x599E70,
        'releaseshare_ours': ('map', '?ReleaseShare@CGameObjectArray@@QAEEHEI@Z'),
        'starttime_orig': 0x54F970,
        'starttime_ours': ('map', '?StartTime@CTimerWorld@@QAEXXZ'),
        'renderdamage_orig': 0x708FC0,
        'renderdamage_ours': ('map', '?RenderDamageArrow@CGameSprite@@QAEXPAVCGameArea@@PAVCVidMode@@H@Z'),
        'beginlist_orig': 0x59F9A0,
        'beginlist_ours': ('map', '?BeginListManipulation@CInfGame@@QAEXPAVCGameArea@@@Z'),
        'endlist_orig': 0x59F9D0,
        'endlist_ours': ('map', '?EndListManipulation@CInfGame@@QAEHPAVCGameArea@@@Z'),
        'gchitin_orig': 0x8CF6D8,
        'gchitin_ours': ('map', '?g_pChitin@@3PAVCChitin@@A'),
        'gbaldur_orig': 0x8CF6DC,
        'gbaldur_ours': ('map', '?g_pBaldurChitin@@3PAVCBaldurChitin@@A'),
        'ccs_orig': 0x8D0BA8,
        'ccs_ours': ('map', '?dword_8D0BA8@CCacheStatus@@2HA'),
        'sworld_orig': 0x8F85BC,
        'sworld_ours': ('map', '?dword_8F85BC@CScreenWorld@@2HA'),
        'mnt_orig': 0x8F2700,
        'mnt_ours': ('map', '?m_nTextures@CInfTileSet@@2HA'),
        'goa_ours': ('map', '?GetObjectArray@CInfGame@@QAEPAVCGameObjectArray@@XZ'),
        'gobjgame_ours': ('map', '?GetObjectGame@CBaldurChitin@@QAEPAVCInfGame@@XZ'),
        'gstate_ours': ('map', '?GetState@CInfGame@@QAEFXZ'),
        'gwm_ours': ('map', '?GetWorldTimer@CInfGame@@QAEPAVCTimerWorld@@XZ'),
        'gcv_ours': ('map', '?GetCurrentVideoMode@CChitin@@QAEPAVCVidMode@@XZ'),
        'sfade_ours': ('map', '?SetFade@CVidMode@@QAEXHI@Z'),
        'gcid_ours': ('map', '?GetCharacterId@CInfGame@@QAEHF@Z'),
        # the file's CS IAT slots hold non-code bytes (jump lands mid-CRT
        # 0x4a34cc, UNMAPPED read at 0x4a34ce, c5840e0 class) -> iat stubs
        # on the exe slots; ours routes CS through the compat shims
        # (ILT thunk -> jmp, cdecl, caller cleans) -> code stubs at the
        # map symbols (c424bd0 precedent for per-side kind/conv/pop).
        'csent_orig': 0x8472CC,
        'csleave_orig': 0x8472C8,
        'csent_ours': ('map', '?EnterCriticalSection@@YAXPAUCRITICAL_SECTION@@@Z'),
        'csleave_ours': ('map', '?LeaveCriticalSection@@YAXPAUCRITICAL_SECTION@@@Z'),
    },
    'returns': 'void',
}

# exe-side CGameArea/CInfinity/CInfGame/... offsets (exe literals allowed).
EXE = dict(
    pgame=0x234, loaded=0x1EF, nchars=0x1ED, scroll=0x238, keyscroll=0x23C,
    first=0x3DA, sel=0x3DC, movedest=0x3EE, inf=0x4CC,
    lt=0xA8E, lv=0x992, lvb=0x9AE, lvf=0x9CA,
    pvrpool=0x18, rvp=0x48, ncx=0x90, ncy=0x94,
    ew=0x1C88, paused=0x13E, posz=0xE, flags=0xA2,
    mcopts=0x43EA, staticanim=0x98, gcount=0x3846, gcid=0x382E,
    state=0x1B96, wtimer=0x1B78, opts=0x4482, is3d=0x91C, cvm=0x3C4,
    goa=0x372C, gobjgame=0x1C54,
)

VT_BASE = 0x800
VT_NAMES = ('CGameObject::GetType', 'CGameObject::Render')

SETS = {
    # loaded==0 -> early-out, zero calls (guard flip).
    's01-loaded0': dict(loaded=0),
    # plain frame: highlight arm (state 0), 2x CInfRender, no walks.
    's02-plain': dict(),
    # fade block: [ccs]=1 -> ClearAll + SetFade(FALSE,0) + [sworld]=3.
    's03-fade-first': dict(ccs=1, first=1),
    # all walks: tile node + 3 vert nodes, render/skip mix.
    's04-walks': dict(nodes='T124', posz1=-4, posz2=5, posz3=5,
                      share=['h', 'h', 'h', 'h'], pp=[1, 2, 1, 3],
                      gettype=[17, 17]),
    # keyscroll -> 3rd CInfRender + DrawHighlightRect with big rect.
    's05-keyscroll-hl': dict(keyscroll=7, sel=(100, 200, 300, 400),
                             nodes='1', posz1=7, share=['h', 'h'],
                             pp=[1, 1], gettype=[48, 48], cinfr=[0, 0, 0]),
    # flags48 0x10 + options 1 -> walk1+walk3 render.
    's06-flags48': dict(nodes='1', posz1=7, share=['h', 'h'], pp=[1, 1],
                        gettype=[48, 48]),
    # options 0 + flags48 0 -> no render on either walk.
    's07-flags48-off': dict(nodes='1', posz1=7, opts=0, flags48=0,
                            share=['h', 'h'], pp=[1, 1], gettype=[48, 48]),
    # GetShare denied (rc 5) then retry: walk1 renders, walk3 skips.
    's08-denied-retry': dict(nodes='1', posz1=-4,
                             share=['d', 'h', 'h'], pp=[1, 1, 1],
                             gettype=[17, 17]),
    # walk1 skip (posZ very negative), walk3 default unconditional render.
    's09-walk3-default': dict(nodes='1', posz1=-100, share=['h', 'h'],
                              pp=[1, 1], gettype=[9, 9]),
    # state 3 -> ellipse arm (sqrt/__ftol both sides).
    's10-ellipse': dict(state=3, sel=(100, 200, 300, 400),
                        movedest=(1000, 2000)),
    # 10 and 4*9/3=12: sqrt(244)=15.62 -> 16 (0x477D0B fadd 0.5), 12 below.
    's13-ellipse-round': dict(state=3, sel=(100, 200, 110, 209),
                              movedest=(800, 600)),
    # the radius is rounded to nearest: sqrt(20^2+13^2) = 23.85 -> 24.
    's10b-ellipse-round': dict(state=3, sel=(100, 200, 120, 210),
                               movedest=(1000, 2000)),
    # a selection dragged up and left, clamped to the view.
    's05b-hl-negative': dict(sel=(300, 400, -50, -20)),
    # portraits: GetShare(portrait 5) -> RenderDamageArrow -> ReleaseShare.
    's11-damage': dict(nchars=1, gcount=1, gcid=987654, share=['h'], pp=[5]),
    # s14: rc outside {SUCCESS,DENIED} (DELETED=2) -> walk1/3/4 skip NO
    # release (exe 0x4777F4 jne / 0x477879 jne / 0x477A95 jne), walk2 renders.
    's14-skipnorel': dict(nodes='124', posz1=-4,
                          share=['x', 'h', 'x', 'x'], pp=[1, 2, 1, 3],
                          gettype=[17, 17]),
    # s15: portrait SHARED(4) retry (exe 0x477D79/D4 both codes; ours
    # CGameArea.cpp while SHARED || DENIED) then success -> RenderDamageArrow.
    's15-portrait-shared': dict(nchars=1, gcount=1, gcid=987654,
                                share=['s', 'h'], pp=[1, 5]),
    # s16: firstRender set + paused -> skip CTimerWorld::StartTime, still
    # zero m_firstRender (exe 0x477E16 jne / ours firstRender tail).
    's16-paused': dict(first=1, paused=1),
    # s17: case-48 flags arm with options CLEAR, walk3 posZ>0 -> render
    # (exe 0x477A72 flags cmp fall-through; s06 = options arm, s07 = neither).
    's17-flags-only48': dict(nodes='1', posz1=7, opts=0, flags48=0x10,
                             share=['h', 'h'], pp=[1, 1], gettype=[48, 48]),
    # s18: same but walk1 posZ<=0 -> flags arm renders on the walk1 side
    # (exe 0x477922 fall-through), walk3 skips (48 needs posZ>0).
    's18-walk1-flags48': dict(nodes='1', posz1=-4, opts=0, flags48=0x10,
                              share=['h', 'h'], pp=[1, 1], gettype=[48, 48]),
    # 2nd CInfRender returns RENDER_MESSAGESCREEN (2) -> early-out past walks.
    's12-messagescreen': dict(cinfr=[0, 2]),
}


def _content(i, n):
    # A rect or size built in the frame: its address says nothing, so the n
    # LONGs behind argument i are recorded instead (raw[0] is the receiver).
    def act(m, raw):
        rec = ['0x%08x' % v for v in raw]
        rec[0] = 'this'
        rec[i] = struct.unpack('<%di' % n, m.uc.mem_read(raw[i], 4 * n))
        if i == 2:
            rec[1] = struct.unpack('<2i', m.uc.mem_read(raw[1], 8))
        return 0, rec
    return act


def build(side, inp, pe, addrs, ctx):
    from machine import BLK_LO, BLK_PTR, Machine, STUB_PAGE, blk_alloc
    import layout

    BLK_PTR[0] = BLK_LO
    pdb = Path(ctx['pdb'])
    our = layout.our_offsets
    E = side == 'orig'

    # Live ours-side offsets (never pinned as literals).
    pgame_o = our(pdb, 'CGameArea')['m_pGame'][0]
    loaded_o = our(pdb, 'CGameArea')['m_bAreaLoaded'][0]
    nchars_o = our(pdb, 'CGameArea')['m_nCharacters'][0]
    scroll_o = our(pdb, 'CGameArea')['m_nScrollState'][0]
    keyscroll_o = our(pdb, 'CGameArea')['m_nKeyScrollState'][0]
    first_o = our(pdb, 'CGameArea')['m_firstRender'][0]
    sel_o = our(pdb, 'CGameArea')['m_selectSquare'][0]
    movedest_o = our(pdb, 'CGameArea')['m_moveDest'][0]
    inf_o = our(pdb, 'CGameArea')['m_cInfinity'][0]
    lt_o = our(pdb, 'CGameArea')['m_lTiledObjects'][0]
    lv_o = our(pdb, 'CGameArea')['m_lVertSort'][0]
    lvb_o = our(pdb, 'CGameArea')['m_lVertSortBack'][0]
    lvf_o = our(pdb, 'CGameArea')['m_lVertSortFlight'][0]
    pvrpool_o = our(pdb, 'CInfinity')['pVRPool'][0]
    rvp_o = our(pdb, 'CInfinity')['rViewPort'][0]
    ncx_o = our(pdb, 'CInfinity')['nCurrentX'][0]
    ncy_o = our(pdb, 'CInfinity')['nCurrentY'][0]
    ew_o = our(pdb, 'CBaldurChitin')['m_pEngineWorld'][0]
    paused_o = our(pdb, 'CScreenWorld')['m_bPaused'][0]
    is3d_o = layout.nested_offset(pdb, 'CChitin', ('cVideo', 'm_bIs3dAccelerated'))
    mcopts_o = our(pdb, 'CInfGame')['m_cOptions'][0]
    staticanim_o = our(pdb, 'CGameOptions')['m_bStaticAnimations'][0]
    gcount_o = our(pdb, 'CInfGame')['m_nCharacters'][0]
    posz_o = our(pdb, 'CGameObject')['m_posZ'][0]
    flags_o = layout.nested_offset(pdb, 'CGameStatic', ('m_header', 'm_dwFlags'))

    opts = inp.get('opts', 1)
    flags48 = inp.get('flags48', 0x10)

    # blk area is 0x8000 total - size these to the max planted offset.
    CH_SZ = 0x1000
    GM_SZ = 0x4490
    assert max(EXE['is3d'], EXE['cvm'] + 4, is3d_o) < CH_SZ, 'chitin blk too small'
    assert max(EXE['wtimer'], EXE['state'], EXE['opts'], EXE['gcount'],
               EXE['gcid'], mcopts_o + staticanim_o, gcount_o) + 8 < GM_SZ, \
        'game blk too small'
    chitin = blk_alloc(CH_SZ)
    baldur = blk_alloc(0x400)
    game = blk_alloc(GM_SZ)
    ewb = blk_alloc(0x200)
    cont = blk_alloc(0x10)
    V = blk_alloc(0x80)
    W = blk_alloc(0x10)
    objsz = max(0x100, posz_o + 8, flags_o + 8)
    obj1 = blk_alloc(objsz)
    obj2 = blk_alloc(objsz)
    obj3 = blk_alloc(objsz)
    objsp = blk_alloc(objsz)
    vtbl = blk_alloc(0x100)
    tileobj = blk_alloc(0x40)
    vrpool = blk_alloc(0x10)
    nT = blk_alloc(0x10)
    n1 = blk_alloc(0x10)
    n2 = blk_alloc(0x10)
    n4 = blk_alloc(0x10)
    vm = blk_alloc(4)
    nsb = blk_alloc(4)
    area = blk_alloc(0xC00)
    objmap = {1: obj1, 2: obj2, 3: obj3, 5: objsp}

    m = Machine(side, pe, addrs[side], 'thiscall', area, 0xC00,
                [('pVidMode', vm, 4, 'val'), ('nSurface', nsb, 4, 'val')])
    m.set_this(EXE['pgame'] if E else pgame_o, struct.pack('<I', game))

    # globals: g_pChitin / g_pBaldurChitin both sides.
    m.uc.mem_write(addrs['gchitin_' + side], struct.pack('<I', chitin))
    m.uc.mem_write(addrs['gbaldur_' + side], struct.pack('<I', baldur))

    if E:
        m.uc.mem_write(chitin + EXE['is3d'], b'\x00')            # no 0x5D2DE0 call
        m.uc.mem_write(chitin + EXE['cvm'], struct.pack('<I', cont))
        m.uc.mem_write(cont + 4, struct.pack('<I', V))
        m.uc.mem_write(baldur + EXE['gobjgame'], struct.pack('<I', game))
        m.uc.mem_write(baldur + EXE['ew'], struct.pack('<I', ewb))
        m.uc.mem_write(ewb + EXE['paused'], bytes([inp.get('paused', 0)]))
        m.uc.mem_write(game + EXE['wtimer'], struct.pack('<I', W))
        m.uc.mem_write(game + EXE['state'], struct.pack('<h', inp.get('state', 0)))
        m.uc.mem_write(game + EXE['opts'], struct.pack('<I', opts))
        m.uc.mem_write(game + EXE['gcount'], struct.pack('<h', inp.get('gcount', 0)))
        m.uc.mem_write(game + EXE['gcid'], struct.pack('<I', inp.get('gcid', 0)))
        m.uc.mem_write(0x851988, struct.pack('<I', 2))           # RENDER_MESSAGESCREEN
        m.uc.mem_write(addrs['ccs_orig'], struct.pack('<I', inp.get('ccs', 0)))
        m.uc.mem_write(addrs['sworld_orig'], struct.pack('<I', 0))
        m.uc.mem_write(addrs['mnt_orig'], struct.pack('<I', 7))
    else:
        m.uc.mem_write(chitin + is3d_o, b'\x00')
        m.uc.mem_write(baldur + ew_o, struct.pack('<I', ewb))
        m.uc.mem_write(ewb + paused_o, bytes([inp.get('paused', 0)]))
        m.uc.mem_write(game + mcopts_o + staticanim_o, struct.pack('<I', opts))
        m.uc.mem_write(game + gcount_o, struct.pack('<h', inp.get('gcount', 0)))
        m.uc.mem_write(addrs['ccs_ours'], struct.pack('<I', inp.get('ccs', 0)))
        m.uc.mem_write(addrs['sworld_ours'], struct.pack('<I', 0))
        m.uc.mem_write(addrs['mnt_ours'], struct.pack('<I', 7))

    # area-relative state (per-side offsets).
    ao = EXE if E else dict(
        pgame=pgame_o, loaded=loaded_o, nchars=nchars_o, scroll=scroll_o,
        keyscroll=keyscroll_o, first=first_o, sel=sel_o, movedest=movedest_o,
        inf=inf_o, lt=lt_o, lv=lv_o, lvb=lvb_o, lvf=lvf_o)
    nodes = inp.get('nodes', '')
    m.uc.mem_write(area + ao['loaded'], bytes([inp.get('loaded', 1)]))
    m.uc.mem_write(area + ao['nchars'], bytes([inp.get('nchars', 0)]))
    m.uc.mem_write(area + ao['scroll'], struct.pack('<I', inp.get('scroll', 3)))
    m.uc.mem_write(area + ao['keyscroll'], struct.pack('<I', inp.get('keyscroll', 0)))
    m.uc.mem_write(area + ao['first'], bytes([inp.get('first', 0)]))
    m.uc.mem_write(area + ao['sel'], struct.pack('<4i', *inp.get('sel', (0, 0, 8, 8))))
    m.uc.mem_write(area + ao['movedest'],
                   struct.pack('<2i', *inp.get('movedest', (50, 60))))
    m.uc.mem_write(area + ao['lt'] + 4,
                   struct.pack('<I', nT if 'T' in nodes else 0))
    m.uc.mem_write(area + ao['lv'] + 4,
                   struct.pack('<I', n1 if '1' in nodes else 0))
    m.uc.mem_write(area + ao['lvb'] + 4,
                   struct.pack('<I', n2 if '2' in nodes else 0))
    m.uc.mem_write(area + ao['lvf'] + 4,
                   struct.pack('<I', n4 if '4' in nodes else 0))

    # embedded CInfinity state.
    io = dict(pvrpool=EXE['pvrpool'], rvp=EXE['rvp'], ncx=EXE['ncx'],
              ncy=EXE['ncy']) if E else dict(
        pvrpool=pvrpool_o, rvp=rvp_o, ncx=ncx_o, ncy=ncy_o)
    infbase = area + ao['inf']
    m.uc.mem_write(infbase + io['pvrpool'], struct.pack('<I', vrpool))
    m.uc.mem_write(infbase + io['rvp'], struct.pack('<4i', 0, 0, 640, 480))
    m.uc.mem_write(infbase + io['ncx'], struct.pack('<i', 50))
    m.uc.mem_write(infbase + io['ncy'], struct.pack('<i', 60))

    # list nodes {prev,next,data} and objects (vptr, posZ, header flags).
    m.uc.mem_write(nT, struct.pack('<III', 0, 0, tileobj))
    m.uc.mem_write(n1, struct.pack('<III', 0, 0, 1))
    m.uc.mem_write(n2, struct.pack('<III', 0, 0, 2))
    m.uc.mem_write(n4, struct.pack('<III', 0, 0, 3))
    for o in (obj1, obj2, obj3, objsp):
        m.uc.mem_write(o, struct.pack('<I', vtbl))
    po = EXE['posz'] if E else posz_o
    pf = EXE['flags'] if E else flags_o
    for key, o in (('posz1', obj1), ('posz2', obj2), ('posz3', obj3)):
        m.uc.mem_write(o + po, struct.pack('<i', inp.get(key, 0)))
        m.uc.mem_write(o + pf, struct.pack('<I', flags48))
    m.uc.mem_write(objsp + po, struct.pack('<i', 0))
    m.uc.mem_write(objsp + pf, struct.pack('<I', flags48))
    m.uc.mem_write(vtbl + 4, struct.pack('<I', STUB_PAGE + VT_BASE))
    m.uc.mem_write(vtbl + 0x4C, struct.pack('<I', STUB_PAGE + VT_BASE + 0x10))

    stubs = [
        # exe: IAT slot, stdcall (callee pops the CS ptr). ours: compat
        # shim body, cdecl (caller's `add esp,4` cleans) via ILT jmp.
        dict(name='EnterCriticalSection',
             kind='iat' if side == 'orig' else 'code',
             addr=addrs['csent_' + side],
             conv='stdcall' if side == 'orig' else 'cdecl',
             nargs=1, pop=4 if side == 'orig' else 0,
             arg_masks=[0], default={'ret': 0}),
        dict(name='LeaveCriticalSection',
             kind='iat' if side == 'orig' else 'code',
             addr=addrs['csleave_' + side],
             conv='stdcall' if side == 'orig' else 'cdecl',
             nargs=1, pop=4 if side == 'orig' else 0,
             arg_masks=[0], default={'ret': 0}),
        dict(name='CInfGame::BeginListManipulation', kind='code',
             addr=addrs['beginlist_' + side], conv='thiscall',
             nargs=1, pop=4, default={'ret': 0}),
        dict(name='CInfGame::EndListManipulation', kind='code',
             addr=addrs['endlist_' + side], conv='thiscall',
             nargs=1, pop=4, default={'ret': 0}),
        dict(name='CVRamPool::ClearAll', kind='code',
             addr=addrs['clearall_' + side], conv='thiscall',
             nargs=0, pop=0, default={'ret': 0}),
        dict(name='CTiledObject::CheckTileState', kind='code',
             addr=addrs['checktile_' + side], conv='thiscall',
             nargs=1, pop=4, default={'ret': 0}),
        dict(name='CInfinity::Render', kind='code',
             addr=addrs['cinfrender_' + side], conv='thiscall',
             nargs=4, pop=16, default={'ret': 0},
             rets=list(inp.get('cinfr', [0, 0]))),
        dict(name='CInfinity::PostRender', kind='code',
             addr=addrs['postrender_' + side], conv='thiscall',
             nargs=3, pop=12, default={'ret': 0}),
        dict(name='CInfinity::DrawHighlightRect', kind='code',
             addr=addrs['drawhl_' + side], conv='thiscall',
             nargs=3, pop=12, default={'ret': 0},
             arg_masks=[None, 0, None, None], action=_content(1, 4)),
        dict(name='CInfinity::DrawEllipse', kind='code',
             addr=addrs['drawel_' + side], conv='thiscall',
             nargs=3, pop=12, default={'ret': 0},
             arg_masks=[None, None, 0, None], action=_content(2, 2)),
        dict(name='CTimerWorld::StartTime', kind='code',
             addr=addrs['starttime_' + side], conv='thiscall',
             nargs=0, pop=0, default={'ret': 0}, arg_masks=[0]),
        dict(name='CGameSprite::RenderDamageArrow', kind='code',
             addr=addrs['renderdamage_' + side], conv='thiscall',
             nargs=3, pop=12, default={'ret': 0}),
    ]
    gs = dict(name='CGameObjectArray::GetShare', kind='code',
              addr=addrs['getshare_' + side], conv='thiscall',
              nargs=4, pop=16, default={'ret': 2},
              arg_masks=[None, None, 0xFF, None, None])
    sh = inp.get('share')
    if sh:
        gs['rets'] = [
            0 if s == 'h' else (5 if s == 'd' else (4 if s == 's' else 2))
            for s in sh]
        pp = inp.get('pp') or []
        gs['rets_writes'] = [
            [(2, [objmap[i]])] if s == 'h' else []
            for s, i in zip(sh, pp)]
    stubs.append(gs)
    stubs.append(dict(name='CGameObjectArray::ReleaseShare', kind='code',
                      addr=addrs['releaseshare_' + side], conv='thiscall',
                      nargs=3, pop=12, default={'ret': 0},
                      arg_masks=[None, None, 0xFF, None]))
    stubs.append(dict(name=VT_NAMES[0], kind='code',
                      addr=STUB_PAGE + VT_BASE, conv='thiscall',
                      nargs=0, pop=0, default={'ret': 0},
                      rets=list(inp['gettype']) if inp.get('gettype') else None))
    stubs.append(dict(name=VT_NAMES[1], kind='code',
                      addr=STUB_PAGE + VT_BASE + 0x10, conv='thiscall',
                      nargs=3, pop=12, default={'ret': 0}))
    for s in stubs:
        if s.get('rets') is None:
            s.pop('rets', None)
        m.add_stub(s)

    # ours-only inline_ok hooks: exe inlines these getters/stores.
    if side != 'orig':
        m.add_stub(dict(name='CInfGame::GetObjectArray', kind='code',
                        addr=addrs['goa_ours'], conv='thiscall',
                        nargs=0, pop=0, arg_masks=[0],
                        default={'ret': game + EXE['goa']}, inline_ok=True))
        m.add_stub(dict(name='CBaldurChitin::GetObjectGame', kind='code',
                        addr=addrs['gobjgame_ours'], conv='thiscall',
                        nargs=0, pop=0, arg_masks=[0],
                        default={'ret': game}, inline_ok=True))
        m.add_stub(dict(name='CInfGame::GetState', kind='code',
                        addr=addrs['gstate_ours'], conv='thiscall',
                        nargs=0, pop=0, arg_masks=[0],
                        default={'ret': inp.get('state', 0)}, inline_ok=True))
        m.add_stub(dict(name='CInfGame::GetWorldTimer', kind='code',
                        addr=addrs['gwm_ours'], conv='thiscall',
                        nargs=0, pop=0, arg_masks=[0],
                        default={'ret': W}, inline_ok=True))
        m.add_stub(dict(name='CChitin::GetCurrentVideoMode', kind='code',
                        addr=addrs['gcv_ours'], conv='thiscall',
                        nargs=0, pop=0, arg_masks=[0],
                        default={'ret': V}, inline_ok=True))
        m.add_stub(dict(name='CVidMode::SetFade', kind='code',
                        addr=addrs['sfade_ours'], conv='thiscall',
                        nargs=2, pop=8, arg_masks=[0, 0, 0],
                        default={'ret': 0}, inline_ok=True))
        m.add_stub(dict(name='CInfGame::GetCharacterId', kind='code',
                        addr=addrs['gcid_ours'], conv='thiscall',
                        nargs=1, pop=4, arg_masks=[0, 0],
                        default={'ret': inp.get('gcid', 0)}, inline_ok=True))

    record = m._rec_args

    def rec_args(spec, raw):
        out = record(spec, raw)
        for name, slot, n in (('CInfinity::DrawHighlightRect', 1, 4),
                              ('CInfinity::DrawEllipse', 2, 2)):
            if spec['name'] == name:
                out[slot] = 'at:%s' % (struct.unpack(
                    '<%di' % n, bytes(m.uc.mem_read(raw[slot], 4 * n))),)
        return out
    m._rec_args = rec_args
    return m
