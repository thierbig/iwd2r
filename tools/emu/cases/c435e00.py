"""0x435E00 CBaldurMessage::OnMapWorldTravelRequest(nMsgFrom, pData, dwSize)
-- the world-map travel commit (exe 0x435E00, ret 0xc; ours
src/CMessage.cpp:6671, evidence docs/evidence/435E00.md).  Parses the
message wire and commits the travel: resref length byte at pData[3]
(clamped to 8 by ours, P4-10), resref bytes at +4 into an 8-byte
pre-zeroed local, world-link dword at 4+len1, entry-point length byte at
8+len1 plus chars at 9+len1 (clamped to the wire remainder by ours,
P4-10), edge word at 9+len1+len2, random-encounter byte at 11+len1+len2,
travel-time dword at 12+len1+len2; dwSize == 16+len1+len2.  Then
game->m_gameSave.m_cResCurrentWorldArea = the upcased resref and
m_nCurrentWorldLink = the link, MoveToArea + StopWorldMap(0) on the
world-map screen, SelectEngine(m_pEngineWorld) through the active
engine's vtable, and on a random encounter plays the STR_RES 0x406D
sound through the world engine.  NO session or role guard on either
side (unlike the announce handler) -- the exe performs none
(0x435e00-0x43604d is one path) and ours matches; every set returns
u8 = 1.

Shape, verified instruction-by-instruction on both listings
(/tmp/t97n/435e00.asm, /tmp/t97n/ours435e00.asm + ours435e00_tail.asm):
guards NONE; game = exe [g_pBaldurChitin]+0x1c54 inline vs ours
GetObjectGame (0x40ca2c, ILT to real); worldmap = [baldur]+0x1c9c exe vs
ours +0x1c98 (drift -4, dual plant); game resref/link stores exe
game+0x422c/+0x4234 inline vs ours pGame+0x4204/+0x420c (0x28 struct
drift absorbed by scripting GetObjectGame's ret to game+drift, c42aba0
idiom); ours' CResRef(BYTE*)/operator= run REAL code both sides (exe
operator= 0x78ac50 + copy ctor 0x78a9d0; ours ctor 0x40551a ->
0x6ec9f0/0x6ecb30 + uppercase 0x6ecfe0 + operator= 0x6eca80 -- all
leaf/real, dword-granularity writes matching the exe's), so there are NO
CResRef stubs and the wire resrefs are UPPERCASE so ours' in-place
uppercase pass is inert.  Random arm: CSound ctor -> Fetch(0x406D) ->
DisplayText -> SetFireForget(1) -> SetChannel(5,0) -> Play(0) -> ~CSound,
identical recorded order both sides (exe 0x435f65-0x436006 vs ours
0x689e4a-0x689ed3); the exe reads its sound-manager global [0x8c1758]
into the CSound receiver slot pre-ctor (stack, invisible) and its
lMarker from image [0x84c960] == 0xffffffff (pefile-verified) while
ours pushes the folded -1; SPEC_MSG_HEADER_LENGTH exe image [0x85e670]
== 3 (pefile-verified) vs ours folded literal 3.  SelectEngine is the
c4313e0/c435040 fake-vtable vcall: `call [vtbl+slot]` with the slot
drifting +0x2c exe (0x435f40) vs +0x24 ours (0x689e1d) under one stub
name.

Stub plan -- identical stub NAME per side so the recorded call streams
compare; CString ops are inline_ok per the c43ba0/c42aba0 precedent (the
parked mfc_list CList rewrite is out of scope, and ours dtors sName
before ~CSound vs exe after -- inert either way):
  ours-only mechanical stubs, inline_ok: CBaldurChitin::GetObjectGame
  (exe reads game inline) and memcpy/memset kind='iat' with the
  'copy'/'fill' actions (c435040 idiom: machine.py maps the PE without
  resolving imports, so ours' import thunks on the resref path -- memcpy
  0xbc4245 for the wire resref copy -- would otherwise jump to the raw
  slot RVA; the exe does the equivalent inline rep movs over its
  pre-zeroed local, mechanism divergence, and 'copy' reproduces the real
  bytes onto the stack buffer).
  Recorded: MoveToArea (5 stack args; the exe passes
  (&CResRef&, &CString&, edge, random, travel) -- 0x435f17-0x435f1e --
  while ours passes (&CString&, &CResRef&, ...) -- 0x689de9-0x689dfe;
  the frame-pointer args are masked and edge/random/travel compare),
  StopWorldMap(0), SelectEngine via the fake vtable (kind 'iat' writes
  the hook magic into the planted slot), Fetch(0x406D, &STR_RES)
  (receiver = the embedded tlk table -- chitin+0x1cac exe vs +0x1ca8
  ours -- masked; the 0x406D recid compares), DisplayText(sName,
  strRes, -1, 0) (receiver = the same planted world engine both sides;
  the frame args are masked and the -1 marker compares), CSound ctor +
  dtor + SetFireForget(1) + SetChannel(5,0) + Play(0) (receivers are
  stack temps, masked; the sound args compare).

Plants (c436d40 pattern): g_pChitin AND g_pBaldurChitin -> one chitin
blob 0x2000 (spans 0x1c54/0x1c88/0x1c9c+0x1c98/0x1cac/0x3c4; pActiveEngine
asserted shared at 0x3c4 via ours' live PDB); game blob 0x5000 spans the
resref/link stores; world blob 0x200 (the SelectEngine arg / DisplayText
receiver); worldmap blob 0x200 (the MoveToArea/StopWorldMap receiver);
pae blob 0x100 holding fake_vt (0x100, 0xdeadbeef fill) at +0.  Ours'
layout offsets are read live (layout.our_offsets / nested_offset, never
literal) and pinned: m_pEngineWorldMap 0x1c98, m_cTlkTable 0x1ca8,
m_pEngineWorld 0x1c88, m_pObjectGame 0x1c54, pActiveEngine 0x3c4,
m_gameSave.m_cResCurrentWorldArea 0x4204, m_nCurrentWorldLink 0x420c.

Expected verdict EQUAL(state) on every set: the state deltas are
the two game-blob stores (8 upcased resref bytes at game+0x422c, link
dword at game+0x4234 -- same bytes/granularity/order both sides), the
call streams reduce to [MoveToArea, StopWorldMap, SelectEngine] (+ the
seven-call sound block on the random set), and the u8 return is 1.
"""

