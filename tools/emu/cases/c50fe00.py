"""0x50FE00 CMessageStoreRelease::Run -- differential emu case.

exe: if the hosting byte [g_pChitin+0x952+0x6E1] is nonzero, call
CInfGame::ReleaseServerStore(&this->m_store) (arg = this+0xC). ours:
if (g_pChitin->cNetwork.GetSessionHosting()) GetObjectGame()
->ReleaseServerStore(m_store) -- byte-identical gate and call.

Waivers (exe vs ours differences the case absorbs, none behavioural):
1.  g_pChitin (0x8CF6D8) / g_pBaldurChitin (0x8CF6DC) are read inline
    in the exe and through ours' own globals; the exe derives the game
    receiver as [g_pBaldurChitin+0x1C54] inline (planted), ours calls
    CBaldurChitin::GetObjectGame -- an inline_ok stub whose receiver is
    ignored and whose return lands on the same planted game block, so
    the ReleaseServerStore receiver compares for real.
2.  Hosting byte: exe reads [chitin+0x952+0x6E1] inline (0x1033);
    ours reads CChitin::m_cNetwork + CNetwork::m_bIsHost at its own
    PDB offsets (same seam as c50d6f0). Both are seeded with
    inp['host'] and drive the same branch.
3.  &m_store arg: exe literal this+0xC, ours
    PDB offsets; ours
    layout.our_offsets('CMessageStoreRelease')['m_store'] -- compared
    for real through the stub's arg mask (full).
4.  ReleaseServerStore is stubbed on both sides (exe 0x5ADE90, ours
    the map symbol): void callee, the CResRef* argument is the whole
    observable effect and is compared; the store-release machinery
    itself is not run.
5.  m_store witness: b'STORE01\\0' is planted at each side's own
    offset inside the tracked this block -- an ours-side offset drift
    would show up as a final-state DIFF, not hide.

Undriven: the not-hosting path's callee-side behaviour (stubbed away
by design); CMessageStoreRelease ctor/Marshal/Unmarshal (separate
rows).
"""

import struct
from pathlib import Path

# exe-side seams, frozen listing literals (docs/evidence/50FE00.md)
EXE_CHITINB_GAME = 0x1C54  # CBaldurChitin m_pObjectGame, read inline
EXE_NET = 0x952            # CChitin -> embedded CNetwork
EXE_NET_HOST = 0x6E1       # CNetwork m_bIsHost (byte) => chitin+0x1033
EXE_STORE = 0xC            # CMessageStoreRelease::m_store


CASE = {
    'name': 'CMessageStoreRelease::Run',
    'short': 'store-release message: when the session is hosting, '
             'hand &m_store to CInfGame::ReleaseServerStore on the '
             'local CInfGame; otherwise do nothing',
    'exe': 0x50FE00,
    'ours': ('map', '?Run@CMessageStoreRelease@@UAEXXZ'),
    'convention': 'thiscall',
    'this_class': 'CMessageStoreRelease',
    'this_size': 0x14,
    'members': ('m_store',),
    'field_mapped': True,
    'returns': 'void',
    'extra': {
        'chitin_orig': 0x8CF6D8,
        'chitin_ours': ('map', '?g_pChitin@@3PAVCChitin@@A'),
        'chitinb_orig': 0x8CF6DC,
        'chitinb_ours': ('map', '?g_pBaldurChitin@@3PAVCBaldurChitin@@A'),
        'rss_orig': 0x5ADE90,
        'rss_ours': ('map', 'CInfGame::ReleaseServerStore'),
        # exe inlines [g_pBaldurChitin+0x1C54] (waiver 1)
        'og_ours': ('map', '?GetObjectGame@CBaldurChitin@@QAEPAVCInfGame@@XZ'),
    },
}


def build(side, inp, pe, addrs, ctx):
    from machine import BLK_LO, BLK_PTR, Machine, blk_alloc
    BLK_PTR[0] = BLK_LO
    pack = struct.pack

    size = max(CASE['this_size'], ctx.get('our_end') or 0)
    this = blk_alloc(size)
    chitin = blk_alloc(0x2000)   # spans net bytes at +0x1037
    chitinb = blk_alloc(0x2000)  # spans m_pObjectGame at +0x1C58
    game = blk_alloc(0x40)       # receiver only, never dereferenced
    m = Machine(side, pe, addrs[side], 'thiscall', this, size, [])

    if side == 'ours':
        import layout
        pdb = Path(pe.path).with_suffix('.pdb')
        net = layout.our_offsets(pdb, 'CNetwork')
        host_rel = EXE_NET + net['m_bIsHost'][0]
        store_rel = layout.our_offsets(
            pdb, 'CMessageStoreRelease')['m_store'][0]
    else:
        host_rel = EXE_NET + EXE_NET_HOST
        store_rel = EXE_STORE

    game_ptr = game
    m.uc.mem_write(addrs['chitin_' + side], pack('<I', chitin))
    m.uc.mem_write(addrs['chitinb_' + side], pack('<I', chitinb))
    if side == 'orig':
        m.uc.mem_write(chitinb + EXE_CHITINB_GAME, pack('<I', game_ptr))

    # hosting gate input (waiver 2)
    m.uc.mem_write(chitin + host_rel, bytes([inp['host']]))

    # witness so an ours-side m_store offset drift shows as DIFF (waiver 5)
    m.uc.mem_write(this + store_rel, b'STORE01\x00')

    m.add_stub({'name': 'CInfGame::ReleaseServerStore', 'kind': 'code',
                'addr': addrs['rss_' + side], 'conv': 'thiscall',
                'nargs': 1, 'pop': 4, 'arg_masks': [None],
                'default': {'ret': 0}})
    if side == 'ours':
        # exe inlines the g_pBaldurChitin->m_pObjectGame read (waiver 1)
        m.add_stub({'name': 'CBaldurChitin::GetObjectGame', 'kind': 'code',
                    'addr': addrs['og_ours'], 'conv': 'thiscall',
                    'nargs': 0, 'pop': 0, 'arg_masks': [None],
                    'default': {'ret': game_ptr}, 'inline_ok': True})

    return m


BASE = dict(host=1)

SETS = {
    'host': BASE,
    # gate closed: no call on either side (0 kept writes both sides)
    'not-host': dict(BASE, host=0),
    # any nonzero byte gates, not just 1
    'host-byte-2': dict(BASE, host=2),
}
