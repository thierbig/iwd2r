"""0x618D10 CScreenCreateChar::sub_618D10(BYTE nLevel, CGameSprite* pSprite)
-- does the wizard spell list of level nLevel hold a spell the resource
manager can demand whose school the sprite's specialization covers?

Loop nIndex=0.. while nIndex < game->m_spellsByClass[wizardIndex].m_lists[
nLevel-1].m_nCount: id = list.Get(nIndex), resRef = game->m_spells.Get(id),
CSpell(resRef), Demand -> if TRUE: GetSchool -> pSprite->IsSpellSchool ->
TRUE returns TRUE after Release; FALSE Releases and loops; Demand FALSE
loops.  Exhausted -> FALSE.  GetSpellcasterIndex(C_WIZARD) runs before the
bound check and again for the id fetch; the game tables are planted at each
image's own offsets (ours 0x4bd8/0x4bf8, exe 0x4bf8/0x4c18) and the real
CSpellList::Get / CSpellResRefList::Get run; CSpell SetResRef/Demand/
GetSchool/Release and IsSpellSchool/GetSpellcasterIndex are stubbed.  The
CSpell local stays pRes-less (SetResRef stub no-op) so the cleanup
CancelRequest/ReleaseResObject branches are not reached.
"""

import struct
from pathlib import Path

CASE = {
    'name': 'CScreenCreateChar::sub_618D10',
    'short': 'ScreenCreateChar::FindSpecialistSpell',
    'exe': 0x618D10,
    'ours': ('map', '?sub_618D10@CScreenCreateChar@@QAEHEPAVCGameSprite@@@Z'),
    'convention': 'thiscall',
    'this_class': None,
    'this_size': 0x10,
    'members': (),
    'field_mapped': False,
    'extra': {
        'chitin_orig': 0x8CF6DC,
        'chitin_ours': ('map', '?g_pBaldurChitin@@3PAVCBaldurChitin@@A'),
        'gog_ours': ('map', '?GetObjectGame@CBaldurChitin@@QAEPAVCInfGame@@XZ'),
        'sci_orig': 0x5CA5D0,
        'sci_ours': ('map', '?GetSpellcasterIndex@CInfGame@@QAEIABE@Z'),
        'setres_orig': 0x4699F0,
        'setres_ours': ('map', '?SetResRef@?$CResHelper@VCResSpell@@$0DOO@@@QAEXABVCResRef@@HH@Z'),
        'demand_orig': 0x54A380,
        'demand_ours': ('map', '?Demand@CSpell@@QAEHXZ'),
        'school_orig': 0x54B000,
        'school_ours': ('map', '?GetSchool@CSpell@@QBEEXZ'),
        'isschool_orig': 0x703170,
        'isschool_ours': ('map', '?IsSpellSchool@CGameSprite@@QAEHE@Z'),
        'release_orig': 0x54A3C0,
        'release_ours': ('map', '?Release@CSpell@@QAEHXZ'),
        'spctor_ours': ('map', '??0CSpell@@QAE@VCResRef@@@Z'),
    },
    'returns': 'u32',
}


