"""0x435470 CBaldurMessage::OnMapWorldCancelRequest(nMsgFrom, pData, dwSize)
-> BOOLEAN (evidence 435470.md; ours src/CMessage.cpp:6496).

Host cancels the world map (survey row 20) -- same gate/dispatch shape
as 0x437390 with the world-map active-engine guard:

    HOST gate: [chitin+0x1032] != 0 AND [chitin+0x1033] != 0, else
        FALSE (exe 0x435475/0x43547f real byte reads both sides --
        c4352a0 rule).
    guard: [gbchitin+0x3C4] (pActiveEngine, CWarp*) ==
        [gbchitin+0x1C9C] (m_pEngineWorldMap), exe 0x43548e/0x435494
        cmp.  Unequal -> TRUE with ZERO calls (the s13-journal-guard
        shape from c4282c0).
    active arm, in order (exe 0x43549c-0x4354cd):
        1. SendMapWorldAnnounceStatus(0,0,0) -- direct call 0x4354E0,
           THREE pushes, ecx never set (callee ret 0xc at 0x4355cf);
           ours calls its own member with this in ecx -- receiver
           arg-masked 0, the three (0,0,0) args compared FULL.
        2. StopWorldMap(FALSE) -- ecx=[gbchitin+0x1C9C], push 0,
           call 0x69C9E0 (ret 4); receiver+arg compared FULL.
        3. SelectEngine(m_pEngineWorld) -- VIRTUAL: ecx=pActiveEngine,
           `call [vt+0x2C]` (exe 0x4354cd) -- synthetic vtable page
           V (c4282c0 shape): every engine object gets vptr=V, V+0x2C
           = the side's CWarp::SelectEngine (exe 0x7B5530 per
           c427990; ours map ?SelectEngine@CWarp@@UAEXPAV1@@Z --
           ours slot is 0x2C too, CBaldurEngine.h:168 `/* 002C */`).
    return TRUE (bails FALSE).  nMsgFrom/pData/dwSize never read
    either side; no memory writes either side.

No CString, no watched lanes.  Layout asserted against ours' PDB per
side (guards 0x1032/0x1033, pActiveEngine 0x3C4, m_pEngineWorld
0x1C88, m_pEngineWorldMap 0x1C9C); exe constants frozen from the
listing.

Expected verdicts: all four sets EQUAL -- no DIFF/ERROR tolerated.
"""

import struct
from pathlib import Path

NET_REL = 0x952          # CChitin::cNetwork
GUARD_OPEN = 0x1032      # + CNetwork::m_bConnectionEstablished
GUARD_HOST = 0x1033      # + CNetwork::m_bIsHost
ACTENGINE = 0x3C4        # CChitin::pActiveEngine (CWarp*)
ENGINE_WORLD = 0x1C88    # CBaldurChitin::m_pEngineWorld
ENGINE_WORLDMAP = 0x1C9C  # CBaldurChitin::m_pEngineWorldMap

CASE = {
    'name': 'CBaldurMessage::OnMapWorldCancelRequest',
    'short': 'OnMapWorldCancelRequest',
    'exe': 0x435470,
    'ours': ('map', '?OnMapWorldCancelRequest@CBaldurMessage@@QAEEHPAEI@Z'),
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
        'smwas_ours': ('map',
                       '?SendMapWorldAnnounceStatus@CBaldurMessage@@QAEEEIH@Z'),
        'stopwm_ours': ('map', '?StopWorldMap@CScreenWorldMap@@QAEXE@Z'),
        'seleng_ours': ('map', '?SelectEngine@CWarp@@UAEXPAV1@@Z'),
    },
}

CASE['extra']['smwas'] = 0x4354E0    # CBaldurMessage::SendMapWorldAnnounceStatus
CASE['extra']['stopwm'] = 0x69C9E0   # CScreenWorldMap::StopWorldMap
CASE['extra']['seleng'] = 0x7B5530   # CWarp::SelectEngine (c427990)


