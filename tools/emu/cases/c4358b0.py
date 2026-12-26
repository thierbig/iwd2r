"""0x4358B0 CBaldurMessage::OnMapWorldTravelAnnounce(nMsgFrom, pData,
dwSize) -- the world-map travel ANNOUNCE (exe 0x4358B0, ret 0xc; ours
src/CMessage.cpp, evidence docs/evidence/4358B0.md; the request-side
twin 0x435E00 is c435e00.py -- same wire parse and commit tail, plus a
session guard pair, the AUTO_SAVE_NAME setup and the unconditional
SaveGame(1,0,1)).  Wire: resref length byte at pData[3] (clamped to 8
by ours, P4-10), resref bytes at +4 into a pre-zeroed local, world-link
dword at 4+len1, entry-point length byte at 8+len1 plus chars at
9+len1 (clamped to the wire remainder by ours, P4-10), edge word at
9+len1+len2, random-encounter byte at 11+len1+len2, travel-time dword
at 12+len1+len2; dwSize == 16+len1+len2.

Guards (the row's headline divergence, same truth table): the exe
reads two bytes DIRECTLY -- [g_pBaldurChitin+0x1033] at 0x4358ca (test
cl,cl; je 0x435c08) then [.. +0x1032] at 0x4358e2 (je 0x435c08) --
while ours calls CNetwork::GetSessionHosting (cmp al,1; jne 0x689bdc)
then CNetwork::GetSessionOpen (test al,al; je 0x689bdc) on the cNetwork
object embedded at chitin+0x952.  Fixture: both guard bytes are PLANTED
per side from the set (exe's are the ones actually read; ours' copies
are inert), ours' helpers are scripted inline_ok stubs returning
inp['g1']/inp['g2'] (g1 must be exactly 1 for cmp al,1, g2 nonzero for
test al,al); the exe has no calls on the guard path, so the fail sets
run EMPTY call streams on both sides: 'closed' fails guard 1, 'nothost'
fails guard 2, both returning u8 = 0 with no state writes.

The pass path then: exe assigns the AUTO_SAVE_NAME CString (image
literal 0x8e74d4) to game+0x4220 (0x43599d, the m_sSaveGame-class
member) and to the global SAVE_NAME 0x8f3338 (0x4359ac) via two calls
to CString::operator= 0x7fcd07; ours assigns its own AUTO_SAVE_NAME
image literal to pGame+0x41f8 (= game+0x4220 through the drift below,
0x6899d5) and to its own global (0x6899e4).  One recorded
'CString::operator=' stub covers both sites; its this AND source args
are masked (the global site's receiver and the AUTO_SAVE_NAME literal
address differ per side -- only the CALL FACT, two calls in order,
compares).

Save arms are deliberately UNMEASURED (option A, c42aba0-family): the
provider dword at chitin+0x96e is planted = 1 (non-NULL) so the
provider == SERV_PROV_NULL arms (exe [0x85e65c], ours [0xc5e064] --
both image dwords asserted 0) never run on either side.  Those arms are
the only writers of the CInfGame save-flow fields that drift
NON-uniformly (exe game+0x366e/+0x50dc/+0x50d8 vs ours +0x363c/+0x50bc/
+0x50b8 -- Bart-lane CInfGame layout divergence, NOT absorbable by the
uniform GetObjectGame-ret drift) and the only SynchronousUpdate callers
(exe 0x5be900 / ours 0x4070a9 -- unstud, unreached).  Their branch
structure is verified identical line-by-line on both listings (arm1
provider==NULL: dword=1, byte=0, sync flag dance; arm2 provider==NULL
and 3d!=0: dword=1, byte=1, sync=1); the field write VALUES are out of
scope here.  The unconditional SaveGame(1,0,1) IS measured (exe
0x435a1e call 0x5ac430 after the arm2 jne lands 0x435a0c; ours
0x689a3d call 0x4090de after jne lands 0x689a35) as a recorded stub:
this masked (exe game vs ours game+0x28), the 1/0/1 args compare.

Everything after mirrors c435e00 verbatim: game = exe [g_pChitin]
+0x96e check / [g_pBaldurChitin]+0x1c54 inline load vs ours
GetObjectGame (0x40ca2c); worldmap = [baldur]+0x1c9c exe vs ours
+0x1c98 (drift -4, dual plant); game resref/link stores exe
game+0x422c/+0x4234 inline vs ours pGame+0x4204/+0x420c (0x28 struct
drift absorbed by scripting GetObjectGame's ret to game+drift, c42aba0
idiom); ours' CResRef(BYTE*)/operator= run REAL code both sides (exe
operator= 0x78ac50 + copy ctor 0x78a9d0; ours ctor 0x40551a -> 0x6ec9f0
+ operator= 0x409fa2 -> 0x6eca80), wire resrefs UPPERCASE so both
normalize passes are inert.  Random arm: CSound ctor -> Fetch(0x406D)
-> DisplayText -> SetFireForget(1) -> SetChannel(5,0) -> Play(0) ->
~CSound, identical recorded order both sides (exe 0x435b17-0x435c07 vs
ours 0x689b17-0x689bd3); the exe pre-stores its sound-manager global
[0x8c1758] into the CSound receiver slot (stack, invisible) and reads
lMarker from image [0x84c960] == 0xffffffff (pefile-verified) while
ours folds -1; SPEC_MSG_HEADER_LENGTH exe image [0x85e670] == 3
(pefile-verified, loaded at 0x4358f7) vs ours folded literal 3.
SelectEngine is the c4313e0/c435040 fake-vtable vcall: `call
[vtbl+slot]` with the slot drifting +0x2c exe (0x435b14) vs +0x24 ours
(0x689b07) under one stub name.  MoveToArea: the exe passes (&CResRef&,
&CString&, edge, random, travel) -- 0x435ad1-0x435af2 -- while ours
passes (&CString&, &CResRef&, ...) -- 0x689acf-0x689ae8; the frame
args are masked and edge/random/travel compare.

Stub plan -- identical stub NAME per side so the recorded call streams
compare; CString dance ops are inline_ok per the c43ba0/c42aba0
precedent (the parked mfc_list CList rewrite is out of scope, and ours
destroys sName before ~CSound vs the exe after -- inert either way).
  ours-only mechanical stubs, inline_ok: CBaldurChitin::GetObjectGame,
  CNetwork::GetSessionHosting/GetSessionOpen (exe reads its guard
  bytes inline), memcpy kind='iat' action 'copy' (the exe does the
  equivalent inline rep movs over its pre-zeroed local -- c435040
  idiom; machine.py maps the PE without resolving imports so the
  un-stubbed `jmp [slot]` would execute data).
  Recorded: CString::operator= (2 calls, all args masked),
  CInfGame::SaveGame (1/0/1), MoveToArea (5 stack args, ABI swap
  masked), StopWorldMap(0), SelectEngine via the fake vtable,
  Fetch(0x406D, &STR_RES) (receiver = the embedded tlk table --
  chitin+0x1cac exe vs +0x1ca8 ours -- masked; the 0x406D recid
  compares), DisplayText(sName, strRes, -1, 0) (receiver = the same
  planted world engine both sides; the -1 marker compares), CSound
  ctor + dtor + SetFireForget(1) + SetChannel(5,0) + Play(0)
  (receivers are stack temps, masked; the sound args compare).

Plants (c436d40/c435e00 pattern): g_pChitin AND g_pBaldurChitin -> one
chitin blob 0x2000 (spans the guard bytes 0x1032/0x1033, provider
0x96e, 0x1c54/0x1c88/0x1c9c+0x1c98/0x1cac/0x3c4; pActiveEngine
asserted shared at 0x3c4 via ours' live PDB); game blob 0x5000 spans
the resref/link stores; world blob 0x200 (SelectEngine arg /
DisplayText receiver); worldmap blob 0x200 (MoveToArea/StopWorldMap
receiver); pae blob 0x100 holding fake_vt (0x100, 0xdeadbeef fill) at
+0.  Ours' layout offsets are read live (layout.our_offsets /
nested_offset, never literal) and pinned: m_pEngineWorldMap 0x1c98,
m_cTlkTable 0x1ca8, m_pEngineWorld 0x1c88, m_pObjectGame 0x1c54,
pActiveEngine 0x3c4, m_gameSave.m_cResCurrentWorldArea 0x4204,
m_nCurrentWorldLink 0x420c, cNetwork.m_nServiceProvider 0x96e.  The 3d
field chitin+0x91c (read only inside the never-entered save arms) has
no ours PDB name and is planted blob-zero on both sides.

Expected verdict EQUAL(state) on every set: 'closed'/'nothost' ->
u8 = 0, empty stream, no writes; the four pass sets -> u8 = 1, the two
game-blob stores (8 upcased resref bytes at game+0x422c, link dword at
game+0x4234 -- same bytes/granularity/order both sides), and the call
stream [CString::operator= x2, CInfGame::SaveGame, MoveToArea,
StopWorldMap, SelectEngine] (+ the seven-call sound block on the
'random' set).
"""

