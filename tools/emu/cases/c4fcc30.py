# 0x4FCC30 CMessageDisplayTextRefSend::Run (exe) vs
# ?Run@CMessageDisplayTextRefSend@@UAEXXZ (ours).
#
# Void thiscall, no stack args, this_size 0x24.  Same body as the Ref::Run
# variant (0x4FC740, c4fc740.py): resolves the display name for a
# display-text-ref message and fires the world DisplayText:
#   - m_name in [-7, -1)  -> character path: GetCharacterSlot(-2 - m_name),
#     GetShare retry loop (SHARED/DENIED retry, SUCCESS keeps), GetName ->
#     operator=.
#   - otherwise (TLK ref or -1) -> CTlkTable::Fetch(m_name, strResName),
#     operator=.
#   Always Fetch(m_text, strResText); target GetShare retry loop on
#   m_targetId; on SUCCESS: if cSound.GetRes() != NULL { if !m_nLooping
#   SetFireForget(TRUE); SetChannel(14, pSprite->GetArea());
#   Play(pSprite->GetPos().x, pSprite->GetPos().y, 0, FALSE) -- GetPos
#   vcall'd twice (FIXME) } then ReleaseShare(m_targetId); finally
#   chitin->m_pEngineWorld->DisplayText(...).
#
# Both sides call the same helper set call-for-call (exe 0x4fcc6a/0x4fcc90
# CSound ctor 0x7a8bb0 x2, 0x4fcca6 CString(LPCTSTR) 0x7fcc88, name branch
# thresholds cmp eax,-7 @0x4fccae / cmp eax,-2 @0x4fccbf, 0x4fccdc
# GetCharacterSlot 0x5bd650 (-2 - m_name via sub edx,eax @0x4fccd9),
# 0x4fcd05/0x4fcdbd GetShare 0x599a50 (receivers lea ecx,[eax+0x372c]
# @0x4fccfd/@0x4fcdb7; status cmps al,[0x851870]/[0x851871]/[0x85186c]
# @0x4fcd0a-1a), 0x4fcd26 GetName 0x71f760, 0x4fcd30/0x4fcd78 operator=
# 0x7fcd07, 0x4fcd52/0x4fce4f ReleaseShare 0x599e70, 0x4fcd6a/0x4fcd92
# Fetch 0x7941d0 (receivers +0x1cac), 0x4fcdf0 SetFireForget 0x7a8f60,
# 0x4fce03 SetChannel 0x7aa4b0, 0x4fce12/0x4fce1f GetPos vcalls [x+0x1C],
# 0x4fce29 Play 0x7a9db0, 0x4fce7c DisplayText 0x692290, dtors 0x7fcc1a x3
# + 0x7a8e20 x2 @0x4fce8d-0x4fcec6, final CString 0x7fcc1a @0x4fceda, ret
# @0x4fcef5).  Ours additionally calls three real getters the exe inlines
# (GetObjectGame / GetObjectArray / GetTlkTable / GetArea run NATIVELY on
# ours and have no exe call to match, so they stay unstubbed) and
# CString(void) for the two STR_RES szText locals (exe inlines the empty
# CString init; ours' shim ctor runs natively and leaves no record).
#
# Receiver plumbing: both sides read g_pBaldurChitin from the planted
# global; the CInfGame* planted into chitin differs per side by
# shift = 0x372C - ours(m_cObjectArray) so that exe's inline
# [game+0x372C] and ours' native GetObjectArray() return the SAME
# CGameObjectArray* (compared as the GetShare/ReleaseShare receiver).
# GetCharacterSlot's receiver (the game ptr itself) differs by that same
# shift and is masked.  TLK and engine-world receivers are planted at each
# side's own chitin offsets with one shared value; SetChannel's area arg is
# exe-inline [pSprite+0x12] vs ours' native GetArea() reading
# [pSprite+ours(m_pArea)] -- both planted with one shared AREA value, so
# the compared arg proves the offset parity.  GetPos is vcall'd at
# vtable+0x1C on both sides; the planted vtable slot points at a sentinel
# inside the mapped STUB_PAGE and the stub returns a shared CPoint block
# planted with (0x111, 0x222).
#
# Per-set Flip: set tlk_flipped scripts the target GetShare ret to
# THREAD_ASYNCH(2); every other set resolves it SUCCESS(0) -- flipping the
# cSound block (SetFireForget/SetChannel/Play) and the ReleaseShare(target)
# call on and off, visible in the --verbose compared records.

