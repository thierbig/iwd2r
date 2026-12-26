"""0x4CAFA0 CGameStatsSprite::RecordKill(CGameSprite* pSprite).

exe (22 instrs, thiscall ret 4): reads the kill's XP through the inlined
GetDerivedStats() ([pSprite+0x980] = &m_derivedStats + CDerivedStats::m_nXPValue
0x60) and the kill's name through the inlined GetBaseStats()
([pSprite+0x5a4] = &m_baseStats + CCreatureFileHeader::m_name), bumps
m_nChapterKillsNumber / m_nGameKillsNumber, adds the XP to
m_nChapterKillsXPValue / m_nGameKillsXPValue, and replaces the strongest-kill
pair (m_strStrongestKillName / m_nStrongestKillXPValue) only when the new XP
is STRICTLY greater (cmp/jbe keeps the old on equal).

Zero stubs: the getters are non-virtual one-liners in ours
(CGameSprite::GetBaseStats / GetDerivedStats, src/CGameSprite.cpp) and run
natively on both sides; ours resolves the sprite-cell offsets live from the
build PDB via layout.nested_offset (exe literals 0x980/0x5a4 are exe-side).
Sets drive the update arm, the keep arm, the equal boundary, and the
prev==0 first-kill arm.
"""
import struct

CASE = {
    'name': 'CGameStatsSprite::RecordKill',
    'short': 'bump kill counters by XP; strongest-kill replace on strictly greater',
    'exe': 0x4CAFA0,
    'ours': '?RecordKill@CGameStatsSprite@@QAEXPAVCGameSprite@@@Z',
    'convention': 'thiscall',
    'this_class': 'CGameStatsSprite',
    'this_size': 0x94,
    'members': ('m_strStrongestKillName', 'm_nStrongestKillXPValue',
                'm_nChapterKillsXPValue', 'm_nChapterKillsNumber',
                'm_nGameKillsXPValue', 'm_nGameKillsNumber'),
    'field_mapped': False,
    'extra': {},
    'returns': 'void',
}


def _sprite_cells(side, pe):
    """(xp_cell, name_cell) offsets within the CGameSprite block."""
    if side == 'ours':
        import layout
        from pathlib import Path
        pdb = Path(pe.path).with_suffix('.pdb')
        return (layout.nested_offset(pdb, 'CGameSprite',
                                     ('m_derivedStats', 'm_nXPValue')),
                layout.nested_offset(pdb, 'CGameSprite',
                                     ('m_baseStats', 'm_name')))
    return 0x980, 0x5A4


def build(side, inp, pe, addrs, ctx):
    from machine import BLK_LO, BLK_PTR, Machine, blk_alloc
    BLK_PTR[0] = BLK_LO
    off = ctx['off'][side]
    size = max(CASE['this_size'], ctx.get('our_end') or 0)
    stats = blk_alloc(size)
    sprite = blk_alloc(0x990)
    m = Machine(side, pe, addrs[side], 'thiscall', stats, size,
                [('pSprite', sprite, 4, 'ref')])
    m.uc.mem_write(m.this_addr, b'\xA5' * size)
    m.set_this(off['m_strStrongestKillName'], struct.pack('<I', inp['name0']))
    m.set_this(off['m_nStrongestKillXPValue'],
               struct.pack('<I', inp['prev_xp']))
    m.set_this(off['m_nChapterKillsXPValue'],
               struct.pack('<I', inp['chap_xp']))
    m.set_this(off['m_nChapterKillsNumber'], struct.pack('<I', inp['chap_n']))
    m.set_this(off['m_nGameKillsXPValue'], struct.pack('<I', inp['game_xp']))
    m.set_this(off['m_nGameKillsNumber'], struct.pack('<I', inp['game_n']))
    xp_cell, name_cell = _sprite_cells(side, pe)
    m.set_arg('pSprite', xp_cell, struct.pack('<I', inp['kill_xp']))
    m.set_arg('pSprite', name_cell, struct.pack('<I', inp['kill_name']))
    m.this_init = bytes(m.uc.mem_read(m.this_addr, m.this_size))
    return m


SETS = {
    'stronger-replaces': dict(prev_xp=100, kill_xp=300, name0=0x41414141,
                              kill_name=0x4E414D45, chap_xp=10, chap_n=3,
                              game_xp=20, game_n=4),
    'weaker-keeps': dict(prev_xp=300, kill_xp=100, name0=0x41414141,
                         kill_name=0x4E414D45, chap_xp=10, chap_n=3,
                         game_xp=20, game_n=4),
    'equal-boundary-keeps': dict(prev_xp=100, kill_xp=100, name0=0x42424242,
                                 kill_name=0x4E414D45, chap_xp=0, chap_n=0,
                                 game_xp=0, game_n=0),
    'prev-zero-replaces': dict(prev_xp=0, kill_xp=50, name0=0x0,
                               kill_name=0x4E414D45, chap_xp=7, chap_n=1,
                               game_xp=8, game_n=2),
}
