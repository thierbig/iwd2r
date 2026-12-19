"""0x425C10 CBaldurChitin::OnMultiplayerPlayerJoin(PLAYER_ID, CString&) -> void.

The join notification's nightmare-mode broadcast (survey row; ours
src/CBaldurChitin.cpp:2082).  Listing 0x425c10..0x425c9c (exe, SEH
prologue + unwind verified) vs ours 0x48f190..0x48f20b:

    gate 1: open                            (exe) byte [g_pChitin+0x1032]
                                            INLINED at 0x424c2c vs ours
                                            REAL CNetwork::GetSessionOpen
                                            0x6ad490 (ILTED) on the
                                            cNetwork embed (+0x952) --
                                            one-sided inline_ok, VALUE
                                            pinned by rets mirroring the
                                            planted byte (c424180 rule)
    gate 2: hosting                         (exe) byte [g_pChitin+0x1033]
                                            INLINED (net+0x6E1
                                            m_bIsHost) vs ours REAL
                                            GetSessionHosting 0x6ad440 --
                                            ours-only inline_ok
    if (m_pObjectGame)                      [this+0x1C54] BOTH sides
        m_pObjectGame->m_bAnotherPlayer     byte [objgame+0x1B94]=1
        JoinedGame = TRUE                   BOTH sides -- the recorded
                                            write lane compares UNMASKED
    tmp = CString(sPlayerName)              copy ctor (exe 0x7fc98f /
                                            ours 0x8fddf0): receiver =
                                            the stack temp slot --
                                            DIFFERENT frames (exe SEH
                                            vs ours ebp) -> lane masked;
                                            arg = sPlayerName (planted
                                            blk, comparable)
    GetBaldurMessage().VersionServer(tmp)   exe CALL 0x425ca0 once vs
                                            ours CALL 0x48cd50; exe
                                            second access is an INLINED
                                            lea [g_pBaldurChitin+0x4888]
                                            at 0x425c7d vs ours second
                                            CALL -- decomposition drift,
                                            inline_ok (c4c7560 rule)
    GetBaldurMessage().                     exe pushes esi = the
        SendSettingsNightmareMode(          ORIGINAL ref (param is
        sPlayerName)                        ABVCString -- NO temp);
                                            ours identical push esi

THE ONE DRIFT: exe embeds m_cBaldurMessage at CBaldurChitin+0x4888, ours
at +0x48AC (the row-15 SetProgressBar +0x24 drift, layout-asserted live).
It is never read or written by the body -- it only appears as the
VersionServer/SendSettingsNightmareMode RECEIVER (blk-relative lane
0x4888 vs 0x48AC) -> receivers masked [0] with the drift asserted live
in build() (c4297c0 receiver-mask rule).  Everything else the body
touches (m_pObjectGame 0x1C54, CInfGame+0x1B94, gates 0x1032/0x1033)
matches exe exactly and compares unmasked.

Dropped lane: playerID is never read on either side (exe's [esp+4] and
ours' [ebp+8] are both dead).

Comparison surface = stub stream + the unmasked objgame write lane +
the unmasked sPlayerName lanes on ctor/send.  No loops, no flips needed.

Plants: gchitin/gbaldur pointers (exe 0x8CF6D8/0x8CF6DC, live-asserted
map symbols), gate bytes, m_pObjectGame (NULL or an objgame blk), a fake
CString object at cstr+0x10/0x40 (never dereferenced -- ctor stubbed).

Expected verdicts: all five sets EQUAL -- same stub stream, same write
lanes, no other stores anywhere on either side.
"""

import struct
from pathlib import Path

# exe side: frozen offsets.  ours side: asserted live in build().
OBJGAME_REL = 0x1C54     # CBaldurChitin::m_pObjectGame (matches ours)
JOINED_REL = 0x1B94      # CInfGame::m_bAnotherPlayerJoinedGame (matches)
EXE_HBM_REL = 0x4888     # CBaldurChitin::m_cBaldurMessage (exe)
GUARD_OPEN = 0x1032      # net-rel +0x6E0 m_bConnectionEstablished
GUARD_HOST = 0x1033      # net-rel +0x6E1 m_bIsHost

CASE = {
    'name': 'CBaldurChitin::OnMultiplayerPlayerJoin',
    'short': 'OnMultiplayerPlayerJoin',
    'exe': 0x425C10,
    'ours': ('map', '?OnMultiplayerPlayerJoin@CBaldurChitin@@UAEXIABVCString@@@Z'),
    'convention': 'thiscall',
    'this_class': 'CBaldurChitin',
    'this_size': 0x1D00,   # only touched offsets need coverage (m_pObjectGame)
    'members': (),
    'field_mapped': False,
    'returns': 'void',   # exe exits holding a gate-byte load; ours a ret
    'extra': {
        'gchitin': 0x8CF6D8,
        'gchitin_ours': ('map', '?g_pChitin@@3PAVCChitin@@A'),
        'gbaldur': 0x8CF6DC,
        'gbaldur_ours': ('map', '?g_pBaldurChitin@@3PAVCBaldurChitin@@A'),
        'gbm': 0x425CA0,
        'gbm_ours': ('map', '?GetBaldurMessage@CBaldurChitin@@QAEPAVCBaldurMessage@@XZ'),
        'ctor': 0x7FC98F,
        'ctor_ours': ('map', '??0CString@@QAE@ABV0@@Z'),
        'version': 0x43BD00,
        'version_ours': ('map', '?VersionServer@CBaldurMessage@@QAEEVCString@@@Z'),
        'send': 0x43D3D0,
        'send_ours': ('map', '?SendSettingsNightmareMode@CBaldurMessage@@QAEHABVCString@@@Z'),
        # ours-only: exe inlines both gate byte compares
        'sess_ours': ('map', '?GetSessionOpen@CNetwork@@QAEEXZ'),
        'host_ours': ('map', '?GetSessionHosting@CNetwork@@QAEEXZ'),
    },
}