def build(side, inp, pe, addrs, ctx):
    from machine import BLK_LO, BLK_PTR, Machine, blk_alloc
    BLK_PTR[0] = BLK_LO
    this = blk_alloc(0x10)
    nlv = blk_alloc(4)
    psb = blk_alloc(4)
    chitin, game, SPRITE = 0x1C000000, 0x1A000000, 0x1B000000
    entries = blk_alloc(0x100)
    reslist = blk_alloc(0x100)
    m = Machine(side, pe, addrs[side], 'thiscall', this, 0x10,
                [('nLevel', nlv, 4, 'val'), ('pSprite', psb, 4, 'val')])
    m.set_arg('nLevel', 0, struct.pack('<I', inp.get('level', 1)))
    m.set_arg('pSprite', 0, struct.pack('<I', SPRITE))
    for base, size in ((chitin, 0x3000), (game, 0x6000), (SPRITE, 0x1000)):
        m.uc.mem_map(base, size)
    m.uc.mem_write(addrs['chitin_' + side], struct.pack('<I', chitin))

    pdb = Path(pe.path).with_suffix('.pdb')
    if side == 'orig':
        off_game = 0x1C54
        off_spells = 0x4BF8
        off_byclass = 0x4C18
    else:
        import layout
        cb = layout.our_offsets(pdb, 'CBaldurChitin')
        off_game = cb['m_pObjectGame'][0]
        ig = layout.our_offsets(pdb, 'CInfGame')
        off_spells = ig['m_spells'][0]
        off_byclass = ig['m_spellsByClass'][0]

    m.uc.mem_write(chitin + off_game, struct.pack('<I', game))
    wiz = inp.get('wizard', 0)
    lvl_idx = (inp.get('level', 1) & 0xFF) - 1
    count = inp.get('count', 0)
    base = off_byclass + wiz * 0x4C + lvl_idx * 8
    m.uc.mem_write(game + base, struct.pack('<I', entries))
    m.uc.mem_write(game + base + 4, struct.pack('<I', count))
    ids = inp.get('ids') or [5 + i for i in range(count)]
    for i in range(count):
        if i < len(ids):
            m.uc.mem_write(entries + 8 * i, struct.pack('<II', ids[i], lvl_idx))
    nres = inp.get('nres', 16)
    m.uc.mem_write(game + off_spells, struct.pack('<I', reslist))
    m.uc.mem_write(game + off_spells + 4, struct.pack('<I', nres))
    for i in range(nres):
        bs = inp.get('resref', b'SPELL%03d' % i)[:8].ljust(8, b'\0')
        m.uc.mem_write(reslist + 8 * i, bs)

    if side == 'ours':
        m.add_stub({'name': 'CBaldurChitin::GetObjectGame', 'kind': 'code',
                    'addr': addrs['gog_ours'], 'conv': 'thiscall',
                    'nargs': 0, 'pop': 0, 'arg_masks': [0],
                    'default': {'ret': game}, 'inline_ok': True})
    m.add_stub({'name': 'CInfGame::GetSpellcasterIndex', 'kind': 'code',
                'addr': addrs['sci_' + side], 'conv': 'thiscall',
                'nargs': 1, 'pop': 4, 'arg_masks': [None, 0],
                'default': {'ret': wiz}, 'inline_ok': True})
    m.add_stub({'name': 'CResHelper<CResSpell>::SetResRef', 'kind': 'code',
                'addr': addrs['setres_' + side], 'conv': 'thiscall',
                'nargs': 3, 'pop': 12,
                'arg_masks': [0, 0, None, None], 'default': {'ret': 0},
                'inline_ok': True})
    m.add_stub({'name': 'CSpell::Demand', 'kind': 'code',
                'addr': addrs['demand_' + side], 'conv': 'thiscall',
                'nargs': 0, 'pop': 0, 'arg_masks': [0],
                'default': {'ret': inp.get('demand', 0)}})
    m.add_stub({'name': 'CSpell::GetSchool', 'kind': 'code',
                'addr': addrs['school_' + side], 'conv': 'thiscall',
                'nargs': 0, 'pop': 0, 'arg_masks': [0],
                'rets': list(inp.get('schools', [])), 'default': {'ret': 0}})
    m.add_stub({'name': 'CGameSprite::IsSpellSchool', 'kind': 'code',
                'addr': addrs['isschool_' + side], 'conv': 'thiscall',
                'nargs': 1, 'pop': 4, 'arg_masks': [None, 0xFF],
                'rets': list(inp.get('matches', [])), 'default': {'ret': 0}})
    m.add_stub({'name': 'CSpell::Release', 'kind': 'code',
                'addr': addrs['release_' + side], 'conv': 'thiscall',
                'nargs': 0, 'pop': 0, 'arg_masks': [0],
                'default': {'ret': 0}})
    if side == 'ours':
        m.add_stub({'name': 'CSpell::CSpell(CResRef)', 'kind': 'code',
                    'addr': addrs['spctor_ours'], 'conv': 'thiscall',
                    'nargs': 1, 'pop': 8,
                    'arg_masks': [0, 0], 'action': 'store_this',
                    'stores': [(0, 4, 0), (4, 4, 0)],
                    'ret': 'ecx', 'inline_ok': True})
    return m


SETS = {
    'empty-list-level1': dict(level=1, count=0),
    'empty-list-level9-wiz3': dict(level=9, count=0, wizard=3),
    'two-spells-no-demand': dict(level=2, count=2, demand=0),
    'one-spell-demand-school-no': dict(level=1, count=1, demand=1,
                                       schools=[2], matches=[0]),
    'one-spell-demand-school-yes': dict(level=1, count=2, demand=1,
                                        schools=[2], matches=[1]),
    'second-spell-matches': dict(level=3, count=2, demand=1,
                                 schools=[1, 4], matches=[0, 1]),
    'two-spells-no-match': dict(level=4, count=2, demand=1,
                                schools=[1, 2], matches=[0, 0]),
    'wizard-index-high': dict(level=5, count=1, demand=1, wizard=5,
                              schools=[3], matches=[1]),
}