import struct
from pathlib import Path

EXE_G_CHITIN = 0x8CF6D8          # g_pChitin
EXE_G_BALDUR = 0x8CF6DC          # g_pBaldurChitin
EXE_CH_GAME = 0x1C54             # CBaldurChitin::m_pObjectGame (shared)
EXE_CH_WORLD = 0x1C88            # CBaldurChitin::m_pEngineWorld (shared)
EXE_CH_WORLDMAP = 0x1C9C         # m_pEngineWorldMap (ours 0x1c98, drift -4)
EXE_CH_TLK = 0x1CAC              # m_cTlkTable embedded (ours 0x1ca8, masked)
EXE_CH_PAE = 0x3C4               # CChitin::pActiveEngine (shared)
EXE_GAME_RESREF = 0x422C         # m_gameSave.m_cResCurrentWorldArea
EXE_GAME_LINK = 0x4234           # m_gameSave.m_nCurrentWorldLink
EXE_HDRLEN = 0x85E670            # SPEC_MSG_HEADER_LENGTH image dword == 3
EXE_LMARKER = 0x84C960           # lMarker image dword == 0xffffffff
EXE_MOVE = 0x69D0F0              # CScreenWorldMap::MoveToArea
EXE_STOP = 0x69C9E0              # CScreenWorldMap::StopWorldMap
EXE_FETCH = 0x7941D0             # CTlkTable::Fetch
EXE_DTEXT = 0x692460             # CScreenWorld::DisplayText
EXE_SNDCTOR = 0x7A8BB0           # CSound::CSound
EXE_SNDDTOR = 0x7A8E20           # CSound::~CSound
EXE_SFF = 0x7A8F60               # CSound::SetFireForget
EXE_SCH = 0x7AA4B0               # CSound::SetChannel
EXE_PLAY = 0x7A9B10              # CSound::Play
EXE_CWLEN = 0x7FA7F5             # CString::CString(const char*, int) inline
EXE_CCC = 0x7FC98F               # CString::CString(const CString&) inline
EXE_CDEF = 0x7FCC88              # CString::CString(const char*) inline
EXE_CTD = 0x7FCC1A               # CString dtor (Destruct) inline
EXE_SELENG_SLOT = 0x2C           # SelectEngine vtable slot (ours 0x24)

