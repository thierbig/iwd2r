"""0x438BF0 CBaldurMessage::OnLeaveAreaNameRequestToServer(LONG nMsgFrom, BYTE* pByteMessage, DWORD dwSize).

Host-side receive arm of MSG_LEAVE_AREA_NAME (survey 124):

    if (!g_pChitin->cNetwork.m_bConnectionEstablished) return FALSE;  (+0x1032)
    if (!g_pChitin->cNetwork.m_bIsHost) return FALSE;                 (+0x1033,
        exe bail: 1 dtor, AL=0)
    GetPlayerName(nMsgFrom, sPlayerName);        (CNetwork, chitin+0x952)
    -- wire (SPEC_MSG_HEADER_LENGTH = 3, exe loads [0x85E670]):
    nCharacterId = DWORD +0; nObjType = DWORD +4; nTriggerId = DWORD +8;
    nTriggerObj = DWORD +12; areaLen = BYTE +16; areaName chars
    nCharacterId = game->m_cRemoteObjectArray (game+0x375A)
                   .Find(nCharacterId, nObjType, &nFound) ? nFound : INVALID
                   ([0x851878] = -1, image)
    nTriggerId   = same Find on (nTriggerId, nTriggerObj) ? nFound : INVALID
    sAreaName = CString(areaName, areaLen)   (exe ctorptrlen 0x7FA7F5 in place)
    bl = 1
    nFeedback = pGame->m_multiplayerSettings (game+0x1BB2, exe inline)
                ->sub_518560() > 0 ? 26826 : sub_5186A0() > 0 ? 41398 : 0
    if (nFeedback):
        if (nCharacterId != INVALID_INDEX):
            do { rc = m_cObjectArray (game+0x372C)
                 .GetShare(nCharacterId, THREAD_ASYNCH [0x851873]=0, &pSprite,
                           INFINITE = -1); }
            while (rc == SHARED [0x851870]=4 || rc == DENIED [0x851871]=5);
            if (rc == SUCCESS [0x85186C]=0):
                pSprite->FeedBack(nFeedback, 0, 0, 0, -1, 0, 0);
                m_cObjectArray.ReleaseShare(nCharacterId, 0, -1);
        bl = 0                                  (always after the block)
    if (m_bInHandleBlockingMessages == TRUE) bl = 0;
        (exe reads [g_pBaldurChitin+0x488E], ours this->
        m_bInHandleBlockingMessages -- same inp byte at each side's address)
    if (world->m_bPaused [exe byte +0x13E / ours BOOL] == TRUE) bl = 0;
    if (m_gameSave.m_mode == 0x182 || == 0x502) bl = 0;  (exe game+0x43E2
        = m_gameSave (game+0x422C) + m_mode (0x1B6); ours game+0x43BC =
        m_gameSave (game+0x4204) + m_mode (0x1B8))
    if (!settings->GetPermission(nMsgFrom, AREA_TRANSITION)) bl = 0;
        (exe 0x517FE0, receiver [game+0x1BB2], type byte [0x84C535]=1)
    if (settings->m_bHostPermittedDialog == 1) bl = 0;  else
        game->sub_5C4AD0(nCharacterId, nTriggerId, CString(sAreaName));
        (exe folds the dialog read flat to game+0x1BB2+0xA6 = game+0x1C58;
        the CString temp is ctorcopy-staged 0x7FC98F in the outgoing block,
        GetObjectGame 0x40CB10 supplies the receiver)
    -- reply: [0x8ABE0C] = STATIC_MESSAGE_BUFFER_SIZE 0x4000 -> static arm,
    buffer = 0x8D8FE4 (exe) / ?STATICBUFFER@@3PAEA (ours); operator_new
    0x7FC95B and operator_delete 0x7FC984 stay in the dead size<1 branch
    (never stubbed; exe's NULL-buffer arm destructs both CStrings, xor
    al,al and returns)
    buffer[0] = 0; buffer[0] = bl;
    SendSpecificMessage(sPlayerName, SEND_GUARANTEED [0x85E664]=0x200,
                        type [0x84CFDB]=120, subtype [0x84CFDD]=114,
                        buffer, 1);                    (chitin+0x952)
    return TRUE;                                       (ret 0xC at 0x438EC4)

Comparison surface = the full stub stream with wire-derived args: the
sAreaName construction, Find/GetShare/FeedBack/ReleaseShare/GetPermission/
sub_5C4AD0/SSM scalars, the u8 return and the reply byte in the watched
image window.  GetObjectGame is inline_ok on BOTH sides (exe calls it once
as the sub_5C4AD0 receiver, ours re-fires it per accessor chain -- same
receiver (game), same result).

Masks (width/frame only):
* GetShare/ReleaseShare nCharacterId 0xFF / nThread 0xFF: ours' signatures
  take BYTE (QAEEHE...); ours loads THREAD_ASYNCH with a partial-register
  byte store and pushes callee-clobbered upper bytes, the exe pushes a
  clean dword 0 -- only the low byte is defined (c437950 rule).
* SSM name temp + buffer pointer (per-side staging addresses / static
  buffer RVA), GetShare &pSprite, Find/GetPlayerName out-params (stack
  slots).
* sub_5C4AD0's by-value CString slot mask 0: ctorcopy-staged per side,
  never written under the stubbed ctors (c43a470 rule).
* Find/GetShare/ReleaseShare/GetPermission and the two settings-helper
  receivers: the exe embeds the arrays/settings at ITS offsets (game+0x375A
  / game+0x372C / game+0x1BB2), ours at ours' (game+0x3728 / game+0x36F8 /
  game+0x1BB4 via the ours-only accessor stubs) -- mask[0] on those calls.

Shape asymmetries, stub/compare-level (never restructure ours):
* Ours builds sAreaName as a CString(ptr,len) temp assigned into the local
  (ctorptrlen + operator= + dtor); the exe ctorptrlens straight into the
  local slot and ctorcopy-stages the by-value temp for sub_5C4AD0.
  ctorcopy inline_ok both sides (C++-unspecified staging), ours'
  operator=/ctordef inline_ok ours-only.
* Epilogue dtor counts differ (exe destructs sPlayerName only on the
  guard bails, sAreaName too on the reaching path; ours default-constructs
  both locals up front); cstringdtor inline_ok -- never mimic.
* exe reads the blocking flag at [g_pBaldurChitin+0x488E], ours reads
  this->m_bInHandleBlockingMessages (CBaldurMessage member, live
  layout.our_offsets); the same inp byte is planted at each side's own
  address.

Per-side offsets: the chitin embedding (cNetwork 0x952), the guard bytes
0x1032/0x1033, m_pEngineWorld 0x1C88 and the exe's blocking read 0x488E
agree and are asserted/planted identically.  Everything in CScreenWorld/
CInfGame/CMultiplayerSettings/CGameSave drifts (exe byte m_bPaused 0x13E
vs ours BOOL 0x13C; exe settings 0x1BB2 / arrays 0x372C + 0x375A / save
embed 0x422C + m_mode 0x1B6 vs ours 0x1BB4 / 0x36F8 + 0x3728 / 0x4204 +
0x1B8; exe dialog byte +0xA6 vs ours +0xA8) -- each resolved per side via
layout.our_offsets / nested_offset and planted per side; the exe's folded
dialog read game+0x1C58 is game+settings(0x1BB2)+0xA6, so the single
plant expression game+set_rel+dlg_rel serves both sides.  The
object-array/settings receivers (Find/GetShare/ReleaseShare/sub_518560/
sub_5186A0/GetPermission) are arg_mask[0]-masked for the same reason.

Image constants asserted, never planted: SPEC_MSG_HEADER_LENGTH
[0x85E670]=3, INVALID_INDEX [0x851878]=-1, SHARED/DENIED/SUCCESS/
THREAD_ASYNCH [0x851870..73]=4/5/0/0, AREA_TRANSITION [0x84C535]=1,
SSM type/subtype [0x84CFDB/DD]=120/114, SEND_GUARANTEED [0x85E664]=0x200
(exe) and ?SEND_GUARANTEED@CNetwork@@2HB (ours),
STATIC_MESSAGE_BUFFER_SIZE [0x8ABE0C]=0x4000.

Expected verdicts: the two guard bails land EQUAL (empty stream, AL=0
both sides, exe's own lone dtor swallowed by inline_ok); the reaching
sets land EQUAL(state): the reply byte goes through each side's own
static-buffer RVA (write-event granularity) while calls, scalars, u8
return and the watched image bytes all match.
"""

