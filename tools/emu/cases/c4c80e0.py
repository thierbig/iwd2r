"""differential emu case: CGameObject::FloatText (0x4C80E0).

Spec from the exe listing (0x4c80e0, verified instruction-by-instruction)
against ours' ?FloatText@CGameObject@@QAEXIHH@Z (map 0x596A40, CGameObject.obj).

FloatText(UINT strRef, int x, int y) floats a TLK string over the object.
The arms driven by these sets, in exe order:

  - pos gate: exit iff m_pos.x == -1 AND m_pos.y == -1 (two compares, the
    second only reached when x == -1 -- pos-x-only / pos-y-only pin the &&
    shape: either non-(-1) coordinate continues into the body).
  - strRes local: default STR_RES ctor (exe real call 0x7A8BB0; ours ctor
    itself inlined, but its embedded CSound member ctor IS a real call on
    both sides) then, on every post-ctor exit, the STR_RES dtor tail
    (exe 0x7A8E20 + CString dtor 0x7FCC1A).  The embedded CSound ctor/dtor
    is STUBBED both sides (see stub policy): its real body stores
    &chitin->soundMixer into the per-image static CSound::m_pSoundMixer
    (exe BSS 0x9060EC / ours ??m_pSoundMixer@CSound -- proved with a
    mem-write hook: orig `mov [0x9060EC], ecx` @0x7A8C0C, ours
    `mov [0xEEEA7C], eax` @0x7D1B46, both values chitin+0x3C8, i.e. the
    CChitin::m_soundMixer offset agrees across the rebuild).
  - provider gate: [g_pChitin+0x96E] (CChitin::cNetwork.m_nServiceProvider)
    vs the image constant 0 -- planted 0, so the hosting-byte read +
    Sleep(0x19) arm (IAT 0x8472C4) is skipped on both sides.
  - field_1C gate: nonzero would walk the area's float-text list via
    GetShare 0x599A50 (SHARED 4 / DENIED 5 / SUCCESS 0, RemoveFromArea
    vcall) -- NOT driven here (machine.py has no out-param write action and
    a DENIED script would loop); every set plants field_1C == 0.
  - strRef gate: strRef == 0 -> [this+field_1C] = 0 and exit (the only
    tracked write in the case, field-mapped: exe +0x1C -> ours live).
  - area gate: m_pArea vs m_gameAreas[visibleArea] (game+0x37E0 byte,
    game+0x37E2 dword[] exe / live ours PDB offsets) -- pointer compare
    only; wrong-area plants visibleArea 1 over a NULL slot -> silent exit.
  - Fetch: CTlkTable::Fetch(strRef, &strRes) (exe 0x7941D0, ours map) --
    STUBBED both sides, rets [0], recorded (this and &strRes masked:
    receiver = chitin+exe 0x1CAC vs chitin+ours m_cTlkTable, strRes is a
    per-side stack local).  Its stub writes nothing, so the strRes szText
    keeps the empty CString both sides -> the nDataLength==0 gate
    (exe [pData-8]) exits before TrimLeft/GetObjectType/opnew/DisplayName.

Past the empty-text gate the fetched-* sets drive: Fetch's Python action
plants the szText CStringData (LOCKED header -- see the stub comment),
the real TrimLeft (no-op on space-free text), the GetObjectType VCALL --
a fake vtable at this+0 with slot +4 pointing at a per-side stub whose
ret each set steers (c431140 recipe) -- so got=0 takes pt = m_pos,
got=0x41 (TYPE_TRIGGER) takes pt = m_posTrapOrigin (planted at the
pinned 0x616 both sides) and runs the SetPositionInView tail, got=0x31
(TYPE_SPRITE) passes the GetName gate inside the log block.  The CGameText
block is reached past the opnew 0x7FC95B stub: the ctor itself (exe
0x4CB340, ours ??0CGameText@@QAE@PAVCGameArea@@ABVCPoint@@EEABVCString@@@Z)
is STUBBED both sides -- its real body chains into the CGameObject base
ctor 0x4C7B30 -> the static-default CAIObjectType assign (0x40B6E0 ->
operator=(CString const&) on the BSS static 0x8C76C8) which needs CRT
static init emu never runs (the fetched-* sets crashed at 0x7fcd28 on
exactly that before the stub).  So the ctor BODY (base-ctor chain,
m_nLines init) is NOT verified here: the stub returns the zeroed opnew
block, the id swap / m_nLines tail read 0s on both sides, and what the
case still verifies past it is the ARGUMENT STREAM (pt dispatch, x/y,
&szText) plus everything after: the dup-float option (exe [game+0x44A6]
= ours m_cOptions.m_bDuplicateFloatingText, same offset) steers the
IsOnScreen/GetName/DisplayText block -- IsOnScreen (exe 0x4CB9B0) and
DisplayText (exe 0x692290, receiver [g_pBaldurChitin+0x1C88] =
m_pEngineWorld -> CScreenWorld, both sides same offset) are stubbed
levers (rets 1 / rets 0) with their ARGUMENTS compared raw (the -1 arg
is exe rdata [0x84C960] = 0xFFFFFFFF = ours' literal), GetName (exe
0x71F760 = ours ?GetName@CGameSprite@@QAEABVCString@@XZ, REFERENCE
return -- fast path `lea eax,[esi+0x5a0]`, call site pushes nothing)
is stubbed with a planted CString OBJECT (m_pchData -> a placed
CStringData with an nRefs=100 header, set bytes), and the sName
assignment itself -- operator=(CString const&) -- is STUBBED both
sides with a symmetric COW-share action: the exe real 0x7FCD07
shares only when nRefs >= 0 and would bounce off the stubbed
InterlockedIncrement, while ours' compat operator= (mfc_string.obj)
DEEP-COPIES via Assign(PBDH) 0x9b64d0 -> __imp__memcpy 0x1115a34
(unbound junk = the 0xd1a1a4 crash) -- a compat-lib divergence this
case may not resolve, so both bodies are deferred and the share the
exe listing shows is encoded by the stub (dst.m_pchData =
src.m_pchData, no refcount write -- the InterlockedIncrement/
Decrement lanes are already no-write stubs both sides).
Still out of reach: field_1C != 0 (the float-text
list walk, documented above) and the hosting/Sleep arm (provider pinned
0).

stub policy: Fetch is the ONLY recorded stub with effects on the gate
path, symmetric both sides; CSound ctor/dtor are stubbed COMPARED both
sides (c428ad0 precedent -- their real bodies' per-image-static store
can never match); the CGameText ctor/IsOnScreen/DisplayText/GetName/
SetPositionInView stubs above are the same doctrine, deferred (imagined
state, arguments + downstream effects compared).
The rest of the exe-side STR_RES ctor/dtor and CString dtor run REAL
(their writes are stack-lane locals + the locked afxEmptyString header at
0x8C176C -- refcount -1 so no free); the CRT/Interlocked slots they
could reach are pre-stubbed inline_ok defensively (malloc 0x7E9772,
opdel 0x7FC984, free 0x7E9689, InterlockedIncrement 0x847138 /
InterlockedDecrement 0x847140 -- never hit with the locked empty
string; opnew is NOT defensive any more -- the fetched-* sets reach it,
so it is a recorded both-side stub returning the same zeroed block).
Ours inlines its STR_RES ctor/dtor and calls only the real CSound
ctor/dtor (stubbed to match): its default CString points at its own
static empty header (nDataLength 0 at [-8], same VC6 CStringData layout
the empty gate reads).

fixture: deterministic blobs at identical addresses both sides
(BLK_PTR reset per build) -- this, CBaldurChitin stand-in (g_pBaldurChitin
-> blob; game seam: exe reads [chitin+0x1C54] itself, ours through its
inlined getter over [chitin+m_pObjectGame]), a bare CChitin stand-in for
g_pChitin (provider dword 0 at each side's live cNetwork offset), CInfGame
game blob (m_visibleArea byte, m_gameAreas[0] = area, [1] = 0), and a
g3.CGameArea blob planted with g3.plant_area (unread by these arms -- the
area gate compares the pointer -- but planted so the G3-AREA fixture
asserts ours' visibility-map offsets fit).  this-lane plants at per-side
live offsets: m_pos (CPoint), m_pArea, field_1C 0, m_id 0x1234.  The three
stack args (strRef, x, y) are value args through 4-byte 'val' arg_blocks
(Machine pushes each slot's CONTENT -- the c480c00 *pData pattern); x/y
are dead until the CGameText path, planted arbitrary.
"""
import struct
from pathlib import Path