CASE = {
    'name': 'CBaldurMessage::OnMapWorldTravelRequest',
    'short': 'world-map travel commit: parse resref/link/entry/edge/'
             'random/travel wire, store game resref + world link, '
             'MoveToArea + StopWorldMap + SelectEngine, sound on random',
    'exe': 0x435E00,
    'ours': ('map', '?OnMapWorldTravelRequest@CBaldurMessage@@QAEEHPAEI@Z'),
    'convention': 'thiscall',
    'this_class': 'CBaldurMessage',
    'this_size': 0x10,           # never dereferenced by either side
    'members': (),
    'field_mapped': False,
    'returns': 'u8',             # mov al,1 on both (single path, no guards)
    'extra': {
        'chitin_orig': EXE_G_CHITIN,
        'chitin_ours': ('map', '?g_pChitin@@3PAVCChitin@@A'),
        'chitinb_orig': EXE_G_BALDUR,
        'chitinb_ours': ('map', '?g_pBaldurChitin@@3PAVCBaldurChitin@@A'),
        'moveto_orig': EXE_MOVE,
        'moveto_ours': ('map',
                        '?MoveToArea@CScreenWorldMap@@QAEXVCString@@'
                        'ABVCResRef@@IHI@Z'),
        'stopmap_orig': EXE_STOP,
        'stopmap_ours': ('map', '?StopWorldMap@CScreenWorldMap@@QAEXE@Z'),
        'fetch_orig': EXE_FETCH,
        'fetch_ours': ('map', '?Fetch@CTlkTable@@QAEEIAAUSTR_RES@@@Z'),
        'dtext_orig': EXE_DTEXT,
        'dtext_ours': ('map',
                       '?DisplayText@CScreenWorld@@QAEPAU__POSITION@@'
                       'ABVCString@@0HE@Z'),
        'sndctor_orig': EXE_SNDCTOR,
        'sndctor_ours': ('map', '??0CSound@@QAE@XZ'),
        'snddtor_orig': EXE_SNDDTOR,
        'snddtor_ours': ('map', '??1CSound@@UAE@XZ'),
        'sff_orig': EXE_SFF,
        'sff_ours': ('map', '?SetFireForget@CSound@@QAEHH@Z'),
        'sch_orig': EXE_SCH,
        'sch_ours': ('map', '?SetChannel@CSound@@QAEHHI@Z'),
        'play_orig': EXE_PLAY,
        'play_ours': ('map', '?Play@CSound@@QAEHH@Z'),
        'cwlen_orig': EXE_CWLEN,
        'cwlen_ours': ('map', '??0CString@@QAE@PBDH@Z'),
        'ccc_orig': EXE_CCC,
        'ccc_ours': ('map', '??0CString@@QAE@ABV0@@Z'),
        'cdef_orig': EXE_CDEF,
        'cdef_ours': ('map', '??0CString@@QAE@XZ'),
        'ctd_orig': EXE_CTD,
        'ctd_ours': ('map', '?Release@CString@@AAEXXZ'),
        # ours-only mechanical calls (exe does these inline; see stub plan)
        'getobj_ours': ('map',
                        '?GetObjectGame@CBaldurChitin@@QAEPAVCInfGame@@XZ'),
        # bare-symbol import form resolves to ours' IAT slot (c434d80)
        'memcpy_ours': ('import', 'memcpy'),
        'memset_ours': ('import', 'memset'),
    },
}