import struct
from pathlib import Path

# exe side: frozen offsets.  ours side: resolved live in build().
GUARD_OPEN_ORIG = 0x1032   # CChitin::cNetwork + CNetwork::m_bConnectionEstablished
GUARD_HOST_ORIG = 0x1033   # + CNetwork::m_bIsHost
BALDUR_WORLD_ORIG = 0x1C88  # CBaldurChitin::m_pEngineWorld
BALDUR_BLOCKING_ORIG = 0x488E  # exe's read of the blocking flag
WORLD_PAUSED_ORIG = 0x13E  # CScreenWorld::m_bPaused
GAME_SETTINGS_ORIG = 0x1BB2  # CInfGame::m_multiplayerSettings
GAME_OBJARRAY_ORIG = 0x372C  # CInfGame::m_cObjectArray
GAME_RMTARRAY_ORIG = 0x375A  # CInfGame::m_cRemoteObjectArray
GAME_MODE_ORIG = 0x43E2   # m_gameSave (0x422C) + m_mode (0x1B6), exe-flat

CASE = {
    'name': 'CBaldurMessage::OnLeaveAreaNameRequestToServer',
    'short': 'BaldurMessage::OnLeaveAreaNameRequestToServer',
    'exe': 0x438BF0,
    'ours': ('map', '?OnLeaveAreaNameRequestToServer@CBaldurMessage@@QAEEHPAEI@Z'),
    'convention': 'thiscall',
    'this_class': 'CBaldurMessage',
    'this_size': 0x88,
    'members': (),
    'field_mapped': False,
    'extra': {
        'gchitin_orig': 0x8CF6D8,
        'gchitin_ours': ('map', '?g_pChitin@@3PAVCChitin@@A'),
        'gbaldur_orig': 0x8CF6DC,
        'gbaldur_ours': ('map', '?g_pBaldurChitin@@3PAVCBaldurChitin@@A'),
        'getplayername_orig': 0x7A7240,
        'getplayername_ours': ('map', '?GetPlayerName@CNetwork@@QAEXHAAVCString@@@Z'),
        'find_orig': 0x59B300,
        'find_ours': ('map', '?Find@CGameRemoteObjectArray@@QAEHIHAAH@Z'),
        'r518560_orig': 0x518560,
        'r518560_ours': ('map', '?sub_518560@CMultiplayerSettings@@QAEHXZ'),
        'r5186a0_orig': 0x5186A0,
        'r5186a0_ours': ('map', '?sub_5186A0@CMultiplayerSettings@@QAEHXZ'),
        'getshare_orig': 0x599A50,
        'getshare_ours': ('map', '?GetShare@CGameObjectArray@@QAEEHEPAPAVCGameObject@@I@Z'),
        'feedback_orig': 0x7349A0,
        'feedback_ours': ('map', '?FeedBack@CGameSprite@@QAEXGHHHHHH@Z'),
        'releaseshare_orig': 0x599E70,
        'releaseshare_ours': ('map', '?ReleaseShare@CGameObjectArray@@QAEEHEI@Z'),
        'getperm_orig': 0x517FE0,
        'getperm_ours': ('map', '?GetPermission@CMultiplayerSettings@@QAEEHH@Z'),
        'getgame_orig': 0x40CB10,
        'getgame_ours': ('map', '?GetObjectGame@CBaldurChitin@@QAEPAVCInfGame@@XZ'),
        'trans_orig': 0x5C4AD0,
        'trans_ours': ('map', '?sub_5C4AD0@CInfGame@@QAEXHHVCString@@@Z'),
        'ssm_orig': 0x7A84F0,
        'ssm_ours': ('map', '?SendSpecificMessage@CNetwork@@QAEEABVCString@@IEEPAXI@Z'),
        'ctorptrlen_orig': 0x7FA7F5,
        'ctorptrlen_ours': ('map', '??0CString@@QAE@PBDH@Z'),
        'ctorcopy_orig': 0x7FC98F,
        'ctorcopy_ours': ('map', '??0CString@@QAE@ABV0@@Z'),
        'cstringdtor_orig': 0x7FCC1A,
        'cstringdtor_ours': ('map', '??1CString@@QAE@XZ'),
        # ours-only: exe inlines these (empty-global init, assignments,
        # flat member loads through game+0x1BB2/0x372C/0x375A/0x422C)
        'ctordef_ours': ('map', '??0CString@@QAE@XZ'),
        'operassign_ours': ('map', '??4CString@@QAEAAV0@ABV0@@Z'),
        # header inline: a build that inlines every use emits no
        # out-of-line body, and the stub below is skipped
        'rroa_ours': ('map?', '?GetRemoteObjectArray@CInfGame@@'
                      'QAEPAVCGameRemoteObjectArray@@XZ'),
        'goa_ours': ('map', '?GetObjectArray@CInfGame@@QAEPAVCGameObjectArray@@XZ'),
        'gms_ours': ('map', '?GetMultiplayerSettings@CInfGame@@QAEPAVCMultiplayerSettings@@XZ'),
        'ggs_ours': ('map', '?GetGameSave@CInfGame@@QAEPAVCGameSave@@XZ'),
        'staticbuf_ours': ('map', '?STATICBUFFER@@3PAEA'),
        'sga_ours': ('map', '?SEND_GUARANTEED@CNetwork@@2HB'),
        # image constants: asserted live, never planted
        'hdrlen_orig': 0x85E670,
        'invalid_orig': 0x851878,
        'shared_orig': 0x851870,
        'denied_orig': 0x851871,
        'success_orig': 0x85186C,
        'asy_orig': 0x851873,
        'permtt_orig': 0x84C535,
        'ty_orig': 0x84CFDB,
        'st_orig': 0x84CFDD,
        'sga_orig': 0x85E664,
        'smbuf_orig': 0x8ABE0C,
    },
    'image': [{'name': 'wxbuf', 'orig': 0x8D8FE4,
               'ours': ('map', '?STATICBUFFER@@3PAEA'), 'size': 2}],
    'returns': 'u8',
}