import struct
from pathlib import Path

CASE = {
    'name': 'CMessageDisplayTextRefSend::Run',
    'short': 'name resolve (char slot vs TLK), target-share retry, sound block, DisplayText',
    'exe': 0x4FCC30,
    'ours': ('map', '?Run@CMessageDisplayTextRefSend@@UAEXXZ'),
    'convention': 'thiscall',
    'this_class': 'CMessageDisplayTextRefSend',
    'this_size': 0x24,
    'members': ('m_targetId', 'm_sourceId', 'm_name', 'm_text',
                'm_nameColor', 'm_textColor', 'm_marker', 'm_moveToTop'),
    'field_mapped': True,
    'extra': {
        'chitin_orig': 0x8CF6DC,
        'chitin_ours': ('map', '?g_pBaldurChitin@@3PAVCBaldurChitin@@A'),
        'getshare_orig': 0x599A50,
        'getshare_ours': ('map',
                          '?GetShare@CGameObjectArray@@QAEEHEPAPAVCGameObject@@I@Z'),
        'releaseshare_orig': 0x599E70,
        'releaseshare_ours': ('map',
                              '?ReleaseShare@CGameObjectArray@@QAEEHEI@Z'),
        'getcharslot_orig': 0x5BD650,
        'getcharslot_ours': ('map', '?GetCharacterSlot@CInfGame@@QAEHH@Z'),
        'getname_orig': 0x71F760,
        'getname_ours': ('map', '?GetName@CGameSprite@@QAEABVCString@@XZ'),
        'fetch_orig': 0x7941D0,
        'fetch_ours': ('map', '?Fetch@CTlkTable@@QAEEIAAUSTR_RES@@@Z'),
        'soundctor_orig': 0x7A8BB0,
        'soundctor_ours': ('map', '??0CSound@@QAE@XZ'),
        'sounddtor_orig': 0x7A8E20,
        'sounddtor_ours': ('map', '??1CSound@@UAE@XZ'),
        'setff_orig': 0x7A8F60,
        'setff_ours': ('map', '?SetFireForget@CSound@@QAEHH@Z'),
        'setchan_orig': 0x7AA4B0,
        'setchan_ours': ('map', '?SetChannel@CSound@@QAEHHI@Z'),
        'play_orig': 0x7A9DB0,
        'play_ours': ('map', '?Play@CSound@@QAEHHHHH@Z'),
        'csctor_lit_orig': 0x7FCC88,
        'csctor_lit_ours': ('map', '??0CString@@QAE@PBD@Z'),
        'csassign_orig': 0x7FCD07,
        'csassign_ours': ('map', '??4CString@@QAEAAV0@ABV0@@Z'),
        'csdtor_orig': 0x7FCC1A,
        'csdtor_ours': ('map', '??1CString@@QAE@XZ'),
        'displaytext_orig': 0x692290,
        'displaytext_ours': ('map',
                             '?DisplayText@CScreenWorld@@QAEPAU__POSITION@@'
                             'ABVCString@@0IIHE@Z'),
    },
    'returns': 'void',
}

# Sentinel vcall target for CGameObject::GetPos (both sides call
# [vtable+0x1C]); inside the always-mapped STUB_PAGE so the fetch faults
# nothing, outside every lint image range.
GETPOS_STUB = 0x61000800

# Exe-side structural offsets (exe literals are legal; ours-side twins come
# from layout at build time).
CHITIN_GAME_ORIG = 0x1C54       # CBaldurChitin::m_pObjectGame
CHITIN_TLK_ORIG = 0x1CAC        # CBaldurChitin::m_cTlkTable
CHITIN_WORLD_ORIG = 0x1C88      # CBaldurChitin::m_pEngineWorld
GAME_ARRAY_ORIG = 0x372C        # CInfGame::m_cObjectArray
PSOBJ_AREA_ORIG = 0x12          # CGameObject::m_pArea