def mkwire(resref, link, entry, edge, rnd, travel):
    # [0..3) header (unread by either side), [3] = len1, resref, link
    # dword, [8+len1] = len2, entry chars, edge word, random byte,
    # travel dword -- dwSize = 16+len1+len(entry).  Resrefs UPPERCASE:
    # ours' CResRef ctor normalizes in place (0x6ecfe0) like the exe's
    # operator= (0x78ac50), so uppercase data keeps both passes inert.
    return (bytes([0x1D, 0, 0, len(resref)]) + resref
            + struct.pack('<I', link) + bytes([len(entry)]) + entry
            + struct.pack('<H', edge) + bytes([rnd])
            + struct.pack('<I', travel))


W = dict(res=b'AR1000', link=0x2A, entry=b'1001', edge=0x22B, rnd=0,
         travel=180, nmsg=2)
SETS = {
    'normal':     dict(W),                     # commit, no encounter sound
    'random':     dict(W, rnd=1),              # + the seven-call sound block
    'len1-eq8':   dict(W, res=b'AR3000XY', link=0x11, entry=b'10',
                       edge=0x7F, travel=90, nmsg=3),   # clamp arm inactive
    'len1-short': dict(W, res=b'AR1', link=0x55, entry=b'', edge=0x100,
                       travel=1, nmsg=0),               # len2 = 0
}