def build(side, inp, pe, addrs, ctx):
    from machine import BLK_LO, BLK_PTR, Machine, blk_alloc
    # -- per-side member offsets ------------------------------------------
    # The session-guard bytes, m_pEngineWorld and the chitin+0x952 receiver
    # pin agree between exe and ours (asserted below).  The rest of ours'
    # CScreenWorld / CInfGame / CMultiplayerSettings / CGameSave layout
    # drifts from the exe's flat reads (ours m_bPaused BOOL 0x13C vs exe
    # byte 0x13E, settings 0x1BB4 vs 0x1BB2, arrays 0x36F8/0x3728 vs
    # 0x372C/0x375A, save-mode 0x43BC vs 0x43E2, dialog byte +0xA8 vs
    # +0xA6, save embed 0x4204 vs 0x422C, m_mode +0x1B8 vs +0x1B6) -- each
    # of those plants happens per side at its own offset with the same
    # logical value, never by re-asserting a drifted equality.  The exe's
    # folded dialog read game+0x1C58 == game+0x1BB2+0xA6, so
    # game+set_rel+dlg_rel is the same expression on both sides.
    if side == 'ours':
        import layout
        pdb = Path(pe.path).with_suffix('.pdb')
        net_rel = layout.our_offsets(pdb, 'CChitin')['cNetwork'][0]
        assert net_rel == 0x952
        net = layout.our_offsets(pdb, 'CNetwork')
        assert net_rel + net['m_bConnectionEstablished'][0] == GUARD_OPEN_ORIG
        assert net_rel + net['m_bIsHost'][0] == GUARD_HOST_ORIG
        baldur_off = layout.our_offsets(pdb, 'CBaldurChitin')
        assert baldur_off['m_pEngineWorld'][0] == BALDUR_WORLD_ORIG
        paused_off = layout.our_offsets(pdb, 'CScreenWorld')['m_bPaused'][0]
        game_off = layout.our_offsets(pdb, 'CInfGame')
        set_rel = game_off['m_multiplayerSettings'][0]
        obj_off = game_off['m_cObjectArray'][0]
        rmt_off = game_off['m_cRemoteObjectArray'][0]
        mode_off = layout.nested_offset(pdb, 'CInfGame',
                                        ('m_gameSave', 'm_mode'))
        m_mode_rel = layout.our_offsets(pdb, 'CGameSave')['m_mode'][0]
        dlg_rel = layout.our_offsets(pdb, 'CMultiplayerSettings')[
            'm_bHostPermittedDialog'][0]
        msg_off = layout.our_offsets(pdb, 'CBaldurMessage')[
            'm_bInHandleBlockingMessages'][0]
    else:
        paused_off = WORLD_PAUSED_ORIG
        set_rel, obj_off = GAME_SETTINGS_ORIG, GAME_OBJARRAY_ORIG
        rmt_off, mode_off = GAME_RMTARRAY_ORIG, GAME_MODE_ORIG
        dlg_rel = 0xA6
        m_mode_rel = 0x1B6          # exe's CGameSave::m_mode (ours resolved)
        msg_off = None

    area_s = inp['area']
    la = len(area_s)
    BLK_PTR[0] = BLK_LO
    # Identical allocation order both sides: pinned receivers point into
    # these blocks (game's embedded settings/arrays/save are shared).
    size = max(CASE['this_size'], ctx.get('our_end') or 0)
    this = blk_alloc(size)
    nmsgfrom = blk_alloc(4)
    pdata = blk_alloc(0x40)
    dwsize = blk_alloc(4)
    strb = blk_alloc(0x20)                  # fake CStringData target
    # ONE shared fixture block serves chitin AND baldur AND world AND game
    # (c434d80 pattern): the block pool caps at BLK_LO+0x8000 and the four
    # separate extents (0x1100 + 0x48A0 + 0x140 + 0x4400) overflow it.  The
    # planted offsets never collide: 0x13E paused, 0x1032/0x1033 guards,
    # 0x1C54 m_pGame, 0x1C88 world ptr, 0x1C58 host-permit dialog,
    # 0x43E2 save mode, 0x488E blocking flag.  Both sides' globals point at
    # the same buffer; ours' live offsets are asserted == the exe's below.
    hub = blk_alloc(0x48A0)
    chitin = baldur = world = game = hub
    sprite = blk_alloc(0x10)
    data_ptr = strb + 12
    m = Machine(side, pe, addrs[side], 'thiscall', this, size,
                [('nMsgFrom', nmsgfrom, 4, 'val'),
                 ('pByteMessage', pdata, 0x40, 'ref'),
                 ('dwSize', dwsize, 4, 'val')])

    # -- image constants (asserted, never planted) ------------------------
    # width matches the exe's own load (dword or BYTE) at each site
    if side == 'orig':
        for nm, val in (('hdrlen_orig', 3), ('invalid_orig', -1),
                        ('sga_orig', 0x200), ('smbuf_orig', 0x4000)):
            assert m.uc.mem_read(addrs[nm], 4) == struct.pack('<i', val)
        for nm, val in (('shared_orig', 4), ('denied_orig', 5),
                        ('success_orig', 0), ('asy_orig', 0),
                        ('permtt_orig', 1),
                        ('ty_orig', 120), ('st_orig', 114)):
            assert m.uc.mem_read(addrs[nm], 1) == struct.pack('<B', val)
    else:
        assert m.uc.mem_read(addrs['sga_ours'], 4) == struct.pack('<I', 0x200)

    # -- plants ------------------------------------------------------------
    m.set_arg('nMsgFrom', 0, struct.pack('<i', inp['msgFrom']))
    wire_len = 3 + 4 + 4 + 4 + 4 + 1 + la
    m.set_arg('dwSize', 0, struct.pack('<I', wire_len))
    m.uc.mem_write(pdata + 0, b'\x01\x02\x03')               # spec header
    m.uc.mem_write(pdata + 3, struct.pack('<i', inp['pid']))
    m.uc.mem_write(pdata + 7, struct.pack('<i', inp['oid']))
    m.uc.mem_write(pdata + 0xB, struct.pack('<i', inp['pid2']))
    m.uc.mem_write(pdata + 0xF, struct.pack('<i', inp['oid2']))
    m.uc.mem_write(pdata + 0x13, struct.pack('<B', la))
    m.uc.mem_write(pdata + 0x14, area_s)
    m.uc.mem_write(addrs['gchitin_' + side], struct.pack('<I', chitin))
    m.uc.mem_write(addrs['gbaldur_' + side], struct.pack('<I', baldur))
    # session guards: exe inlines the byte reads (chitin+0x1032/0x1033),
    # ours reads the same bytes through the live CNetwork embed (asserted
    # below == the exe flat offsets)
    m.uc.mem_write(chitin + GUARD_OPEN_ORIG, struct.pack('<B', inp['open']))
    m.uc.mem_write(chitin + GUARD_HOST_ORIG, struct.pack('<B', inp['host']))
    # m_pGame back-pointer: exe inlines [baldur+0x1C54], ours gets the game
    # pointer from the GetObjectGame stub -- planted for both, read by exe
    m.uc.mem_write(baldur + 0x1C54, struct.pack('<I', game))
    # blocking flag: exe reads it through the baldur chitin (+0x488E), ours
    # off this (the CBaldurMessage member at its live offset)
    m.uc.mem_write(baldur + BALDUR_BLOCKING_ORIG,
                   struct.pack('<B', inp['blocking']))
    if side == 'ours':
        m.uc.mem_write(this + msg_off, struct.pack('<B', inp['blocking']))
    m.uc.mem_write(baldur + BALDUR_WORLD_ORIG, struct.pack('<I', world))
    # paused: exe a BYTE at +0x13E, ours a BOOL at its own offset
    if side == 'orig':
        m.uc.mem_write(world + paused_off, struct.pack('<B', inp['paused']))
    else:
        m.uc.mem_write(world + paused_off, struct.pack('<I', inp['paused']))
    # settings/dialog + save mode live inside the shared game block, each
    # side at its own offsets (exe flat game+0x1BB2+0xA6 / game+0x43E2)
    m.uc.mem_write(game + set_rel + dlg_rel, struct.pack('<B', inp['dialog']))
    m.uc.mem_write(game + mode_off, struct.pack('<I', inp['mode']))

    # -- stubs -------------------------------------------------------------
    m.add_stub({'name': 'CNetwork::GetPlayerName', 'kind': 'code',
                'addr': addrs['getplayername_' + side], 'conv': 'thiscall',
                'nargs': 2, 'pop': 8,
                'arg_masks': [None, None, 0],   # &sPlayerName: per-side frame
                'default': {'ret': 1, 'writes': [(1, [data_ptr])]}})
    m.add_stub({'name': 'CGameRemoteObjectArray::Find', 'kind': 'code',
                'addr': addrs['find_' + side], 'conv': 'thiscall',
                'nargs': 3, 'pop': 12,
                # receiver: exe's array embed game+0x375A vs ours game+0x3728
                'arg_masks': [0, None, None, 0],
                'default': {'ret': 1 if inp['findhit'] else 0,
                            'writes': [(2, [inp['charId']])]}})
    m.add_stub({'name': 'CMultiplayerSettings::sub_518560', 'kind': 'code',
                'addr': addrs['r518560_' + side], 'conv': 'thiscall',
                'nargs': 0, 'pop': 0, 'arg_masks': [0],  # settings embed drifts
                'default': {'ret': inp['r518560']}})
    m.add_stub({'name': 'CMultiplayerSettings::sub_5186A0', 'kind': 'code',
                'addr': addrs['r5186a0_' + side], 'conv': 'thiscall',
                'nargs': 0, 'pop': 0, 'arg_masks': [0],
                'default': {'ret': inp['r5186a0']}})
    share_writes = [[(2, [sprite])] for _ in inp['share']]
    m.add_stub({'name': 'CGameObjectArray::GetShare', 'kind': 'code',
                'addr': addrs['getshare_' + side], 'conv': 'thiscall',
                'nargs': 4, 'pop': 16,
                # receiver: exe game+0x372C vs ours game+0x36F8; nThread:
                # ours `mov cl, <THREAD_ASYNCH>` pushes callee-clobbered
                # ecx, exe pushes a clean dword 0 (BYTE param rule)
                'arg_masks': [0, 0xFF, 0xFF, 0, None],
                'rets': list(inp['share']), 'rets_writes': share_writes})
    m.add_stub({'name': 'CGameSprite::FeedBack', 'kind': 'code',
                'addr': addrs['feedback_' + side], 'conv': 'thiscall',
                'nargs': 7, 'pop': 28, 'default': {'ret': 0}})
    m.add_stub({'name': 'CGameObjectArray::ReleaseShare', 'kind': 'code',
                'addr': addrs['releaseshare_' + side], 'conv': 'thiscall',
                'nargs': 3, 'pop': 12,
                'arg_masks': [0, 0xFF, 0xFF, None],
                'default': {'ret': 0}})
    m.add_stub({'name': 'CMultiplayerSettings::GetPermission', 'kind': 'code',
                'addr': addrs['getperm_' + side], 'conv': 'thiscall',
                'nargs': 2, 'pop': 8,
                # receiver: exe's settings embed game+0x1BB2 vs ours'
                # game+0x1BB4 (accessor stub); type byte = AREA_TRANSITION 1
                'arg_masks': [0, None, None],
                'default': {'ret': inp['getperm']}})
    m.add_stub({'name': 'CBaldurChitin::GetObjectGame', 'kind': 'code',
                'addr': addrs['getgame_' + side], 'conv': 'thiscall',
                'nargs': 0, 'pop': 0, 'default': {'ret': game},
                # exe calls it once for the sub_5C4AD0 receiver vs ours
                # per-accessor re-fires: count asymmetry
                'inline_ok': True})
    m.add_stub({'name': 'CInfGame::sub_5C4AD0(CString)', 'kind': 'code',
                'addr': addrs['trans_' + side], 'conv': 'thiscall',
                'nargs': 3, 'pop': 12,
                'arg_masks': [None, None, None, 0],  # by-value CString slot
                'default': {'ret': 0}})
    m.add_stub({'name': 'CNetwork::SendSpecificMessage', 'kind': 'code',
                'addr': addrs['ssm_' + side], 'conv': 'thiscall',
                'nargs': 6, 'pop': 24,
                # name temp ptr + static-buffer RVA per side; receiver
                # chitin+0x952, flags 0x200, type 120, subtype 114, size 1 pin
                'arg_masks': [None, 0, None, None, None, 0, None],
                'default': {'ret': 1}})
    m.add_stub({'name': 'CString::CString(char*,int)', 'kind': 'code',
                'addr': addrs['ctorptrlen_' + side], 'conv': 'thiscall',
                'nargs': 2, 'pop': 8, 'default': {'ret': 0}})
    m.add_stub({'name': 'CString::CString(CString const&)', 'kind': 'code',
                'addr': addrs['ctorcopy_' + side], 'conv': 'thiscall',
                'nargs': 1, 'pop': 4, 'action': 'assign_ecx',
                'inline_ok': True})
    m.add_stub({'name': 'CString::~CString', 'kind': 'code',
                'addr': addrs['cstringdtor_' + side], 'conv': 'thiscall',
                'nargs': 0, 'pop': 0, 'default': {'ret': 0},
                'inline_ok': True})
    if side == 'ours':
        # exe inlines the empty-global init of the CString locals
        m.add_stub({'name': 'CString::CString', 'kind': 'code',
                    'addr': addrs['ctordef_ours'], 'conv': 'thiscall',
                    'nargs': 0, 'pop': 0, 'arg_masks': [0],
                    'default': {'ret': 0}, 'inline_ok': True})
        # ours: temp CString + operator= for the wire string; exe assigns
        # in place
        m.add_stub({'name': 'CString::operator=', 'kind': 'code',
                    'addr': addrs['operassign_ours'], 'conv': 'thiscall',
                    'nargs': 1, 'pop': 4, 'default': {'ret': 0},
                    'inline_ok': True})
        # ours calls what the exe loads flat out of its own embeds; the
        # stubs return the same shared game block at OURS' offsets
        for nm, off in (('rroa_ours', rmt_off),
                        ('goa_ours', obj_off),
                        ('gms_ours', set_rel),
                        ('ggs_ours', mode_off - m_mode_rel)):
            if addrs[nm] is None:
                continue        # inlined at every use in this build
            m.add_stub({'name': 'CInfGame accessor ' + nm, 'kind': 'code',
                        'addr': addrs[nm], 'conv': 'thiscall',
                        'nargs': 0, 'pop': 0, 'default': {'ret': game + off},
                        'inline_ok': True})
    return m