import g3

EXE_FETCH = 0x7941D0            # CTlkTable::Fetch (orig)
EXE_GPB = 0x8CF6DC              # g_pBaldurChitin (orig)
EXE_GPC = 0x8CF6D8              # g_pChitin (orig)
EXE_CH_GAME = 0x1C54            # exe CBaldurChitin::m_pObjectGame
EXE_PROVIDER = 0x96E            # exe CChitin::cNetwork.m_nServiceProvider
EXE_VIS_AREA = 0x37E0           # exe CInfGame::m_visibleArea (BYTE)
EXE_GAME_AREAS = 0x37E2         # exe CInfGame::m_gameAreas[]
EXE_DUP = 0x44A6                # exe CInfGame::m_cOptions.m_bDuplicateFloatingText
EXE_CTOR_TEXT = 0x4CB340        # exe CGameText::CGameText (stubbed both sides)
EXE_ISONSCREEN = 0x4CB9B0       # exe CGameText::IsOnScreen
EXE_GETNAME = 0x71F760          # exe CGameSprite::GetName (ref return)
EXE_OPASG = 0x7FCD07            # exe CString::operator=(CString const&)
EXE_DISPLAY = 0x692290          # exe CScreenWorld::DisplayText
EXE_SETPOS = 0x4CB820           # exe CGameText::SetPositionInView