def build(side, inp, pe, addrs, ctx):
    from machine import BLK_LO, BLK_PTR, Machine, blk_alloc
    a = lambda n: addrs[n if side == 'orig' else n + '_ours']
    pdb = Path(pe.path).with_suffix('.pdb')

    our_hbm = None
    if side == 'ours':
        import layout
        bc = layout.our_offsets(pdb, 'CBaldurChitin')
        assert bc['m_pObjectGame'][0] == OBJGAME_REL
        our_hbm = bc['m_cBaldurMessage'][0]   # 0x48AC vs exe 0x4888 (drift)
        assert layout.our_offsets(pdb, 'CInfGame')[
            'm_bAnotherPlayerJoinedGame'][0] == JOINED_REL
        net_rel = layout.our_offsets(pdb, 'CChitin')['cNetwork'][0]
        net = layout.our_offsets(pdb, 'CNetwork')
        assert net_rel + net['m_bConnectionEstablished'][0] == GUARD_OPEN
        assert net_rel + net['m_bIsHost'][0] == GUARD_HOST

    BLK_PTR[0] = BLK_LO
    size = max(CASE['this_size'], ctx.get('our_end') or 0)
    this = blk_alloc(size)
    chitin = blk_alloc(0x1040)
    objgame = blk_alloc(0x1BA0)
    cstr = blk_alloc(0x50)
    pid = blk_alloc(4)
    m = Machine(side, pe, addrs['orig' if side == 'orig' else 'ours'],
                CASE['convention'], this, size,
                [('playerID', pid, 4, 'val'),
                 ('sPlayerName', cstr + inp['cstr'], 4, 'val')])
    m.set_arg('playerID', 0, struct.pack('<I', 0x2211))

    # -- plants ------------------------------------------------------------
    m.uc.mem_write(a('gchitin'), struct.pack('<I', chitin))
    m.uc.mem_write(a('gbaldur'), struct.pack('<I', this))
    m.uc.mem_write(chitin + GUARD_OPEN, struct.pack('<B', inp['open']))
    m.uc.mem_write(chitin + GUARD_HOST, struct.pack('<B', inp['host']))
    m.uc.mem_write(this + OBJGAME_REL,
                   struct.pack('<I', objgame if inp['haveobj'] else 0))
    m.uc.mem_write(objgame + JOINED_REL, struct.pack('<B', 0))

    # -- stubs -------------------------------------------------------------
    m.add_stub({'name': 'CNetwork::GetSessionOpen', 'kind': 'code',
                'addr': addrs['sess_ours'], 'conv': 'thiscall', 'nargs': 0,
                'pop': 0, 'arg_masks': [0], 'rets': [inp['open']],
                'inline_ok': True})
    m.add_stub({'name': 'CNetwork::GetSessionHosting', 'kind': 'code',
                'addr': addrs['host_ours'], 'conv': 'thiscall', 'nargs': 0,
                'pop': 0, 'arg_masks': [0], 'rets': [inp['host']],
                'inline_ok': True})
    # exe calls gbm ONCE + inlines the lea; ours calls it TWICE --
    # count asymmetry tolerated (decomposition drift); receiver `this`
    # = baldur blk both sides, rets carry each side's embed address.
    gbm_ret = this + (EXE_HBM_REL if side == 'orig' else our_hbm)
    m.add_stub({'name': 'CBaldurChitin::GetBaldurMessage', 'kind': 'code',
                'addr': a('gbm'), 'conv': 'thiscall', 'nargs': 0, 'pop': 0,
                'rets': [gbm_ret, gbm_ret], 'inline_ok': True})
    m.add_stub({'name': 'CString::CString(const CString&)', 'kind': 'code',
                'addr': a('ctor'), 'conv': 'thiscall', 'nargs': 1, 'pop': 4,
                'arg_masks': [0, None], 'default': {'ret': 0}})
    # receivers masked: exe this+0x4888 vs ours this+0x48AC (the drift);
    # VersionServer's temp arg masked (stack lane, different frames)
    m.add_stub({'name': 'CBaldurMessage::VersionServer', 'kind': 'code',
                'addr': a('version'), 'conv': 'thiscall', 'nargs': 1,
                'pop': 4, 'arg_masks': [0, 0], 'default': {'ret': 0}})
    m.add_stub({'name': 'CBaldurMessage::SendSettingsNightmareMode',
                'kind': 'code', 'addr': a('send'), 'conv': 'thiscall',
                'nargs': 1, 'pop': 4, 'arg_masks': [0, None],
                'default': {'ret': 0}})
    return m


W = dict(open=0, host=0, haveobj=False, cstr=0x10)

SETS = {
    # gate 1 fails: sess only, no write, no bm calls
    'closed': dict(W),
    # gate 2 fails: host called, returns 0, stop
    'open-nothost': dict(W, open=1),
    # both gates pass, m_pObjectGame NULL: NULL-guard pin, full bm stream
    'open-host-null': dict(W, open=1, host=1),
    # full path: objgame write lane [objgame+0x1B94]=1 recorded both sides
    'full': dict(W, open=1, host=1, haveobj=True),
    # full path with the CString at a different blk lane (arg flow-through)
    'full-alt-cstr': dict(W, open=1, host=1, haveobj=True, cstr=0x40),
}
