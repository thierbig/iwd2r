"""0x436610 CBaldurMessage::OnRestAnnounce(nMsgFrom, pData, dwSize)
-> BOOLEAN.

The client-side rest-announce receiver (survey row 30; ours
src/CMessage.cpp:6862, evidence docs/evidence/436610.md) -- the
0x436440 shape's client twin:

    CLIENT gate (inverse of the host receiver's): [chitin+0x1032] != 0
        AND [chitin+0x1033] != 1, else FALSE -- both byte reads REAL
        both sides (ours' accessors are the real out-of-line pure
        one-liners, no stubs, c4352a0 rule).
    payload: nHP = dword [pData+3], bRenting = pData[7], heal byte =
        pData[8].  The exe reads the offset through the
        SPEC_MSG_HEADER_LENGTH image global [0x85E670] (0x43662f,
        asserted == 3 live off the image, so ours' literal 3 is the
        same read); ours uses the literal.  Reads only.
    CInfGame::m_bHealPartyOnRest (STATIC, exe 0x8E7524 dword writes at
        0x43664f/0x43666f; ours static BOOL via map) = heal byte for
        the call, cleared after -- REAL writes both sides, proven by
        the write ledger + final state (image lane would only see the
        cleared 0).
    m_bInOnRestAnnounce: MEMBER at this+2 (exe byte writes at
        0x436655/0x43666a; ours pinned /* 0002 */ BOOLEAN,
        CMessage.h:517, offset asserted live) set TRUE around the call
        -- REAL writes both sides.
    dispatch: GetObjectGame inlined on the exe ([gbchitin+0x1c54] at
        0x43665f); ours calls its real one-liner (ours-only inline_ok
        stub retting the planted infgame, c436440 pattern), then
        RestParty(nHP, bRenting) -- stubbed both sides (exe 0x5C1160 /
        ours map), receiver = the infgame blob (compared), nHP
        compared full, bRenting compared LOW BYTE ONLY
        (arg_masks [None, None, 0xFF]): the exe reuses the dead pData
        stack slot for its byte store + dword reload (0x436643
        mov [esp+0x10],dl / 0x436649 mov eax,[esp+0x10]), so its
        pushed bRenting carries pData's upper 24 bits -- fixture
        residue on the exe side, masked.
    return TRUE (bails FALSE).  nMsgFrom/dwSize never read either
        side.

No CString, no watched lanes.  Layout asserted against ours' PDB per
side (guards 0x1032/0x1033, m_pObjectGame 0x1C54, m_bInOnRestAnnounce
2); exe constants frozen from the listing.

Expected verdicts: all five sets EQUAL or EQUAL(state) -- no
DIFF/ERROR tolerated.
"""

import struct
from pathlib import Path

# exe side: frozen offsets.  ours side: asserted live in build().
NET_REL = 0x952          # CChitin::cNetwork
GUARD_OPEN = 0x1032      # + CNetwork::m_bConnectionEstablished
GUARD_HOST = 0x1033      # + CNetwork::m_bIsHost
OBJGAME_REL = 0x1C54     # CBaldurChitin::m_pObjectGame
IN_REST_REL = 0x2        # CBaldurMessage::m_bInOnRestAnnounce (byte)
HEAL_STATIC = 0x8E7524   # CInfGame::m_bHealPartyOnRest (dword, exe image)
HDRLEN = 0x85E670        # CNetwork::SPEC_MSG_HEADER_LENGTH (dword == 3)

CASE = {
    'name': 'CBaldurMessage::OnRestAnnounce',
    'short': 'OnRestAnnounce',
    'exe': 0x436610,
    'ours': ('map', '?OnRestAnnounce@CBaldurMessage@@QAEEHPAEI@Z'),
    'convention': 'thiscall',
    'this_class': 'CBaldurMessage',
    'this_size': 0x9C,
    'members': (),
    'field_mapped': False,
    'returns': 'u8',
    'image': [],
    'extra': {
        'gchitin': 0x8CF6D8,
        'gchitin_ours': ('map', '?g_pChitin@@3PAVCChitin@@A'),
        'gbchitin': 0x8CF6DC,
        'gbchitin_ours': ('map', '?g_pBaldurChitin@@3PAVCBaldurChitin@@A'),
        'objgame_ours': ('map',
                         '?GetObjectGame@CBaldurChitin@@QAEPAVCInfGame@@XZ'),
        'restp_ours': ('map', '?RestParty@CInfGame@@QAEEHE@Z'),
        'heal_ours': ('map', '?m_bHealPartyOnRest@CInfGame@@2HA'),
    },
}

CASE['extra']['restp'] = 0x5C1160    # CInfGame::RestParty