CHITIN_SZ = 0x1D00              # CBaldurChitin stand-in (m_pEngineWorld +0x1C88 needs 0x1C8C)
CH2_SZ = 0x1100                 # bare CChitin stand-in (provider byte)
GAME_SZ = 0x4500                # CInfGame stand-in (m_cOptions ends 0x44AA)

CASE = {
    'name': 'CGameObject::FloatText',
    'short': 'floating-text gates: pos == (-1,-1) exit, provider/hosting '
             'skip, field_1C list walk skipped (0), strRef == 0 -> '
             'field_1C = 0 write, area-pointer gate, Fetch stub -> empty '
             'TLK text exit',
    'exe': 0x4C80E0,
    'ours': ('map', '?FloatText@CGameObject@@QAEXIHH@Z'),
    'convention': 'thiscall',
    'this_class': 'CGameObject',
    'this_size': 0x620,         # exe measures 0x6E; headroom for the plants
    'members': ('m_pos', 'm_pArea', 'field_1C', 'm_id'),
    'field_mapped': True,
    'returns': 'void',
    'extra': {
        'gpb_orig': EXE_GPB,
        'gpb_ours': ('map', '?g_pBaldurChitin@@3PAVCBaldurChitin@@A'),
        'gpc_orig': EXE_GPC,
        'gpc_ours': ('map', '?g_pChitin@@3PAVCChitin@@A'),
        'fetch_orig': EXE_FETCH,
        'fetch_ours': ('map', '?Fetch@CTlkTable@@QAEEIAAUSTR_RES@@@Z'),
        'snd_orig': 0x7A8BB0,
        'snd_ours': ('map', '??0CSound@@QAE@XZ'),
        'sndd_orig': 0x7A8E20,
        'sndd_ours': ('map', '??1CSound@@UAE@XZ'),
        'got_orig': 0x431231,       # CGameObject::GetObjectType, inside the fn: the fake vtable slot target
        'got_ours': ('map', '?GetObjectType@CGameObject@@UAEEXZ'),
        'ctxt_orig': EXE_CTOR_TEXT,
        'ctxt_ours': ('map', '??0CGameText@@QAE@PAVCGameArea@@ABVCPoint@@EEABVCString@@@Z'),
        'isos_orig': EXE_ISONSCREEN,
        'isos_ours': ('map', '?IsOnScreen@CGameText@@QAEHXZ'),
        'gname_orig': EXE_GETNAME,
        'gname_ours': ('map', '?GetName@CGameSprite@@QAEABVCString@@XZ'),
        'opasg_orig': EXE_OPASG,
        'opasg_ours': ('map', '??4CString@@QAEAAV0@ABV0@@Z'),
        'disp_orig': EXE_DISPLAY,
        'disp_ours': ('map', '?DisplayText@CScreenWorld@@QAEPAU__POSITION@@ABVCString@@0IIHE@Z'),
        'spos_orig': EXE_SETPOS,
        'spos_ours': ('map', '?SetPositionInView@CGameText@@QAEXABVCPoint@@@Z'),
        'opnew2_orig': 0x7FC95B,    # exe operator new (also the defensive kit below)
        'opnew2_ours': ('map', '??2@YAPAXI@Z'),
        'freei_ours': ('map', '__imp__free'),
        'malloci_ours': ('map', '__imp__malloc'),
        # NOTE: opnew itself is stubbed in build()'s both-side kit (below);
        # these entries exist so a() can resolve the addresses there.
    },
}