W = dict(open=1, host=1, pid=2, oid=0x30, pid2=4, oid2=0x32,
         area=b'AR1000', msgFrom=3, findhit=True,
         charId=7, r518560=1, r5186a0=0, share=[0], getperm=1,
         paused=0, mode=0, dialog=0, blocking=0)

SETS = {
    # plain hit: feedback + permit + reply 1, transition fires
    'transition-normal': dict(W),
    # levelup path: sub_5186A0 wins -> 41398 feedback
    'levelup': dict(W, r518560=0, r5186a0=1),
    # neither setting set: nFeedback 0, no GetShare/FeedBack at all,
    # bl stays 1 -> transition + reply 1
    'no-feedback': dict(W, r518560=0, r5186a0=0),
    # share contention: SHARED, DENIED, then SUCCESS -> 3 GetShare calls
    'share-retry': dict(W, share=[4, 5, 0]),
    # share fails with a non-SHARED/DENIED/SUCCESS code: bl = 0, reply 0
    'share-fail': dict(W, share=[3]),
    # unknown remote ids: both Finds miss -> INVALID, bl = 0, reply 0
    'find-miss': dict(W, findhit=False),
    # world paused zeroes the reply
    'paused': dict(W, paused=1),
    # save-in-progress modes zero the reply
    'save-mode-182': dict(W, mode=0x182),
    'save-mode-502': dict(W, mode=0x502),
    # exe's blocking read [g_pBaldurChitin+0x488E] == 1 zeroes the reply
    'blocking': dict(W, blocking=1),
    # no area-transition permission zeroes the reply
    'perm-fail': dict(W, getperm=0),
    # host-permitted dialog open: bl = 0, no transition
    'host-dialog': dict(W, dialog=1),
    # guard bails: empty stream, FALSE
    'closed': dict(W, open=0),
    'not-host': dict(W, host=0),
    # edge wire: empty area string, negative ids, max id
    'wire-edge': dict(W, area=b'', pid=-2, oid=-3, pid2=-4, oid2=-5,
                      msgFrom=-6, charId=0x7FFFFFFF),
}