import struct
from pathlib import Path

EXE_G_CHITIN = 0x8CF6D8          # g_pChitin (provider/save-arm loads)
EXE_G_BALDUR = 0x8CF6DC          # g_pBaldurChitin (guard + commit loads)
EXE_G_HOST = 0x1033              # exe guard byte 1 (session hosting)
EXE_G_OPEN = 0x1032              # exe guard byte 2 (session open)
EXE_CH_PROV = 0x96E              # m_nServiceProvider (shared; ours via
                                 # nested cNetwork at 0x952 + 0x1c)
EXE_CH_GAME = 0x1C54             # CBaldurChitin::m_pObjectGame (shared)
EXE_CH_WORLD = 0x1C88            # CBaldurChitin::m_pEngineWorld (shared)
EXE_CH_WORLDMAP = 0x1C9C         # m_pEngineWorldMap (ours 0x1c98, drift -4)
EXE_CH_TLK = 0x1CAC              # m_cTlkTable embedded (ours 0x1ca8, masked)
EXE_CH_PAE = 0x3C4               # CChitin::pActiveEngine (shared)
EXE_GAME_RESREF = 0x422C         # m_gameSave.m_cResCurrentWorldArea
EXE_GAME_LINK = 0x4234           # m_gameSave.m_nCurrentWorldLink
EXE_SPNULL = 0x85E65C            # SERV_PROV_NULL image dword == 0
EXE_HDRLEN = 0x85E670            # SPEC_MSG_HEADER_LENGTH image dword == 3
EXE_LMARKER = 0x84C960           # lMarker image dword == 0xffffffff
EXE_SAVE = 0x5AC430              # CInfGame::SaveGame
EXE_ASSIGN = 0x7FCD07            # CString::operator= (both assign sites)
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
    'name': 'CBaldurMessage::OnMapWorldTravelAnnounce',
    'short': 'announce twin: guards, AUTO_SAVE_NAME assigns, '
             'SaveGame(1,0,1), resref/link store, MoveToArea + '
             'StopWorldMap + SelectEngine, sound on random',
    'exe': 0x4358B0,
    'ours': ('map', '?OnMapWorldTravelAnnounce@CBaldurMessage@@QAEEHPAEI@Z'),
    'convention': 'thiscall',
    'this_class': 'CBaldurMessage',
    'this_size': 0x10,           # never dereferenced by either side
    'members': (),
    'field_mapped': False,
    'returns': 'u8',             # mov al,1 pass / xor al,al guard fail
    'extra': {
        'chitin_orig': EXE_G_CHITIN,
        'chitin_ours': ('map', '?g_pChitin@@3PAVCChitin@@A'),
        'chitinb_orig': EXE_G_BALDUR,
        'chitinb_ours': ('map', '?g_pBaldurChitin@@3PAVCBaldurChitin@@A'),
        'save_orig': EXE_SAVE,
        'save_ours': ('map', '?SaveGame@CInfGame@@QAEHEEE@Z'),
        'assign_orig': EXE_ASSIGN,
        'assign_ours': ('map', '??4CString@@QAEAAV0@ABV0@@Z'),
        'g1_ours': ('map', '?GetSessionHosting@CNetwork@@QAEEXZ'),
        'g2_ours': ('map', '?GetSessionOpen@CNetwork@@QAEEXZ'),
        'spnull_orig': EXE_SPNULL,
        'spnull_ours': ('map', '?SERV_PROV_NULL@CNetwork@@2HB'),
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
        # bare-symbol import form resolves to ours' IAT slot (c434d80);
        # memset is needed even though ours' 4358B0 body zeroes inline
        # (movlpd): the REAL CResRef ctor 0x6ec9f0 memsets the 8-byte
        # buffer remainder through the IAT when it hits a NUL before
        # 8 chars (0x6ed002 branch), same as c435e00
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
    'closed':     dict(W, g1=0, g2=1),         # guard 1 fails: empty, u8=0
    'nothost':    dict(W, g1=1, g2=0),         # guard 2 fails: empty, u8=0
    'normal':     dict(W, g1=1, g2=1),         # commit, no encounter sound
    'random':     dict(W, g1=1, g2=1, rnd=1),  # + the seven-call sound block
    'len1-eq8':   dict(W, g1=1, g2=1, res=b'AR3000XY', link=0x11,
                       entry=b'10', edge=0x7F, travel=90, nmsg=3),
    'len1-short': dict(W, g1=1, g2=1, res=b'AR1', link=0x55, entry=b'',
                       edge=0x100, travel=1, nmsg=0),     # len2 = 0
}