def build(side, inp, pe, addrs, ctx):
    # build() is exec'd without module globals -- keep constants local
    EXE_CH_GAME = 0x1C54
    EXE_PROVIDER = 0x96E
    EXE_VIS_AREA = 0x37E0
    EXE_GAME_AREAS = 0x37E2
    EXE_DUP = 0x44A6
    CHITIN_SZ = 0x1D00
    CH2_SZ = 0x1100
    GAME_SZ = 0x4500
    from machine import (BLK_LO, BLK_PTR, HEAP_LO, Machine, blk_alloc)
    BLK_PTR[0] = BLK_LO
    pack = struct.pack
    a = lambda n: addrs[n]
    pdb = Path(pe.path).with_suffix('.pdb')

    size = max(CASE['this_size'], ctx.get('our_end') or 0)
    this = blk_alloc(size)
    chitin = blk_alloc(CHITIN_SZ)
    ch2 = blk_alloc(CH2_SZ)
    game = blk_alloc(GAME_SZ)
    area = blk_alloc(g3.AREA_SZ)
    sr1, sr2, sr3 = blk_alloc(4), blk_alloc(4), blk_alloc(4)

    m = Machine(side, pe, a('orig' if side == 'orig' else 'ours'),
                CASE['convention'], this, size,
                [('strRef', sr1, 4, 'val'), ('x', sr2, 4, 'val'),
                 ('y', sr3, 4, 'val')])

    # ---- live layout: exe literals from the listing, ours from the PDB --
    if side == 'orig':
        ch = EXE_CH_GAME
        prov = EXE_PROVIDER
        vis_area = EXE_VIS_AREA
        areas = EXE_GAME_AREAS
        dup = EXE_DUP
        ew = 0x1C88               # exe CBaldurChitin::m_pEngineWorld
    else:
        import layout
        bo = layout.our_offsets(pdb, 'CBaldurChitin')
        cc = layout.our_offsets(pdb, 'CChitin')
        gi = layout.our_offsets(pdb, 'CInfGame')
        ch = bo['m_pObjectGame'][0]
        prov = layout.nested_offset(pdb, 'CChitin',
                                    ('cNetwork', 'm_nServiceProvider'))
        vis_area = gi['m_visibleArea'][0]
        areas = gi['m_gameAreas'][0]
        dup = layout.nested_offset(pdb, 'CInfGame',
                                   ('m_cOptions', 'm_bDuplicateFloatingText'))
        ew = bo['m_pEngineWorld'][0]
        assert ch + 4 <= CHITIN_SZ
        assert ew + 4 <= CHITIN_SZ
        assert prov + 4 <= CH2_SZ
        assert max(vis_area, areas) + 8 <= GAME_SZ
        assert dup + 4 <= GAME_SZ

    # ---- globals: g_pBaldurChitin -> chitin -> game; g_pChitin -> ch2 ----
    m.uc.mem_write(a('gpb_' + side), pack('<I', chitin))
    m.uc.mem_write(chitin + ch, pack('<I', game))
    m.uc.mem_write(a('gpc_' + side), pack('<I', ch2))
    m.uc.mem_write(ch2 + prov, pack('<I', 0))   # provider 0: skip Sleep arm

    # m_pEngineWorld -> a bare CScreenWorld stand-in: the DisplayText stub
    # never dereferences the receiver, but both sides must LOAD the same
    # pointer (the receiver lands in the compared records)
    engine = blk_alloc(0x40)
    m.uc.mem_write(chitin + ew, pack('<I', engine))

    # ---- area blob (unread by these arms; g3 fixture asserts the fit) ---
    g3.plant_area(m, side, area, inp, g3.area_offsets(side, pdb), game=game)

    # ---- CInfGame: visibleArea + m_gameAreas ----------------------------
    m.uc.mem_write(game + vis_area, pack('<B', inp['visible']))
    m.uc.mem_write(game + areas, pack('<I', area))
    m.uc.mem_write(game + areas + 4, pack('<I', 0))
    m.uc.mem_write(game + dup, pack('<I', inp.get('dup', 0)))

    # ---- this-lane plants, each side's live offsets ----------------------
    off = ctx['off'][side]
    m.set_this(off['m_pos'], pack('<ii', inp['px'], inp['py']))
    m.set_this(off['m_pArea'], pack('<I', area))
    m.set_this(off['field_1C'], pack('<i', 0))
    m.set_this(off['m_id'], pack('<I', 0x1234))
    # the trigger tail reads this as CGameTrigger::m_posTrapOrigin -- the
    # exe literal 0x616, ours pinned to the same offset (CGameTrigger.h)
    m.set_this(0x616, pack('<ii', inp.get('tx', 0), inp.get('ty', 0)))

    # ---- stack args (value args: Machine pushes the slot content) --------
    m.uc.mem_write(sr1, pack('<I', inp['strref']))
    m.uc.mem_write(sr2, pack('<i', inp['x']))
    m.uc.mem_write(sr3, pack('<i', inp['y']))

    # ---- fake vtable for the GetObjectType vcalls (c431140 recipe) -------
    # the fresh this-lane is zeroed, so every set that passes the empty
    # gate needs a vptr or the `call [edx+4]` lands in the void
    vt = blk_alloc(0x50)
    m.uc.mem_write(this, pack('<I', vt))
    m.uc.mem_write(vt + 4, pack('<I', a('got_' + side)))
    m.add_stub({'name': 'CGameObject::GetObjectType', 'kind': 'code',
                'addr': a('got_' + side), 'conv': 'thiscall',
                'nargs': 0, 'pop': 0, 'arg_masks': [None],
                'default': {'ret': 0},
                'rets': [inp['got'], inp.get('got2') or 0]
                if inp.get('got') is not None else [0, 0]})
    # got2: the SECOND vcall answer.  The script exhausts to 0 after that,
    # which is what the remaining arms want: fetched-trigger (dup 0) has no
    # dup-body call, so call 2 IS the tail gate -> SetPositionInView runs;
    # fetched-sprite spends call 2 on the log block's sprite check ->
    # GetName; its tail gate falls past the script to 0 (not a trigger).
    # Call order per set (verified in the verbose call streams):
    #   text:    pt-check, tail-check(skipped)   dup 0 -> no dup-body call
    #   trigger: pt-check, tail-check(got2)      tail runs
    #   sprite:  pt-check, dup-body(got2) GetName, tail-check(0) skipped

    # ---- stubs ------------------------------------------------------------
    # Fetch: machine-level case stubs never reach World.answer's fills, so
    # the fetched-* sets hand the stub a Python action that plants the TLK
    # text itself: a CStringData header + chars+NUL, LOCKED (nRefs=-1) so
    # neither side's real ~CString/TrimLeft/operator= refcount machinery
    # fires (a real Fetch would leave nRefs=1; this is stubbed-callee
    # state, not a source claim).  raw is UNdecoded at machine level --
    # `this` first, receiver not popped -- so raw[2] is &strRes on both
    # sides; the action writes only the m_pchData cell (rec=None keeps the
    # compared records masked, exactly as without the action).
    fetch_spec = {'name': 'Fetch', 'kind': 'code', 'addr': a('fetch_' + side),
                  'conv': 'thiscall', 'nargs': 2, 'pop': 8,
                  'arg_masks': [0, None, 0], 'rets': [0]}
    if inp.get('text') is not None:
        text = inp['text']
        cd = blk_alloc(0x10 + len(text))     # same sequence both sides: text is set-wide
        m.uc.mem_write(cd, pack('<iii', -1, len(text), len(text)) + text + b'\0')

        def fetch_fill(m, raw, _cd=cd):
            m.uc.mem_write(raw[2], pack('<I', _cd + 0xC))
            return 0, None
        fetch_spec['action'] = fetch_fill
    m.add_stub(fetch_spec)
    # CSound ctor/dtor (embedded in the STR_RES local): compared, symmetric
    # -- the real bodies store &chitin->soundMixer into the per-image
    # static CSound::m_pSoundMixer, a BSS address that can never match
    m.add_stub({'name': 'CSound::CSound', 'kind': 'code', 'addr': a('snd_' + side),
                'conv': 'thiscall', 'nargs': 0, 'pop': 0, 'arg_masks': [0]})
    m.add_stub({'name': 'CSound::~CSound', 'kind': 'code', 'addr': a('sndd_' + side),
                'conv': 'thiscall', 'nargs': 0, 'pop': 0, 'arg_masks': [0]})

    # ---- CGameText path (see the docstring): ctor + callees stubbed BOTH
    # sides; arguments compared raw where addresses line up, content
    # verified through the compared stack lane / opnew-block reads.
    # CGameText ctor: 5 stack args, rets the zeroed opnew block.  x/y are
    # BYTE params in both signatures -- mask at byte width (VC6 pushes
    # sub-dword params with dead high bits); pointers whose frames differ
    # (&pt, &szText) masked.
    m.add_stub({'name': 'CGameText::CGameText', 'kind': 'code',
                'addr': a('ctxt_' + side), 'conv': 'thiscall',
                'nargs': 5, 'pop': 20,
                'arg_masks': [0, None, 0, 0xFF, 0xFF, 0],
                'default': {'ret': HEAP_LO + 0x8000}})
    # IsOnScreen: LEVER, not a claim -- the real body reads
    # [g_pBaldurChitin]->[screenState+4] which has no fixture; rets 1
    # keeps the dup-gated log block reachable on both sides.
    m.add_stub({'name': 'CGameText::IsOnScreen', 'kind': 'code',
                'addr': a('isos_' + side), 'conv': 'thiscall',
                'nargs': 0, 'pop': 0, 'arg_masks': [0], 'rets': [1]})
    # GetName: NOT an sret callee -- exe 0x71F760 returns a REFERENCE
    # (fast path `lea eax,[esi+0x5a0]` = &m_sName; the FloatText call site
    # 0x4c82fb pushes nothing before `call 0x71f760`), and ours'
    # ?GetName@CGameSprite@@QAEABVCString@@XZ is the same reference ABI.
    # So: no stack args (nargs 0, pop 0), and the stub returns the address
    # of a planted 4-byte CString OBJECT whose m_pchData points into the
    # placed CStringData below.  The header is nRefs=100 so both sides'
    # dtor machinery leaves the plant alone: exe ~sName bounces off the
    # no-write InterlockedDecrement stub (never reaches 0), ours'
    # Release 0x9b6f50 frees only through the stubbed __imp__free and
    # resets m_pchData to its own static empty (same lane shape the
    # locked strRes dtor already leaves, absorbed by the fetched-text
    # runs).  (The
    # draft's sret spec -- nargs 1, pop 4, write raw[1] -- never fired and
    # would have eaten the return address; raw[1] is `this` at this width.)
    if inp.get('name') is not None:
        nm = inp['name']
        ncd = blk_alloc(0x10 + len(nm))      # set-wide input: same both sides
        m.uc.mem_write(ncd, pack('<iii', 100, len(nm), len(nm)) + nm + b'\0')
        nobj = blk_alloc(4)                  # the CString object itself
        m.uc.mem_write(nobj, pack('<I', ncd + 0xC))
        m.add_stub({'name': 'CGameSprite::GetName', 'kind': 'code',
                    'addr': a('gname_' + side), 'conv': 'thiscall',
                    'nargs': 0, 'pop': 0, 'arg_masks': [0],
                    'rets': [nobj]})
        # operator=(CString const&): STUBBED BOTH sides with a symmetric
        # COW-share action (see the docstring for why ours' body must be
        # deferred: it deep-copies through the unbound __imp__memcpy).
        # Machine-level raw is UNdecoded, `this` first -- the fetch_fill
        # convention -- so raw[0] = this (dst sName, per-side stack
        # address), raw[1] = &src (the GetName return object, = nobj both
        # sides); both masked, records masked (rec=None), the WRITE lands
        # in the compared lanes.  Return 0 (real: &dst, ignored by the
        # caller -- the next op is the log call).
        def opasg(mm, raw):
            # bytes(): this binding's mem_read answers a bytearray, which
            # its mem_write refuses (ctypes c_char_p conversion)
            mm.uc.mem_write(raw[0], bytes(mm.uc.mem_read(raw[1], 4)))
            return 0, None
        m.add_stub({'name': 'CString::operator=(CString const&)',
                    'kind': 'code', 'addr': a('opasg_' + side),
                    'conv': 'thiscall', 'nargs': 1, 'pop': 4,
                    'arg_masks': [0, 0], 'action': opasg})
    # DisplayText: 6 stack args; &sName/&szText frames differ -> masked,
    # the scalar args compared (RGB 0xBED7D7, exe rdata [0x84C960] = -1 =
    # ours' literal, FALSE 0); receiver = the engine stand-in, compared.
    m.add_stub({'name': 'CScreenWorld::DisplayText', 'kind': 'code',
                'addr': a('disp_' + side), 'conv': 'thiscall',
                'nargs': 6, 'pop': 24,
                'arg_masks': [None, 0, 0, None, None, None],
                'rets': [0]})
    # SetPositionInView (the trigger tail): pt2 content sits in the
    # compared stack lane; the receiver + &pt2 frames differ -> masked.
    m.add_stub({'name': 'CGameText::SetPositionInView', 'kind': 'code',
                'addr': a('spos_' + side), 'conv': 'thiscall',
                'nargs': 1, 'pop': 4, 'arg_masks': [0, 0], 'rets': [0]})
    # operator new BOTH sides now that the fetched-* sets reach it: the
    # size arg differs by construction (exe sizeof(CGameText) 0x658 vs
    # ours' own -- a layout claim, not this function's body) -> masked.
    # Stubbed, neither side's real allocator runs; both get the same
    # zeroed block, which is also the stubbed ctor's return value.
    m.add_stub({'name': 'operator new', 'kind': 'code',
                'addr': a('opnew2_' + side), 'conv': 'cdecl',
                'nargs': 1, 'pop': 0, 'arg_masks': [0],
                'rets': [HEAP_LO + 0x8000], 'inline_ok': True})
    if side != 'orig':
        # ours' compat CString releases through the ucrt IMPORT slots
        # (CString::Release's std::free descends __imp__free,
        # compat/mfc_string.cpp; c769bf0 recipe): unbound junk in the raw
        # image -- the first fetched-* PC trace crashed executing the
        # __FILE__ literal at 0xd1a2ee through the 0x1115bfc slot.  The
        # exe side's free/malloc are the fixed-address code stubs above;
        # ours are kind 'iat'.
        m.add_stub({'name': 'free', 'kind': 'iat', 'addr': a('freei_' + side),
                    'conv': 'cdecl', 'nargs': 1, 'pop': 0,
                    'default': {'ret': 1}, 'inline_ok': True})
        m.add_stub({'name': 'malloc', 'kind': 'iat',
                    'addr': a('malloci_' + side), 'conv': 'cdecl',
                    'nargs': 1, 'pop': 0, 'default': {'ret': HEAP_LO + 0xB000},
                    'inline_ok': True})
    if side == 'orig':
        # defensive: what the REAL STR_RES ctor/dtor / CString dtor could
        # reach; the locked afxEmptyString header (-1) makes them dead in
        # these sets, and inline_ok keeps them out of the compared streams
        # (opnew moved to the both-side kit above -- it is REACHED by the
        # fetched-* sets now, so it is recorded there, size arg masked)
        m.add_stub({'name': 'malloc', 'kind': 'code', 'addr': 0x7E9772,
                    'conv': 'cdecl', 'nargs': 1, 'pop': 0,
                    'arg_masks': [None], 'rets': [HEAP_LO + 0xA000],
                    'inline_ok': True})
        m.add_stub({'name': 'opdel', 'kind': 'code', 'addr': 0x7FC984,
                    'conv': 'cdecl', 'nargs': 1, 'pop': 0,
                    'arg_masks': [None], 'action': 'free',
                    'inline_ok': True})
        m.add_stub({'name': 'free', 'kind': 'code', 'addr': 0x7E9689,
                    'conv': 'cdecl', 'nargs': 1, 'pop': 0,
                    'arg_masks': [None], 'action': 'free',
                    'inline_ok': True})
        m.add_stub({'name': 'InterlockedIncrement', 'kind': 'iat',
                    'addr': 0x847138, 'conv': 'stdcall', 'nargs': 1,
                    'pop': 4, 'arg_masks': [None], 'rets': [1],
                    'inline_ok': True})
        m.add_stub({'name': 'InterlockedDecrement', 'kind': 'iat',
                    'addr': 0x847140, 'conv': 'stdcall', 'nargs': 1,
                    'pop': 4, 'arg_masks': [None], 'rets': [1],
                    'inline_ok': True})
        # exe-only CRT IAT kit continuation (c4088c0/c4091b0 kit): the
        # fetched-* sets pass the empty-text gate, but only the sprite
        # assign arm runs (operator=(CString const&) -- STUBBED above,
        # opasg).  The else arm's operator=(char const*) 0x7FCD57 and
        # its AssignCopy length probe lstrlenA (__imp_lstrlenA
        # 0x84713C) are UNREACHED: they need the dup body with a
        # non-sprite object, and a set that reached them would DIFF on
        # per-image empty-literal pointers (exe 0x8C5CF8 vs ours' own
        # singleton) -- a per-image divergence, not a body bug -- so
        # that arm stays deferred.  The lstrlenA slot is UNBOUND in the
        # raw image (a call lands mid-text, junk 0x4a373c, orig-only
        # crash: ours' CRT is static), so the stub is registered
        # defensively inline_ok.
        m.add_stub({'name': 'lstrlenA', 'kind': 'iat',
                    'addr': 0x84713C, 'conv': 'stdcall', 'nargs': 1,
                    'pop': 4, 'inline_ok': True, 'action': 'strlen'})
    return m


