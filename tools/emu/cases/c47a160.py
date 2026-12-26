"""0x47A160 CGameArea::EnterSpawn() -> int.

Spawn gate (exe listing 0x47a160-0x47a18d): [this+0xb12] mpSpawner
NULL -> 0; else eax = [g_pBaldurChitin 0x8cf6dc -> +0x1c70]
m_pEngineLoad, test dword [engineLoad+0xc1e] m_bInLoadGame -- nonzero
-> 0 (EnterSpawn NOT called); zero -> call CSpawnFile::EnterSpawn
0x7687f0 with this.  ours (src/CGameArea.cpp:7077) is the same shape.
The spawner call is stubbed both sides (real body walks spawn lists);
engine-load offsets are exe annotated 0x1c70/0xc1e vs ours live via
layout, fold-asserted equal.  g_pBaldurChitin resolves by symbol
ours-side, literal exe-side.
"""

import struct
from pathlib import Path

EXE_ENTERSPAWN = 0x7687F0      # CSpawnFile::EnterSpawn(CGameArea*)
EXE_BALDUR = 0x8CF6DC          # g_pBaldurChitin
EXE_ENGINELOAD_OFF = 0x1C70    # CBaldurChitin::m_pEngineLoad
EXE_INLOAD_OFF = 0xC1E         # CScreenLoad::m_bInLoadGame

CASE = {
    'name': 'CGameArea::EnterSpawn',
    'short': 'spawn gate: spawner + not-in-load -> EnterSpawn else 0',
    'exe': 0x47A160,
    'ours': 'CGameArea::EnterSpawn',
    'convention': 'thiscall',
    'this_class': 'CGameArea',
    'this_size': 0xB60,
    'members': ('mpSpawner',),
    'field_mapped': False,
    'extra': {
        'baldur_orig': EXE_BALDUR,
        'baldur_ours': ('map', '?g_pBaldurChitin@@3PAVCBaldurChitin@@A'),
        'es_orig': EXE_ENTERSPAWN,
        'es_ours': ('map', '?EnterSpawn@CSpawnFile@@QAEHPAVCGameArea@@@Z'),
    },
    'returns': 'u32',
}


def build(side, inp, pe, addrs, ctx):
    from machine import BLK_LO, BLK_PTR, Machine, blk_alloc
    BLK_PTR[0] = BLK_LO
    off = ctx['off'][side]
    this = blk_alloc(CASE['this_size'])
    m = Machine(side, pe, addrs[side], 'thiscall', this, CASE['this_size'], [])

    # Per-image layout seams (exe frozen from the listing; ours live via
    # layout).  m_pEngineLoad fold-asserts; m_bInLoadGame does NOT -- ours
    # sits at 0xc20 vs the exe/annotation 0xc1e (CScreenLoad is a 2-byte
    # shifted layout in our build; CScreen* is Bart's lane, recorded in
    # the report, not fixed here).
    el_off, il_off = EXE_ENGINELOAD_OFF, EXE_INLOAD_OFF
    if side == 'ours':
        import layout
        pdb = Path(pe.path).with_suffix('.pdb')
        el_off = layout.our_offsets(pdb, 'CBaldurChitin')['m_pEngineLoad'][0]
        il_off = layout.our_offsets(pdb, 'CScreenLoad')['m_bInLoadGame'][0]
        assert el_off == EXE_ENGINELOAD_OFF, hex(el_off)

    m.add_stub({'name': 'CSpawnFile::EnterSpawn', 'kind': 'code',
                'addr': addrs['es_' + side], 'conv': 'thiscall',
                'nargs': 1, 'pop': 4,
                'arg_masks': [None],
                'default': {'ret': inp['spawn_ret']}})

    baldur = blk_alloc(0x2000)
    m.uc.mem_write(addrs['baldur_' + side], struct.pack('<I', baldur))
    load = blk_alloc(0x1000)
    m.uc.mem_write(baldur + el_off, struct.pack('<I', load))
    m.uc.mem_write(load + il_off, struct.pack('<I', inp['in_load'] & 0xFFFFFFFF))

    spawner = 0 if inp['spawner'] is None else blk_alloc(0x40)
    m.set_this(off['mpSpawner'], struct.pack('<I', spawner))
    return m


SETS = {
    # no spawner: 0, EnterSpawn untouched
    'no-spawner': dict(spawner=None, in_load=0, spawn_ret=1),
    # spawner set but a load game is running: 0, EnterSpawn NOT called
    'in-load': dict(spawner=1, in_load=1, spawn_ret=1),
    # normal entry: stub ret passes through
    'enter-ok': dict(spawner=1, in_load=0, spawn_ret=3),
    # failure ret passes through too
    'enter-fail': dict(spawner=1, in_load=0, spawn_ret=-1),
    # dword-width flag: 0x10002 still counts as "in load"
    'in-load-word': dict(spawner=1, in_load=0x10002, spawn_ret=1),
}