TLK_PTR = 0x70010
WORLD_PTR = 0x70020
AREA_PTR = 0x70030
NAME_PTR = 0x70040

SETS = {
    # Character path end to end: name share SUCCESS, target share SUCCESS,
    # sound res present, not looping -> SetFireForget + SetChannel + Play.
    'char_full': {
        'name': 0xFFFFFFFD,         # m_name = -3 -> slot -2-(-3) = 1
        'text': 0x2A0200,
        'targetId': 0x1234,
        'sourceId': 0x99,
        'nameColor': 0x11, 'textColor': 0x22, 'marker': 0x33,
        'moveToTop': 1,
        'share': 0, 'slot': 1, 'mres': 0x70050, 'nloop': 0,
        'retry': [],
    },
    # THE FLIP SET: TLK name path (no name share), target share returns
    # THREAD_ASYNCH(2) -> skips the cSound block AND ReleaseShare(target).
    'tlk_flipped': {
        'name': 0x2A0100,
        'text': 0x2A0200,
        'targetId': 0x4321,
        'sourceId': 0x99,
        'nameColor': 0x11, 'textColor': 0x22, 'marker': 0x33,
        'moveToTop': 1,
        'share': 2, 'slot': 0, 'mres': 0x70050, 'nloop': 0,
        'retry': [2],
    },
    # Retry loop: name share comes back SHARED(4) then DENIED(5) then
    # SUCCESS(0); looping sound -> SetFireForget is skipped, SetChannel/Play
    # still run.
    'char_retry': {
        'name': 0xFFFFFFFE,         # m_name = -2 -> slot 0
        'text': 0x2A0200,
        'targetId': 0x1111,
        'sourceId': 0x99,
        'nameColor': 0x11, 'textColor': 0x22, 'marker': 0x33,
        'moveToTop': 1,
        'share': 0, 'slot': 0, 'mres': 0x70050, 'nloop': 1,
        'retry': [4, 5, 0],
    },
    # Sound res NULL -> the whole cSound block is skipped, target share
    # still SUCCESS so ReleaseShare(target) runs.
    'char_nomres': {
        'name': 0xFFFFFFFC,         # m_name = -4 -> slot 2
        'text': 0x2A0200,
        'targetId': 0x2222,
        'sourceId': 0x99,
        'nameColor': 0x11, 'textColor': 0x22, 'marker': 0x33,
        'moveToTop': 1,
        'share': 0, 'slot': 2, 'mres': 0, 'nloop': 0,
        'retry': [],
    },
    # m_name boundary -7 (lowest character id), DENIED retry on the name
    # share, looping -> SetFireForget skipped.
    'char_m7': {
        'name': 0xFFFFFFF9,         # m_name = -7 -> slot 5
        'text': 0x2A0200,
        'targetId': 0x3333,
        'sourceId': 0x99,
        'nameColor': 0x11, 'textColor': 0x22, 'marker': 0x33,
        'moveToTop': 1,
        'share': 0, 'slot': 5, 'mres': 0x70050, 'nloop': 3,
        'retry': [5, 0],
    },
}


