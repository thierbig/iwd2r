"""Case 0x7AC970 -- CSoundMixer::Lock().

Exe disasm 0x7AC970-0x7AC98E:
  eax = g_pChitin [0x8CF6D8]
  if (eax != 0 && *(int*)(eax+0x390) != 1)
      EnterCriticalSection((LPCRITICAL_SECTION)(eax+0x394));
Ours src/CSoundMixer.cpp:889: g_pChitin != NULL && m_bExitMusicThread !=
TRUE -> EnterCriticalSection(&field_394). CChitin offsets resolved live
from the build PDB (asserted 0x390/0x394). g_pChitin global planted per
side (exe literal 0x8CF6D8; ours map ?g_pChitin). Stubs: exe IAT slot
0x8472CC (stdcall pop 4); ours platform wrapper ?EnterCriticalSection
(cdecl pop 0). Both record the same name 'EnterCriticalSection' with
the chitin+0x394 argument, so the call stream compares. returns void.
"""
import struct
from pathlib import Path

CASE = {
    'name': 'CSoundMixer::Lock',
    'short': 'CSoundMixer::Lock',
    'exe': 0x7AC970,
    'ours': '?Lock@CSoundMixer@@QAEXXZ',
    'convention': 'thiscall',
    'this_class': 'CSoundMixer',
    'this_size': 0x17A,
    'members': (),
    'field_mapped': False,
    'extra': {
        'gch_orig': 0x8CF6D8,
        'gch_ours': ('map', '?g_pChitin@@3PAVCChitin@@A'),
        'ecs_orig': 0x8472CC,
        'ecs_ours': ('map',
                     '?EnterCriticalSection@@YAXPAUCRITICAL_SECTION@@@Z'),
    },
    'returns': 'void',
}


def build(side, inp, pe, addrs, ctx):
    from machine import BLK_LO, BLK_PTR, Machine, blk_alloc
    BLK_PTR[0] = BLK_LO
    size = max(CASE['this_size'], ctx.get('our_end') or 0)
    this = blk_alloc(size)
    chitin = blk_alloc(0x400)       # covers +0x394 and +0x390
    m = Machine(side, pe, addrs[side], 'thiscall', this, size, [])
    if side == 'ours':
        import layout
        pdb = Path(pe.path).with_suffix('.pdb')
        co = layout.our_offsets(pdb, 'CChitin')
        off_exit = co['m_bExitMusicThread'][0]
        off_cs = co['field_394'][0]
        assert (off_exit, off_cs) == (0x390, 0x394)
    else:
        off_exit, off_cs = 0x390, 0x394
    m.uc.mem_write(this, b'\x5A' * size)
    m.this_init = bytes(m.uc.mem_read(this, size))
    gaddr = addrs['gch_ours'] if side == 'ours' else addrs['gch_orig']
    gp = chitin + 0x394 if inp['g'] else 0
    m.uc.mem_write(gaddr, struct.pack('<I', gp))
    m.uc.mem_write(chitin + off_exit,
                   struct.pack('<I', inp['exit'] & 0xFFFFFFFF))
    if side == 'orig':
        m.add_stub({'name': 'EnterCriticalSection', 'kind': 'iat',
                    'addr': addrs['ecs_orig'], 'conv': 'stdcall',
                    'nargs': 1, 'pop': 4, 'arg_masks': [None],
                    'action': 'plain', 'ret': 0})
    else:
        m.add_stub({'name': 'EnterCriticalSection', 'kind': 'code',
                    'addr': addrs['ecs_ours'], 'conv': 'cdecl',
                    'nargs': 1, 'pop': 0, 'arg_masks': [None],
                    'action': 'plain', 'ret': 0})
    return m


SETS = {
    'null-global': dict(g=0, exit=0),
    'exit-true': dict(g=1, exit=1),
    'exit-false': dict(g=1, exit=0),
    'exit-two': dict(g=1, exit=2),
    'exit-neg': dict(g=1, exit=0xFFFFFFFF),
}
