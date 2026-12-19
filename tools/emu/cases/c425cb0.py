"""Differential emu case for exe 0x425CB0 CBaldurChitin::OnMultiplayerPlayerVisible.

Body (exe listing 0x425cb0..0x425d0d): load g_pChitin [0x8cf6d8], gate on
the session flags -- the exe INLINES the two getters as byte reads at
g_pChitin+0x1032/+0x1033 (cNetwork is at CChitin+0x952, so those are
cNetwork+0x6e0/+0x6e1); ours calls the real GetSessionOpen/GetSessionHosting
(0x48f3f0 ILT thunks 0x40eeb7/0x418b51) -- stubbed ours-only with
inline_ok=True and rets carrying the same flags, so the streams stay
comparable while the flag VALUES are pinned identically.  Then the
m_pObjectGame NULL gate (this+0x1C54 both sides: exe 0x425ccc, ours
0x48f420), FindPlayerLocationByID(playerID, FALSE) on cNetwork
(exe 0x7A7320 direct / ours ILT 0x403eef -> real 0x6ad080, receiver
g_pChitin+0x952 both sides) stubbed with rets = inp['nslot'] and the
playerID arg lane recorded, the CMultiplayerSettings::MAX_PLAYERS byte
bound (exe 0x84D59C / ours ?MAX_PLAYERS@CMultiplayerSettings@@2EB, both
planted 6), and finally ResetPermissionsForPlayer(nSlot, FALSE) on
m_pObjectGame+0x1BB2 (exe 0x518220 / ours 0x6a9620, receiver masked,
nSlot arg lane recorded -- pins the Find-ret -> Reset-arg flow).

Expected verdicts: all seven sets EQUAL -- same stub stream and recorded
arg lanes; no non-stack writes on either side (flags live in the stubs /
planted bytes, nSlot flows through registers).
"""

import struct
from pathlib import Path

# exe side: frozen offsets.  ours side: m_pObjectGame asserted live.
EXE_GCHITIN = 0x8CF6D8   # g_pChitin
EXE_OPEN_REL = 0x1032    # inlined CNetwork::GetSessionOpen byte
EXE_HOST_REL = 0x1033    # inlined CNetwork::GetSessionHosting byte
EXE_CNET_REL = 0x952     # CChitin::cNetwork
EXE_OBJG_REL = 0x1C54    # CBaldurChitin::m_pObjectGame
EXE_MAXP = 0x84D59C      # CMultiplayerSettings::MAX_PLAYERS (byte read)

CASE = {
    'name': 'CBaldurChitin::OnMultiplayerPlayerVisible',
    'short': 'CBaldurChitin-OnMultiplayerPlayerVisible',
    'exe': 0x425CB0,
    'ours': ('map', '?OnMultiplayerPlayerVisible@CBaldurChitin@@UAEXI@Z'),
    'convention': 'thiscall',
    'this_class': 'CBaldurChitin',
    'this_size': 0x1D00,
    'members': (),
    'field_mapped': False,
    'returns': 'void',
    'extra': {
        'gchitin': EXE_GCHITIN,
        'gchitin_ours': ('map', '?g_pChitin@@3PAVCChitin@@A'),
        'find': 0x7A7320,
        'find_ours': ('map', '?FindPlayerLocationByID@CNetwork@@QAEHIE@Z'),
        'reset': 0x518220,
        'reset_ours': ('map', '?ResetPermissionsForPlayer@CMultiplayerSettings@@QAEXHE@Z'),
        'getopen_ours': ('map', '?GetSessionOpen@CNetwork@@QAEEXZ'),
        'gethost_ours': ('map', '?GetSessionHosting@CNetwork@@QAEEXZ'),
        'maxp': EXE_MAXP,
        'maxp_ours': ('map', '?MAX_PLAYERS@CMultiplayerSettings@@2EB'),
    },
}


def build(side, inp, pe, addrs, ctx):
    from machine import BLK_LO, BLK_PTR, Machine, blk_alloc
    a = lambda n: addrs[n if side == 'orig' else n + '_ours']
    pdb = Path(pe.path).with_suffix('.pdb')

    obj_rel = EXE_OBJG_REL
    if side == 'ours':
        import layout
        obj_rel = layout.our_offsets(pdb, 'CBaldurChitin')['m_pObjectGame'][0]

    BLK_PTR[0] = BLK_LO
    size = max(CASE['this_size'], ctx.get('our_end') or 0)
    this = blk_alloc(size)
    chitin = blk_alloc(0x1100)
    objgame = blk_alloc(0x40)
    pid = blk_alloc(4)
    m = Machine(side, pe, addrs['orig' if side == 'orig' else 'ours'],
                CASE['convention'], this, size,
                [('playerID', pid, 4, 'val')])
    m.set_arg('playerID', 0, struct.pack('<I', inp['pid']))

    # -- plants ------------------------------------------------------------
    m.uc.mem_write(a('gchitin'), struct.pack('<I', chitin))
    if side == 'orig':
        # exe inlines the session-flag byte reads; ours calls the getters
        m.uc.mem_write(chitin + EXE_OPEN_REL, struct.pack('<B', inp['open']))
        m.uc.mem_write(chitin + EXE_HOST_REL, struct.pack('<B', inp['host']))
    m.uc.mem_write(this + obj_rel,
                   struct.pack('<I', objgame if inp['haveobj'] else 0))
    m.uc.mem_write(a('maxp'), struct.pack('<B', 6))

    # -- stubs -------------------------------------------------------------
    if side == 'ours':
        m.add_stub({'name': 'CNetwork::GetSessionOpen', 'kind': 'code',
                    'addr': a('getopen'), 'conv': 'thiscall', 'nargs': 0,
                    'pop': 0, 'arg_masks': [0], 'rets': [inp['open']],
                    'inline_ok': True})
        m.add_stub({'name': 'CNetwork::GetSessionHosting', 'kind': 'code',
                    'addr': a('gethost'), 'conv': 'thiscall', 'nargs': 0,
                    'pop': 0, 'arg_masks': [0], 'rets': [inp['host']],
                    'inline_ok': True})
    m.add_stub({'name': 'CNetwork::FindPlayerLocationByID', 'kind': 'code',
                'addr': a('find'), 'conv': 'thiscall', 'nargs': 2,
                'pop': 8, 'arg_masks': [0, None, 0],
                'rets': [inp['nslot']]})
    m.add_stub({'name': 'CMultiplayerSettings::ResetPermissionsForPlayer',
                'kind': 'code', 'addr': a('reset'), 'conv': 'thiscall',
                'nargs': 2, 'pop': 8, 'arg_masks': [0, None, 0],
                'default': {'ret': 0}})
    return m


W = dict(pid=2, open=1, host=1, haveobj=True, nslot=3)

SETS = {
    # full path: both flags up, slot 3 -> Reset(3, FALSE) fires
    'host-open-hit': dict(W),
    # different pid/slot: flow-through on the recorded arg lanes
    'alt-hit': dict(W, pid=5, nslot=0),
    # slot == MAX_PLAYERS: boundary, Find fires, Reset does not
    'slot-max-edge': dict(W, pid=1, nslot=6),
    # slot negative: js tail, no Reset
    'slot-neg': dict(W, pid=3, nslot=-1),
    # session not open: no calls at all
    'not-open': dict(W, pid=2, open=0, nslot=4),
    # open but not hosting: no calls at all
    'not-hosting': dict(W, pid=2, host=0, nslot=4),
    # m_pObjectGame NULL: gates out before Find
    'null-objgame': dict(W, pid=2, haveobj=False, nslot=4),
}
