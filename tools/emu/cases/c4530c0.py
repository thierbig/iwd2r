"""0x4530C0 CGameObject::InControl() -> BOOLEAN.

Multiplayer ownership check (exe listing 0x4530c0-0x4530e1):
[g_pChitin]+0x96e (CChitin::cNetwork + 0x1c m_nServiceProvider, the
inlined CNetwork::GetServiceProvider) == 0 -> TRUE (0x4530de mov al,1);
else TRUE iff [chitin]+0x104c (cNetwork+0x6fa m_idLocalPlayer) ==
[this+0x62] m_remotePlayerID -- the 0x4530d8 neg/sbb/inc chain is the
VC6 equality boolean.  ours (src/CGameObject.cpp:652) states the same
two compares; the only shape difference is that ours CALLS the
out-of-line ?GetServiceProvider@CNetwork@@QAEHXZ (0x452b40,
src/CNetwork.cpp:2832) where the exe inlined its 2-instruction body --
watched real on the ours side with inline_ok so the call-shape
asymmetry leaves the compared streams while its real read of the
planted m_nServiceProvider stays in play.  Layout is live-resolved
ours-side and fold-asserted to the exe absolute offsets (c43b680
precedent).  `this` is only touched at +0x62.
"""

import struct
from pathlib import Path

EXE_G_CHITIN = 0x8CF6D8        # g_pChitin
EXE_NET_REL = 0x952            # CChitin::cNetwork (exe absolute fold)
EXE_NET_SP = 0x96E             # CNetwork::m_nServiceProvider
EXE_NET_ID = 0x104C            # CNetwork::m_idLocalPlayer

CASE = {
    'name': 'CGameObject::InControl',
    'short': 'single-player shortcut vs remote-player-id equality',
    'exe': 0x4530C0,
    'ours': 'CGameObject::InControl',
    'convention': 'thiscall',
    'this_class': 'CGameObject',
    'this_size': 0x6E,
    'members': ('m_remotePlayerID',),
    'field_mapped': False,
    'extra': {
        'chitin_orig': EXE_G_CHITIN,
        'chitin_ours': ('map', '?g_pChitin@@3PAVCChitin@@A'),
        'gsp_ours': ('map', '?GetServiceProvider@CNetwork@@QAEHXZ'),
    },
    'returns': 'u8',
}


def build(side, inp, pe, addrs, ctx):
    from machine import BLK_LO, BLK_PTR, Machine, blk_alloc
    BLK_PTR[0] = BLK_LO
    off = ctx['off'][side]
    this = blk_alloc(CASE['this_size'])
    chitin = blk_alloc(0x2000)     # spans cNetwork 0x952 .. 0x104c+4
    m = Machine(side, pe, addrs[side], 'thiscall', this, CASE['this_size'], [])

    sp_off, id_off = EXE_NET_SP, EXE_NET_ID
    if side == 'ours':
        import layout
        pdb = Path(pe.path).with_suffix('.pdb')
        net_rel = layout.our_offsets(pdb, 'CChitin')['cNetwork'][0]
        net = layout.our_offsets(pdb, 'CNetwork')
        sp_off = net_rel + net['m_nServiceProvider'][0]
        id_off = net_rel + net['m_idLocalPlayer'][0]
        assert sp_off == EXE_NET_SP, hex(sp_off)
        assert id_off == EXE_NET_ID, hex(id_off)
        # ours reads the provider through the real out-of-line body; the
        # exe inlined it, so drop the call from the compared sequence
        m.add_watch({'name': 'CNetwork::GetServiceProvider',
                     'addr': addrs['gsp_ours'], 'conv': 'thiscall',
                     'nargs': 0, 'inline_ok': True})

    m.uc.mem_write(addrs['chitin_' + side], struct.pack('<I', chitin))
    m.uc.mem_write(chitin + sp_off, struct.pack('<i', inp['sp']))
    m.uc.mem_write(chitin + id_off, struct.pack('<I', inp['local']))
    m.set_this(off['m_remotePlayerID'], struct.pack('<I', inp['remote']))
    return m


SETS = {
    # SERV_PROV_NULL: single-player shortcut -> TRUE
    'single-player': dict(sp=0, local=7, remote=9),
    # not hosting provider, ids equal -> TRUE
    'ids-equal': dict(sp=1, local=7, remote=7),
    # TCP provider, ids differ -> FALSE
    'ids-differ': dict(sp=3, local=7, remote=8),
    # NULL modem provider, ids differ: shortcut still wins -> TRUE
    'null-provider-differ': dict(sp=0, local=7, remote=8),
    # both ids 0 (never joined) with a live provider -> TRUE
    'ids-zero': dict(sp=2, local=0, remote=0),
    # id 0xFFFFFFFF edge, equal -> TRUE
    'ids-max': dict(sp=1, local=0xFFFFFFFF, remote=0xFFFFFFFF),
    # high-bit id equality (neg/sbb/inc compares full dwords)
    'ids-highbit': dict(sp=1, local=0x80000001, remote=0x80000001),
}