def build(side, inp, pe, addrs, ctx):
    from machine import BLK_LO, BLK_PTR, Machine, blk_alloc
    a = lambda n: addrs[n if side == 'orig' else n + '_ours']
    pdb = Path(pe.path).with_suffix('.pdb')

    if side == 'ours':
        import layout
        net = layout.our_offsets(pdb, 'CNetwork')
        ch = layout.our_offsets(pdb, 'CChitin')
        bc = layout.our_offsets(pdb, 'CBaldurChitin')
        bm = layout.our_offsets(pdb, 'CBaldurMessage')
        net_rel = ch['cNetwork'][0]
        assert net_rel == NET_REL
        assert net_rel + net['m_bConnectionEstablished'][0] == GUARD_OPEN
        assert net_rel + net['m_bIsHost'][0] == GUARD_HOST
        assert bc['m_pObjectGame'][0] == OBJGAME_REL
        assert bm['m_bInOnRestAnnounce'][0] == IN_REST_REL

    BLK_PTR[0] = BLK_LO
    # ONE chitin blob for BOTH globals (CBaldurChitin IS-A CChitin,
    # c436b60/c436ef0 pattern) covering the guards and the m_pObjectGame
    # slot; infgame for the inlined GetObjectGame target; body spans
    # +3/+7/+8
    infgame = blk_alloc(0x4400)
    chitin = blk_alloc(0x1C90)
    body = blk_alloc(0x10)
    msgblk = blk_alloc(4)
    idblk = blk_alloc(4)
    dszblk = blk_alloc(4)
    size = max(CASE['this_size'], ctx.get('our_end') or 0)
    this = blk_alloc(size)
    m = Machine(side, pe, addrs['orig' if side == 'orig' else 'ours'],
                CASE['convention'], this, size,
                [('nMsgFrom', idblk, 4, 'val'),
                 ('pData', msgblk, 4, 'val'),
                 ('dwSize', dszblk, 4, 'val')])

    # -- plants -------------------------------------------------------------
    m.set_arg('nMsgFrom', 0, struct.pack('<i', inp['nmsgfrom']))
    m.set_arg('pData', 0, struct.pack('<I', body))
    m.set_arg('dwSize', 0, struct.pack('<I', inp['dwsize']))
    m.uc.mem_write(body + 3, struct.pack('<i', inp['nhp']))
    m.uc.mem_write(body + 7, struct.pack('<BB', inp['renting'], inp['heal']))
    m.uc.mem_write(a('gchitin'), struct.pack('<I', chitin))
    m.uc.mem_write(a('gbchitin'), struct.pack('<I', chitin))
    m.uc.mem_write(chitin + GUARD_OPEN, struct.pack('<B', inp['open']))
    m.uc.mem_write(chitin + GUARD_HOST, struct.pack('<B', inp['host']))
    m.uc.mem_write(chitin + OBJGAME_REL, struct.pack('<I', infgame))
    # context: the exe derives the payload offsets from this image global
    # (0x43662f); ours hardcodes the same value -- assert the mapped image
    # really holds 3 (c4361d0/c436b60 rule)
    if side == 'orig':
        assert m.uc.mem_read(HDRLEN, 4) == struct.pack('<I', 3)

    # -- stubs --------------------------------------------------------------
    # ours-only: the exe inlines the m_pObjectGame slot read (0x43665f),
    # ours calls its real one-liner -- ret the planted infgame so EVERY
    # call lands there ('default', not 'rets': no CSE across the real call)
    if side == 'ours':
        m.add_stub({'name': 'CBaldurChitin::GetObjectGame', 'kind': 'code',
                    'addr': a('objgame'), 'conv': 'thiscall', 'nargs': 0,
                    'pop': 0, 'arg_masks': [0],
                    'default': {'ret': infgame}, 'inline_ok': True})
    # RestParty(nHP, bRenting): receiver (infgame) + nHP compared full;
    # bRenting low byte only -- exe reloads it dword-wide from the dead
    # pData stack slot (0x436643/0x436649), upper bits are fixture residue
    m.add_stub({'name': 'CInfGame::RestParty', 'kind': 'code',
                'addr': a('restp'), 'conv': 'thiscall', 'nargs': 2,
                'pop': 8, 'arg_masks': [None, None, 0xFF],
                'default': {'ret': 0}})
    return m


W = dict(open=1, host=0, nmsgfrom=1, dwsize=12, nhp=2, renting=0, heal=0)

SETS = {
    # session closed -> FALSE, nothing else touched
    'closed': dict(W, open=0),
    # hosting -> FALSE (client-side receiver)
    'not-host': dict(W, host=1),
    # plain announce: heal=0, RestParty(nHP, 0), flag set+cleared
    'heal-0': dict(W),
    # heal byte 1: static carries 1 across the RestParty call, cleared after
    'heal-1': dict(W, heal=1),
    # renting + higher nHP exercise both stub args
    'renting-nhp': dict(W, renting=1, nhp=7, heal=1),
}