# pos (100,200) passes the gate; strRef nonzero; visibleArea 0 over
# m_gameAreas[0] = area; x/y dead until the CGameText path
W = dict(strref=0x1F2F, px=100, py=200, visible=0, x=5, y=7)

SETS = {
    # pos gate: both coordinates -1 -> exit before the strRes ctor
    'no-pos': dict(W, px=-1, py=-1),
    # x == -1 but y != -1: the second compare is reached and passes
    'pos-x-only': dict(W, px=-1),
    # y == -1 with x != -1: the y compare is never reached (jne taken)
    'pos-y-only': dict(W, py=-1),
    # strRef == 0: field_1C = 0 (the only tracked write) and exit
    'no-strref': dict(W, strref=0),
    # visibleArea 1 -> m_gameAreas[1] = 0 != m_pArea: silent exit, no Fetch
    'wrong-area': dict(W, visible=1),
    # full gate chain to the Fetch stub; empty text -> exit before TrimLeft
    'empty-text': dict(W),
    # Fetch's action plants szText (the LOCKED header above): TrimLeft
    # runs (no-op on space-free text), the
    # GetObjectType vcall answers 0 (neither sprite nor trigger) -> pt =
    # m_pos into the CGameText stub, dup option 0 skips the log block, the
    # id swap runs both ways, no SetPositionInView tail (not a trigger)
    'fetched-text': dict(W, got=0, text=b'Spawn point here', tx=-1, ty=-1),
    # got = 0x41 TYPE_TRIGGER: pt = m_posTrapOrigin (333,444) and the
    # SetPositionInView tail (got2 answers the tail's own vcall) with
    # stubbed-ctor m_nLines = 0 -> y + 5*(-3-0) = 429
    'fetched-trigger': dict(W, got=0x41, got2=0x41, text=b'Trapped!',
                            tx=333, ty=444),
    # got = 0x31 TYPE_SPRITE + dup option 1: the log block runs and its
    # sprite check (got2) passes the GetName gate -- the stub's planted
    # CStringData (nRefs=100) carries these name bytes; both sides' real
    # operator=(CString const&) COW-share it into sName (the compared
    # stack lane sees the shared m_pchData)
    'fetched-sprite': dict(W, got=0x31, got2=0x31, text=b'Hello', dup=1,
                           name=b'Moog the yeti'),
}