def build(side, inp, pe, addrs, ctx):
    from machine import BLK_LO, BLK_PTR, Machine, blk_alloc
    BLK_PTR[0] = BLK_LO                    # same block addresses both sides
    pack = struct.pack

    # deterministic blobs, identical addresses both sides
    this = blk_alloc(CASE['this_size'])
    chitin = blk_alloc(0x2000)   # spans 0x1c54/0x1c88/0x1c9c/0x1ca8/0x3c4
    game = blk_alloc(0x5000)     # spans the resref/link stores
    world = blk_alloc(0x200)     # SelectEngine arg / DisplayText receiver
    worldmap = blk_alloc(0x200)  # MoveToArea / StopWorldMap receiver
    pae = blk_alloc(0x100)       # active engine, vtable ptr at +0
    fake_vt = blk_alloc(0x100)
    b_nmsg = blk_alloc(4)
    b_dws = blk_alloc(4)
    wire = mkwire(inp['res'], inp['link'], inp['entry'], inp['edge'],
                  inp['rnd'], inp['travel'])
    b_wire = blk_alloc(len(wire))
    m = Machine(side, pe, addrs[side], 'thiscall', this, CASE['this_size'],
                [('nMsgFrom', b_nmsg, 4, 'val'),
                 ('pData', b_wire, len(wire), 'ref'),
                 ('dwSize', b_dws, 4, 'val')])
    m.uc.mem_write(b_wire, wire)
    m.set_arg('nMsgFrom', 0, pack('<I', inp['nmsg']))
    m.set_arg('dwSize', 0, pack('<I', 16 + len(inp['res'])
                                + len(inp['entry'])))

    # exe image literals the function itself loads (pefile-verified); on
    # ours both fold to immediates, so only the orig side reads them
    if side == 'orig':
        # .data image dwords the exe loads at runtime, case-time paranoia
        off = pe.foff(EXE_HDRLEN - pe.image_base)
        assert struct.unpack_from('<I', pe.data, off)[0] == 3
        off = pe.foff(EXE_LMARKER - pe.image_base)
        assert struct.unpack_from('<I', pe.data, off)[0] == 0xFFFFFFFF

    # ours-side offsets, all read live (never literal)
    worldmap_off = EXE_CH_WORLDMAP
    drift = 0
    if side == 'ours':
        import layout
        pdb = Path(pe.path).with_suffix('.pdb')
        bc = layout.our_offsets(pdb, 'CBaldurChitin')
        assert bc['m_pEngineWorldMap'][0] == 0x1C9C    # = exe (field_1C90 filler, f010d1752)
        assert bc['m_cTlkTable'][0] == 0x1CAC          # = exe
        assert bc['m_pEngineWorld'][0] == EXE_CH_WORLD
        assert bc['m_pObjectGame'][0] == EXE_CH_GAME
        cc = layout.our_offsets(pdb, 'CChitin')
        assert cc['pActiveEngine'][0] == EXE_CH_PAE
        worldmap_off = bc['m_pEngineWorldMap'][0]
        resref_off = layout.nested_offset(
            pdb, 'CInfGame', ('m_gameSave', 'm_cResCurrentWorldArea'))
        link_off = layout.nested_offset(
            pdb, 'CInfGame', ('m_gameSave', 'm_nCurrentWorldLink'))
        assert resref_off == 0x422C and link_off == resref_off + 8
        drift = EXE_GAME_RESREF - resref_off        # 0x28 struct drift

    # plants
    m.uc.mem_write(addrs['chitin_' + side], pack('<I', chitin))
    m.uc.mem_write(addrs['chitinb_' + side], pack('<I', chitin))
    m.uc.mem_write(chitin + EXE_CH_GAME, pack('<I', game))
    m.uc.mem_write(chitin + EXE_CH_WORLD, pack('<I', world))
    m.uc.mem_write(chitin + EXE_CH_WORLDMAP, pack('<I', worldmap))
    if side == 'ours':
        m.uc.mem_write(chitin + worldmap_off, pack('<I', worldmap))
    m.uc.mem_write(chitin + EXE_CH_PAE, pack('<I', pae))
    m.uc.mem_write(pae, pack('<I', fake_vt))
    m.uc.mem_write(fake_vt, pack('<I', 0xDEADBEEF) * 0x40)

    def stub(name, addr, conv, nargs, pop, **kw):
        d = {'name': name, 'kind': 'code', 'addr': addr, 'conv': conv,
             'nargs': nargs, 'pop': pop}
        d.update(kw)
        m.add_stub(d)

    if side == 'ours':
        # ours-only mechanical calls -- the exe runs these INLINE (game
        # load at 0x435eab via [baldur]+0x1c54, rep movs/movsb at
        # 0x435e59/0x435e60 over its pre-zeroed local) while ours calls
        # the real GetObjectGame (0x40ca2c) and memcpy (0xbc4245).  The
        # scripted OGG ret absorbs ours' CInfGame struct drift so both
        # sides' stores land on the same game-blob addresses (c42aba0
        # idiom); the memcpy iat stub is the c435040 idiom (machine.py
        # maps the PE without resolving imports -- an un-stubbed
        # `jmp [slot]` executes data; 'copy' reproduces the real bytes).
        stub('CBaldurChitin::GetObjectGame', addrs['getobj_ours'],
             'thiscall', 0, 0, default={'ret': game + drift},
             inline_ok=True)
        stub('memcpy', addrs['memcpy_ours'], 'cdecl', 3, 0,
             kind='iat', action='copy', inline_ok=True)
        stub('memset', addrs['memset_ours'], 'cdecl', 3, 0,
             kind='iat', action='fill', inline_ok=True)

    # the CString dance, inline_ok (c43ba0/c42aba0 precedent): the
    # exe's CString_ConstructWithLength/copy/Construct/Destruct
    # helpers and ours' real ctors/Release never enter the call
    # streams, which also hides the dtor-order divergence (ours
    # destroys sName before ~CSound at 0x689ec8/0x689ed3, the exe
    # after at 0x436006/0x436017) and ours' len2 wire-remainder
    # clamp (P4-10) vs the exe's raw push.
    stub('CString::CString(LPCTSTR,int)', addrs['cwlen_' + side],
         'thiscall', 2, 8, arg_masks=[0, 0, 0], action='assign_ecx',
         deref=False, inline_ok=True)
    stub('CString::CString(const CString&)', addrs['ccc_' + side],
         'thiscall', 1, 4, arg_masks=[0, 0], action='assign_ecx',
         deref=True, inline_ok=True)
    # per-side arity, PLAIN (c43d590/c4297c0 precedent): the exe's
    # Construct stores the ""-literal tombstone 0x8c5cf8 through the
    # stack temp (a stack write, dropped by keep()) and ours' 0-arg
    # ctor leaves the blob-zeroed temp -- nothing reads either value
    # (DisplayText's sText slot is masked, the dtor doesn't deref), so
    # assign_ecx (which indexes stack_args[0]) is wrong on ours' 0-arg
    # shape and unnecessary on the exe's
    stub('CString::CString()', addrs['cdef_' + side], 'thiscall',
         1 if side == 'orig' else 0, 4 if side == 'orig' else 0,
         arg_masks=[0, 0] if side == 'orig' else [0],
         default={'ret': 0}, inline_ok=True)
    stub('CString::~CString', addrs['ctd_' + side], 'thiscall',
         0, 0, arg_masks=[0], default={'ret': 0}, inline_ok=True)

    # THE travel observables, recorded.  MoveToArea: 5 stack args; the
    # exe passes (&CResRef&, &CString&, edge, random, travel) --
    # 0x435f17 lea eax,[esp+0x38] / push / 0x435f1e call 0x69d0f0 --
    # while ours passes (&CString&, &CResRef&, ...) -- 0x689de9
    # receiver=esp copy-ctor slot / 0x689df3 / 0x689dfe.  The ABI swap
    # is a mechanism divergence (oracle-blind: both frame args masked)
    # and edge/random/travel compare unmasked (the payload pins).
    stub('CScreenWorldMap::MoveToArea', addrs['moveto_' + side],
         'thiscall', 5, 0x14, arg_masks=[None, 0, 0, None, None, None],
         default={'ret': 0})
    stub('CScreenWorldMap::StopWorldMap', addrs['stopmap_' + side],
         'thiscall', 1, 4, arg_masks=[None, None], default={'ret': 0})
    # THE SelectEngine vcall, recorded through the fake vtable: kind
    # 'iat' writes the hook magic into the planted slot (fake_vt +
    # slot), so `call [edx+slot]` lands on the stub (c435040 idiom).
    # Slots drift (+0x2c exe 0x435f40 vs +0x24 ours 0x689e1d) while the
    # NAME matches for calls_eq; receiver = the planted pae blob and
    # the arg = the planted world blob, the same addresses both sides.
    slot = EXE_SELENG_SLOT  # #248: ours dispatches on the exe's slot now
    m.add_stub({'name': 'CActiveEngine::SelectEngine', 'kind': 'iat',
                'addr': fake_vt + slot, 'conv': 'thiscall', 'nargs': 1,
                'pop': 4, 'default': {'ret': 0}})
    # THE random-encounter observables, recorded.  Fetch: receiver =
    # the embedded tlk table (chitin+0x1cac exe vs +0x1ca8 ours,
    # masked), the 0x406D recid compares, &STR_RES is a frame temp
    # (masked).  DisplayText: receiver = the same planted world engine
    # both sides; sName/strRes are frame temps (masked); the -1 marker
    # compares (exe loads lMarker == 0xffffffff from image, ours folds
    # -1).  CSound family: receivers are stack temps (masked); the
    # (1)/(5,0)/(0) args compare.  Bodies out of scope both sides.
    stub('CTlkTable::Fetch', addrs['fetch_' + side], 'thiscall', 2, 8,
         arg_masks=[0, None, 0], default={'ret': 0})
    stub('CScreenWorld::DisplayText', addrs['dtext_' + side],
         'thiscall', 4, 0x10, arg_masks=[None, 0, 0, None, None],
         default={'ret': 0})
    stub('CSound::CSound', addrs['sndctor_' + side], 'thiscall', 0, 0,
         arg_masks=[0], default={'ret': 0})
    stub('CSound::~CSound', addrs['snddtor_' + side], 'thiscall', 0, 0,
         arg_masks=[0], default={'ret': 0})
    stub('CSound::SetFireForget', addrs['sff_' + side], 'thiscall', 1, 4,
         arg_masks=[0, None], default={'ret': 0})
    stub('CSound::SetChannel', addrs['sch_' + side], 'thiscall', 2, 8,
         arg_masks=[0, None, None], default={'ret': 0})
    stub('CSound::Play', addrs['play_' + side], 'thiscall', 1, 4,
         arg_masks=[0, None], default={'ret': 0})
    return m
