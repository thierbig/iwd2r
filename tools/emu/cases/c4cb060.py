"""0x4CB060 CGameStatsSprite::GetTimeWithParty(ULONG& nCurrentTimeWithParty).

exe (17 instrs, thiscall ret 4, disasm 0x4cb060-0x4cb08c):
  *out = m_nPreviousTimeWithParty (+8)
  if (m_bWithParty (+0x10)) *out += g_pBaldurChitin [0x8cf6dc]
      -> m_pObjectGame +0x1c54 -> m_worldTime.m_gameTime +0x1b78
      - m_nJoinPartyTime (+0xC)          (unsigned wrap left as-is)
Zero stubs: ours walks the same chain
(g_pBaldurChitin->GetObjectGame()->GetWorldTimer()->m_gameTime,
src/CGameStatsSprite.cpp GetTimeWithParty); the getters are plain member
reads that run natively on both sides.  ours-side chain offsets resolve live
from the build PDB (exe literals 0x1c54/0x1b78 are exe-side).  The out block
is an arg-ref cell, so the full overwrite is part of the verdict.
"""
import struct

CASE = {
    'name': 'CGameStatsSprite::GetTimeWithParty',
    'short': 'out = prev (+ gameTime - join when in party) via chitin chain',
    'exe': 0x4CB060,
    'ours': '?GetTimeWithParty@CGameStatsSprite@@QAEXAAI@Z',
    'convention': 'thiscall',
    'this_class': 'CGameStatsSprite',
    'this_size': 0x94,
    'members': ('m_nPreviousTimeWithParty', 'm_nJoinPartyTime',
                'm_bWithParty'),
    'field_mapped': False,
    'extra': {
        'gbaldur_orig': 0x8CF6DC,    # exe ?g_pBaldurChitin@@3PAVCBaldurChitin@@A
        'gbaldur_ours': ('map', '?g_pBaldurChitin@@3PAVCBaldurChitin@@A'),
    },
    'returns': 'void',
}


def build(side, inp, pe, addrs, ctx):
    from machine import BLK_LO, BLK_PTR, Machine, blk_alloc
    BLK_PTR[0] = BLK_LO
    off = ctx['off'][side]
    size = max(CASE['this_size'], ctx.get('our_end') or 0)
    stats = blk_alloc(size)
    baldur = blk_alloc(0x1C58)        # exe reads baldur+0x1C54 (m_pObjectGame)
    objgame = blk_alloc(0x2000)       # exe reads objgame+0x1B78 (gameTime)
    out = blk_alloc(4)
    m = Machine(side, pe, addrs[side], 'thiscall', stats, size,
                [('nTime', out, 4, 'ref')])
    m.uc.mem_write(m.this_addr, b'\x5A' * size)
    m.set_this(off['m_nPreviousTimeWithParty'],
               struct.pack('<I', inp['prev']))
    m.set_this(off['m_nJoinPartyTime'], struct.pack('<I', inp['join']))
    m.set_this(off['m_bWithParty'], struct.pack('<I', inp['withp']))
    if side == 'ours':
        import layout
        from pathlib import Path
        pdb = Path(pe.path).with_suffix('.pdb')
        oo = layout.our_offsets
        bobj = oo(pdb, 'CBaldurChitin')['m_pObjectGame'][0]
        wbase = oo(pdb, 'CInfGame')['m_worldTime'][0]
        mgt = oo(pdb, 'CTimerWorld')['m_gameTime'][0]
    else:
        bobj = 0x1C54                 # CBaldurChitin::m_pObjectGame
        wbase, mgt = 0x1B78, 0x0      # CInfGame::m_worldTime.m_gameTime
    m.uc.mem_write(baldur + bobj, struct.pack('<I', objgame))
    m.uc.mem_write(objgame + wbase + mgt, struct.pack('<I', inp['gtime']))
    m.uc.mem_write(addrs['gbaldur_' + side], struct.pack('<I', baldur))
    m.set_arg('nTime', 0, struct.pack('<I', 0x11111111))
    m.this_init = bytes(m.uc.mem_read(m.this_addr, m.this_size))
    return m


SETS = {
    'with-party':     dict(prev=1000, join=400, gtime=9000, withp=1),
    'not-in-party':   dict(prev=1000, join=400, gtime=9000, withp=0),
    'wrap-underflow': dict(prev=5, join=8000, gtime=300, withp=1),
    'zero-elapsed':   dict(prev=77, join=500, gtime=500, withp=1),
}