def build(side, inp, pe, addrs, ctx):
    from machine import BLK_LO, BLK_PTR, Machine, blk_alloc
    BLK_PTR[0] = BLK_LO                    # same block addresses both sides
    pack = struct.pack

    # deterministic blobs, identical addresses both sides
    this = blk_alloc(CASE['this_size'])
    chitin = blk_alloc(0x2000)   # guards 0x1032/0x1033, prov 0x96e,
                                 # 0x1c54/0x1c88/0x1c9c/0x1ca8/0x3c4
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
        off = pe.foff(EXE_SPNULL - pe.image_base)
        assert struct.unpack_from('<I', pe.data, off)[0] == 0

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
        prov_off = layout.nested_offset(
            pdb, 'CBaldurChitin', ('cNetwork', 'm_nServiceProvider'))
        assert prov_off == EXE_CH_PROV                 # exe reads 0x96e too
        resref_off = layout.nested_offset(
            pdb, 'CInfGame', ('m_gameSave', 'm_cResCurrentWorldArea'))
        link_off = layout.nested_offset(
            pdb, 'CInfGame', ('m_gameSave', 'm_nCurrentWorldLink'))
        assert resref_off == 0x422C and link_off == resref_off + 8
        worldmap_off = bc['m_pEngineWorldMap'][0]
        drift = EXE_GAME_RESREF - resref_off        # 0x28 struct drift

    # plants
    m.uc.mem_write(addrs['chitin_' + side], pack('<I', chitin))
    m.uc.mem_write(addrs['chitinb_' + side], pack('<I', chitin))
    m.uc.mem_write(chitin + EXE_G_OPEN, bytes([inp['g2']]))
    m.uc.mem_write(chitin + EXE_G_HOST, bytes([inp['g1']]))
    m.uc.mem_write(chitin + EXE_CH_PROV, pack('<I', 1))   # != SERV_PROV_NULL
    m.uc.mem_write(chitin + EXE_CH_GAME, pack('<I', game))
    m.uc.mem_write(chitin + EXE_CH_WORLD, pack('<I', world))
    m.uc.mem_write(chitin + EXE_CH_WORLDMAP, pack('<I', worldmap))
    if side == 'ours':
        m.uc.mem_write(chitin + worldmap_off, pack('<I', worldmap))
    m.uc.mem_write(chitin + EXE_CH_PAE, pack('<I', pae))
    m.uc.mem_write(pae, pack('<I', fake_vt))
    m.uc.mem_write(fake_vt, pack('<I', 0xDEADBEEF) * 0x40)
    # the provider arms never run on either side; the NULL sentinel they
    # compare against must really be zero in both mapped images
    assert struct.unpack('<I', m.uc.mem_read(addrs['spnull_' + side],
                                             4))[0] == 0

    def stub(name, addr, conv, nargs, pop, **kw):
        d = {'name': name, 'kind': 'code', 'addr': addr, 'conv': conv,
             'nargs': nargs, 'pop': pop}
        d.update(kw)
        m.add_stub(d)

    if side == 'ours':
        # ours-only mechanical calls -- the exe runs these INLINE (game
        # load via [baldur]+0x1c54, rep movs/movsb over its pre-zeroed
        # local, guard bytes at +0x1033/+0x1032) while ours calls the
        # real GetObjectGame (0x40ca2c), memcpy (0xbc4245) and the two
        # CNetwork helpers on the embedded cNetwork at chitin+0x952.
        # The scripted OGG ret absorbs ours' CInfGame struct drift so
        # both sides' stores land on the same game-blob addresses
        # (c42aba0 idiom); the memcpy iat stub is the c435040 idiom
        # (machine.py maps the PE without resolving imports -- an
        # un-stubbed `jmp [slot]` executes data; 'copy' reproduces the
        # real bytes).  Guard returns: g1 must be EXACTLY 1 (cmp al,1),
        # g2 merely nonzero (test al,al).
        stub('CBaldurChitin::GetObjectGame', addrs['getobj_ours'],
             'thiscall', 0, 0, default={'ret': game + drift},
             inline_ok=True)
        stub('CNetwork::GetSessionHosting', addrs['g1_ours'], 'thiscall',
             0, 0, default={'ret': inp['g1']}, inline_ok=True)
        stub('CNetwork::GetSessionOpen', addrs['g2_ours'], 'thiscall',
             0, 0, default={'ret': inp['g2']}, inline_ok=True)
        stub('memcpy', addrs['memcpy_ours'], 'cdecl', 3, 0,
             kind='iat', action='copy', inline_ok=True)
        stub('memset', addrs['memset_ours'], 'cdecl', 3, 0,
             kind='iat', action='fill', inline_ok=True)

    # the CString dance, inline_ok (c43ba0/c42aba0 precedent): the
    # exe's CString_ConstructWithLength/copy/Construct/Destruct
    # helpers and ours' real ctors/Release never enter the call
    # streams, which also hides the dtor-order divergence (ours
    # destroys sName before ~CSound at 0x689bb2/0x689bbd, the exe
    # after) and ours' len2 wire-remainder clamp (P4-10) vs the exe's
    # raw push.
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

    # the AUTO_SAVE_NAME setup, recorded: exe operator= 0x7fcd07 twice
    # (receiver game+0x4220 at 0x43599d then global 0x8f3338 at
    # 0x4359ac, source = image literal 0x8e74d4), ours 0x40adad twice
    # (pGame+0x41f8 = game+0x4220 through the drift at 0x6899d5, then
    # its own global at 0x6899e4, source = its own literal).  One stub
    # name for both sites; this AND source are masked (the global
    # receiver and the AUTO_SAVE_NAME literal differ per side) -- only
    # the two-call fact and its order compare.
    stub('CString::operator=', addrs['assign_' + side], 'thiscall',
         1, 4, arg_masks=[0, 0], default={'ret': 0})
    # the unconditional SaveGame(1,0,1) on the pass path (exe
    # 0x435a1e / ours 0x689a3d); this masked (exe game vs ours
    # game+0x28), the 1/0/1 args compare.  The provider==NULL save
    # arms around it never run (option A -- see docstring).
    stub('CInfGame::SaveGame', addrs['save_' + side], 'thiscall',
         3, 0xc, arg_masks=[0, None, None, None], default={'ret': 0})

    # THE travel observables, recorded.  MoveToArea: 5 stack args; the
    # exe passes (&CResRef&, &CString&, edge, random, travel) --
    # 0x435ad1-0x435af2 -- while ours passes (&CString&, &CResRef&,
    # ...) -- 0x689acf-0x689ae8.  The ABI swap is a mechanism
    # divergence (oracle-blind: both frame args masked) and
    # edge/random/travel compare unmasked (the payload pins).
    stub('CScreenWorldMap::MoveToArea', addrs['moveto_' + side],
         'thiscall', 5, 0x14, arg_masks=[None, 0, 0, None, None, None],
         default={'ret': 0})
    stub('CScreenWorldMap::StopWorldMap', addrs['stopmap_' + side],
         'thiscall', 1, 4, arg_masks=[None, None], default={'ret': 0})
    # THE SelectEngine vcall, recorded through the fake vtable: kind
    # 'iat' writes the hook magic into the planted slot (fake_vt +
    # slot), so `call [edx+slot]` lands on the stub (c435040 idiom).
    # Slots drift (+0x2c exe 0x435b14 vs +0x24 ours 0x689b07) while the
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