def build(side, inp, pe, addrs, ctx):
    from machine import BLK_LO, BLK_PTR, Machine, blk_alloc
    a = lambda n: addrs[n if side == 'orig' else n + '_ours']
    pdb = Path(pe.path).with_suffix('.pdb')

    if side == 'ours':
        import layout
        net = layout.our_offsets(pdb, 'CNetwork')
        ch = layout.our_offsets(pdb, 'CChitin')
        bc = layout.our_offsets(pdb, 'CBaldurChitin')
        net_rel = ch['cNetwork'][0]
        assert net_rel == NET_REL
        assert net_rel + net['m_bConnectionEstablished'][0] == GUARD_OPEN
        assert net_rel + net['m_bIsHost'][0] == GUARD_HOST
        assert ch['pActiveEngine'][0] == ACTENGINE
        assert bc['m_pEngineWorld'][0] == ENGINE_WORLD
        assert bc['m_pEngineWorldMap'][0] == ENGINE_WORLDMAP

    BLK_PTR[0] = BLK_LO
    # synthetic vtable page FIRST (identical address both sides,
    # c4282c0 rule); ONE chitin blob for BOTH globals
    vpage = blk_alloc(0x100)
    chitin = blk_alloc(0x2000)
    eng = blk_alloc(0x40)
    wm = blk_alloc(0x40)
    world = blk_alloc(0x40)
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
    m.uc.mem_write(a('gchitin'), struct.pack('<I', chitin))
    m.uc.mem_write(a('gbchitin'), struct.pack('<I', chitin))
    m.uc.mem_write(chitin + GUARD_OPEN, struct.pack('<B', inp['open']))
    m.uc.mem_write(chitin + GUARD_HOST, struct.pack('<B', inp['host']))
    m.uc.mem_write(chitin + ENGINE_WORLD, struct.pack('<I', world))
    m.uc.mem_write(chitin + ENGINE_WORLDMAP, struct.pack('<I', wm))
    # guard set: the world map engine IS active; else an unrelated engine
    active = wm if inp['active'] == 'wm' else eng
    m.uc.mem_write(chitin + ACTENGINE, struct.pack('<I', active))
    # vptr plants + slot 0x2C = the side's CWarp::SelectEngine
    for obj in (eng, wm, world):
        m.uc.mem_write(obj, struct.pack('<I', vpage))
    m.uc.mem_write(vpage + 0x2C, struct.pack('<I', a('seleng')))

    # -- stubs --------------------------------------------------------------
    # exe calls it with three pushes and NO ecx (0x4354a2, callee
    # ret 0xc at 0x4355cf); ours passes this in ecx -> receiver masked
    m.add_stub({'name': 'CBaldurMessage::SendMapWorldAnnounceStatus',
                'kind': 'code', 'addr': a('smwas'), 'conv': 'thiscall',
                'nargs': 3, 'pop': 12,
                'arg_masks': [0, None, None, None],
                'default': {'ret': 0}})
    m.add_stub({'name': 'CScreenWorldMap::StopWorldMap',
                'kind': 'code', 'addr': a('stopwm'), 'conv': 'thiscall',
                'nargs': 1, 'pop': 4, 'arg_masks': [None, None],
                'default': {'ret': 0}})
    m.add_stub({'name': 'CWarp::SelectEngine',
                'kind': 'code', 'addr': a('seleng'), 'conv': 'thiscall',
                'nargs': 1, 'pop': 4, 'arg_masks': [None, None],
                'default': {'ret': 0}})
    return m


W = dict(open=1, host=1, nmsgfrom=1, dwsize=8, active='eng')

SETS = {
    # session closed -> FALSE, no calls
    'closed': dict(W, open=0),
    # not host -> FALSE (host-side handler)
    'not-host': dict(W, host=0),
    # world map NOT the active engine -> TRUE, zero calls
    'idle': dict(W, active='eng'),
    # world map IS active -> SendStatus + StopWorldMap + SelectEngine(world)
    'active': dict(W, active='wm'),
}
