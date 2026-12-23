"""CDimm::GetResFilePtr (exe 0x7864F0) - CResFile* thiscall(UINT a2), ret 4:
the resource file a RESID belongs to.

0x7864FA the file index is a2 >> 20; 0x7864FF no key table -> NULL; 0x786507
index >= m_nResFiles, unsigned -> NULL; 0x786509 m_ppResFiles[index].  No
calls, so the return value is the whole comparison.
"""
import struct

CASE = {
    'name': 'CDimm::GetResFilePtr',
    'short': 'CDimm::GetResFilePtr',
    'exe': 0x7864F0,
    'ours': ('map', '?GetResFilePtr@CDimm@@QAEPAVCResFile@@I@Z'),
    'convention': 'thiscall', 'this_class': 'CDimm', 'this_size': 0x2A8,
    'members': (),
    'field_mapped': False,
    'vptr_norm': True,
    'extra': {},
    'returns': 'u32',
}

EXE_OFFS = {'m_ppResFiles': 0xEC, 'm_bInitialized': 0x24C, 'm_nResFiles': 0x254}
FILES = (0x61000010, 0x61000020, 0x61000030, 0x61000040)

SETS = {
    'first': dict(id=0),
    'first-low-bits': dict(id=0x000FFFFF),
    'last': dict(id=0x00200000),
    'past-end': dict(id=0x00300000),
    'top-index': dict(id=0xFFF00000),            # shr, not sar
    'top-index-low-bits': dict(id=0xFFFFFFFF),
    'not-initialized': dict(id=0x00100000, init=0),
    'init-any-nonzero': dict(id=0x00100000, init=0x100),
    'no-files': dict(id=0, count=0),
}


def build(side, inp, pe, addrs, ctx):
    from pathlib import Path

    from machine import Machine, blk_alloc

    off = EXE_OFFS
    if side == 'ours':
        import layout
        pdb = Path(pe.path).with_suffix('.pdb')
        table = layout.our_offsets(pdb, 'CDimm')['m_cKeyTable'][0]
        inner = layout.our_offsets(pdb, 'CDimmKeyTable')
        off = {'m_ppResFiles': layout.our_offsets(pdb, 'CDimm')['m_ppResFiles'][0],
               'm_bInitialized': table + inner['m_bInitialized'][0],
               'm_nResFiles': table + inner['m_nResFiles'][0]}
    this, arg, files = blk_alloc(CASE['this_size']), blk_alloc(4), blk_alloc(16)
    m = Machine(side, pe, addrs[side], 'thiscall', this, CASE['this_size'],
                [('a2', arg, 4, 'val')])
    m.uc.mem_write(files, struct.pack('<4I', *FILES))
    m.uc.mem_write(arg, struct.pack('<I', inp['id']))
    for name, value in (('m_ppResFiles', files), ('m_bInitialized', inp.get('init', 1)),
                        ('m_nResFiles', inp.get('count', 3))):
        m.set_this(off[name], struct.pack('<I', value))
    return m