def build(side, inp, pe, addrs, ctx):
    from machine import BLK_LO, BLK_PTR, Machine, blk_alloc

    if side == 'ours':
        import layout
        pdb = Path(pe.path).with_suffix('.pdb')
        chitin_game = layout.our_offsets(
            pdb, 'CBaldurChitin')['m_pObjectGame'][0]
        chitin_tlk = layout.our_offsets(
            pdb, 'CBaldurChitin')['m_cTlkTable'][0]
        chitin_world = layout.our_offsets(
            pdb, 'CBaldurChitin')['m_pEngineWorld'][0]
        game_array = layout.our_offsets(pdb, 'CInfGame')['m_cObjectArray'][0]
        go_area = layout.our_offsets(pdb, 'CGameObject')['m_pArea'][0]
    else:
        chitin_game, chitin_tlk = CHITIN_GAME_ORIG, CHITIN_TLK_ORIG
        chitin_world = CHITIN_WORLD_ORIG
        game_array, go_area = GAME_ARRAY_ORIG, PSOBJ_AREA_ORIG

    BLK_PTR[0] = BLK_LO
    this = blk_alloc(0x24)
    chitin = blk_alloc(0x2000)
    game = blk_alloc(0x3900)
    pobj = blk_alloc(0x40)      # vptr at +0; m_pArea at its own offset
    vtbl = blk_alloc(0x20)      # GetPos slot at +0x1C (both sides)
    point = blk_alloc(8)        # CPoint (0x111, 0x222) for Play

    # The planted game ptr differs per side by the array-offset shift so the
    # derived CGameObjectArray* matches (exe: [chitin+0x1C54] + 0x372C;
    # ours: [chitin+ours_game] + ours_array_off).  Same trick as c4fbe00.
    game_shift = (GAME_ARRAY_ORIG - game_array) if side == 'ours' else 0
    game_side = game + game_shift

    m = Machine(side, pe, addrs[side], 'thiscall', this, 0x24, [])
    off = ctx['off'][side]
    for name, val in (('m_targetId', inp['targetId']),
                      ('m_sourceId', inp['sourceId']),
                      ('m_name', inp['name']),
                      ('m_text', inp['text']),
                      ('m_nameColor', inp['nameColor']),
                      ('m_textColor', inp['textColor']),
                      ('m_marker', inp['marker']),
                      ('m_moveToTop', inp['moveToTop'])):
        m.set_this(off[name], struct.pack('<I', val))

    m.uc.mem_write(addrs['chitin_' + side], struct.pack('<I', chitin))
    m.uc.mem_write(chitin + chitin_game, struct.pack('<I', game_side))
    m.uc.mem_write(chitin + chitin_tlk, struct.pack('<I', TLK_PTR))
    m.uc.mem_write(chitin + chitin_world, struct.pack('<I', WORLD_PTR))
    m.uc.mem_write(pobj, struct.pack('<I', vtbl))
    m.uc.mem_write(pobj + go_area, struct.pack('<I', AREA_PTR))
    m.uc.mem_write(vtbl + 0x1C, struct.pack('<I', GETPOS_STUB))
    m.uc.mem_write(point, struct.pack('<ii', 0x111, 0x222))

    m.add_stub({'name': 'CInfGame::GetCharacterSlot', 'kind': 'code',
                'addr': addrs['getcharslot_' + side], 'conv': 'thiscall',
                'nargs': 1, 'pop': 4,
                # Receiver is the game ptr, which differs per side by the
                # array shift; only the slot arg compares.
                'arg_masks': [0, None],
                'default': {'ret': inp['slot']}})

    # Both call sites (name path + target path) share this stub: a scripted
    # 'rets' sequence is consumed across them in execution order.  Without a
    # script the default's ret + ppObj write apply to every call (the ppObj
    # write only matters on the SUCCESS call, whose *ppObj GetName then
    # dereferences -- its receiver compare is the write witness).  With a
    # script, rets_writes supplies the write per call in lockstep, because a
    # scripted call bypasses 'default' entirely.
    hit = {'ret': inp['share'], 'writes': [(2, [pobj])]}
    gs = {'name': 'CGameObjectArray::GetShare', 'kind': 'code',
          'addr': addrs['getshare_' + side], 'conv': 'thiscall',
          'nargs': 4, 'pop': 16,
          # Receiver = the CGameObjectArray* (must compare); id,
          # THREAD_ASYNCH and INFINITE compare; the ppObj out-slot address
          # is a per-side stack address, masked, and filled by the write
          # instead.
          'arg_masks': [None, None, 0, None, None],
          'default': hit}
    if inp.get('retry'):
        gs['rets'] = list(inp['retry'])
        gs['rets_writes'] = [[(2, [pobj])]] * len(inp['retry'])
    m.add_stub(gs)

    m.add_stub({'name': 'CGameObjectArray::ReleaseShare', 'kind': 'code',
                'addr': addrs['releaseshare_' + side], 'conv': 'thiscall',
                'nargs': 3, 'pop': 12, 'default': {'ret': 0}})

    m.add_stub({'name': 'CGameSprite::GetName', 'kind': 'code',
                'addr': addrs['getname_' + side], 'conv': 'thiscall',
                'nargs': 0, 'pop': 0,
                # Receiver is *ppObj, i.e. the pobj block written by the
                # GetShare stub -- comparable, and it proves the write.
                'default': {'ret': NAME_PTR}})

    # Fetch serves both call sites (name strref + text strref); one write
    # script fills any STR_RES& it is handed: szText zeroed, cSound m_pRes
    # at STR_RES+0xC (dword idx 3), m_nLooping at STR_RES+0x4C (idx 19).
    fstr = [0, 0, 0, inp['mres']] + [0] * 15 + [inp['nloop']]
    m.add_stub({'name': 'CTlkTable::Fetch', 'kind': 'code',
                'addr': addrs['fetch_' + side], 'conv': 'thiscall',
                'nargs': 2, 'pop': 8,
                # Receiver = the shared TLK ptr; strref compares; the
                # STR_RES& out-param is a per-side stack address, masked.
                'arg_masks': [None, None, 0],
                'default': {'ret': 0, 'writes': [(1, fstr)]}})

    m.add_stub({'name': 'CSound::CSound', 'kind': 'code',
                'addr': addrs['soundctor_' + side], 'conv': 'thiscall',
                'nargs': 0, 'pop': 0,
                'arg_masks': [0], 'default': {'ret': 0}})
    m.add_stub({'name': 'CSound::~CSound', 'kind': 'code',
                'addr': addrs['sounddtor_' + side], 'conv': 'thiscall',
                'nargs': 0, 'pop': 0,
                'arg_masks': [0], 'default': {'ret': 0}})

    m.add_stub({'name': 'CSound::SetFireForget', 'kind': 'code',
                'addr': addrs['setff_' + side], 'conv': 'thiscall',
                'nargs': 1, 'pop': 4,
                'arg_masks': [0, None], 'default': {'ret': 0}})
    m.add_stub({'name': 'CSound::SetChannel', 'kind': 'code',
                'addr': addrs['setchan_' + side], 'conv': 'thiscall',
                'nargs': 2, 'pop': 8,
                # Arg 2 = pSprite->GetArea(): exe-inline [pSprite+0x12] vs
                # ours' native GetArea() at its own m_pArea offset; both
                # planted with AREA_PTR, so the compared arg is the parity
                # witness.
                'arg_masks': [0, None, None], 'default': {'ret': 0}})
    m.add_stub({'name': 'CSound::Play', 'kind': 'code',
                'addr': addrs['play_' + side], 'conv': 'thiscall',
                'nargs': 4, 'pop': 16,
                'arg_masks': [0, None, None, None, None],
                'default': {'ret': 0}})

    m.add_stub({'name': 'CString::CString(LPCTSTR)', 'kind': 'code',
                'addr': addrs['csctor_lit_' + side], 'conv': 'thiscall',
                'nargs': 1, 'pop': 4,
                # Receiver = &sName (per-side stack) and the literal ptr is
                # a per-image address; neither can compare.
                'arg_masks': [0, 0], 'default': {'ret': 0}})
    m.add_stub({'name': 'CString::operator=(CString const&)', 'kind': 'code',
                'addr': addrs['csassign_' + side], 'conv': 'thiscall',
                'nargs': 1, 'pop': 4,
                'arg_masks': [0, 0], 'default': {'ret': 0}})
    m.add_stub({'name': 'CString::~CString', 'kind': 'code',
                'addr': addrs['csdtor_' + side], 'conv': 'thiscall',
                'nargs': 0, 'pop': 0,
                'arg_masks': [0], 'default': {'ret': 0}})

    m.add_stub({'name': 'CScreenWorld::DisplayText', 'kind': 'code',
                'addr': addrs['displaytext_' + side], 'conv': 'thiscall',
                'nargs': 6, 'pop': 24,
                # Receiver = chitin->m_pEngineWorld (shared planted value,
                # compared); the two CString& args are per-side stack
                # addresses; the four scalars compare.
                'arg_masks': [None, 0, 0, None, None, None, None],
                'default': {'ret': 0}})

    # GetPos is reached only through the planted vtable slot on both sides,
    # so the stub hangs off the shared STUB_PAGE sentinel, not a binary VA.
    m.add_stub({'name': 'CGameObject::GetPos', 'kind': 'code',
                'addr': GETPOS_STUB, 'conv': 'thiscall',
                'nargs': 0, 'pop': 0,
                'default': {'ret': point}})

    return m
