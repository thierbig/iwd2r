"""CDimm::GetResFileName (exe 0x786520) - BOOL thiscall(UINT nIndex, CString&
sResFileName, WORD& nDrive, BOOLEAN a5), ret 0x10: the path of a resource
archive, and the drive it was found on.

Runs on the model file system of tools/emu/lib_model.py: every path resolved
through the alias list and every file looked for is compared by content, and so
are the two outputs.  CDScan, CDSwitch and FindFileInDirectoryList are callees
with rows of their own; they are scripted and their arguments compared.

  0x786581, 0x786593  no table, or an index past it (unsigned) -> FALSE
  0x7865C0  drive flag 1: "hd0:\\" + name
  0x786658, 0x78681A  no alias: look for the unresolved path itself, prefix
            included (0x78665C, 0x78681E)
  0x78670D  flag 0x200: the extra folders
  0x786762  the CD drives, first of 2, 4, 8, 0x10 both wanted and present
            (field_EA); the .cbf spelling is tried second, and on success it is
            the name's own suffix that changes (0x7868A9)
  0x786934  ask for the CD.  0 quits the game (0x78693E), a drive outside
            2/4/8/0x10 asserts (0x78699D)
  0x7869BA, 0x7869D7  one backslash between drive and name, not two
"""
import struct

import lib_model

CASE = {
    'name': 'CDimm::GetResFileName',
    'short': 'CDimm::GetResFileName',
    'exe': 0x786520,
    'ours': ('map', '?GetResFileName@CDimm@@QAEHIAAVCString@@AAGE@Z'),
    'convention': 'thiscall', 'this_class': 'CDimm', 'this_size': 0x2A8,
    'members': (),
    'field_mapped': False,
    'vptr_norm': True,
    'extra': {
        'gchitin_orig': 0x8CF6D8,
        'gchitin_ours': ('map', '?g_pChitin@@3PAVCChitin@@A'),
        'cdscan_orig': 0x782650,
        'cdscan_ours': ('map', '?CDScan@CDimm@@QAEHG@Z'),
        'cdswitch_orig': 0x7828D0,
        'cdswitch_ours': ('map', '?CDSwitch@CDimm@@QAEGGAAVCString@@E@Z'),
        'finddir_orig': 0x786180,
        'finddir_ours': ('map', '?FindFileInDirectoryList@CDimm@@QAEHABVCString@@AAV2@@Z'),
        'exit_orig': 0x7E9DDD,
        'exit_ours': ('import', 'exit'),
        'assert_orig': 0x780C00,
        'assert_ours': ('map', '?UtilAssert@CUtil@@SAXHPBD00@Z'),
        **lib_model.extra('cstring', 'cfilefind', 'mem_ours', 'alias'),
    },
    'returns': 'u32',
}

EXE_OFFS = {'field_EA': 0xEA, 'm_bInitialized': 0x24C, 'm_pResFileNameEntries': 0x250,
            'm_nResFiles': 0x254}
# KEYFILE_RESFILENAME: size +0, name offset +4 from the table start, name
# length +8, drive flags +0xA (0x7865A5, 0x7865BB); a file format, the same in
# both builds.
NAMES = (b'data\\areas.bif', b'\\data\\lead.bif', b'data\\v.1\\noext', b'plain.BIF')

HD0 = {'hd0:\\data\\areas.bif': 'C:\\iwd2\\data\\areas.bif'}
CD = {f'cd{i}:\\data\\areas.bif': f'{d}:\\data\\areas.bif' for i, d in enumerate('DEFG')}

SETS = {
    'no-table': dict(init=0),
    'index-past': dict(index=4),
    'index-negative': dict(index=0xFFFFFFFF),
    # hard drive
    'hd': dict(drives=1, alias=HD0, files=['C:\\iwd2\\data\\areas.bif']),
    'hd-no-alias': dict(drives=1, files=['hd0:\\data\\areas.bif']),
    'hd-leading-slash': dict(drives=1, index=1, files=['hd0:\\\\data\\lead.bif']),
    'hd-all-flags': dict(drives=0x21F, present=0x1E, alias=HD0,
                         files=['C:\\iwd2\\data\\areas.bif']),
    # the extra folders
    'dir': dict(drives=0x200, dir=b'mods\\'),
    'dir-no-slash': dict(drives=0x200, dir=b'mods'),
    'dir-after-hd': dict(drives=0x201, alias=HD0, dir=b'mods\\'),
    'dir-leading-slash': dict(drives=0x200, index=1, dir=b'mods'),
    'dir-finds-empty-name': dict(drives=0x200, dir=b'', switch=2),
    'dir-miss': dict(drives=0x200, switch=2),
    # the CDs
    'cd0': dict(drives=0x1E, present=0x1E, alias=CD, files=['D:\\data\\areas.bif']),
    'cd1': dict(drives=0x1C, present=0x1E, alias=CD, files=['E:\\data\\areas.bif']),
    'cd2': dict(drives=0x1E, present=0x18, alias=CD, files=['F:\\data\\areas.bif']),
    'cd3': dict(drives=0x10, present=0x10, alias=CD, files=['G:\\data\\areas.bif']),
    'cd-no-alias': dict(drives=2, present=2, files=['cd0:\\data\\areas.bif']),
    'cd-no-alias-bare-name': dict(drives=2, present=2, files=['data\\areas.bif'], switch=2),
    'cd-cbf': dict(drives=2, present=2, alias=CD, files=['D:\\data\\areas.cbf']),
    'cd-cbf-no-alias': dict(drives=8, present=8, index=3, files=['cd2:\\plain.cbf']),
    'cd-first-only': dict(drives=6, present=6, alias=CD, files=['E:\\data\\areas.bif'], switch=4),
    'cd-absent': dict(drives=2, present=4, switch=2),
    'cd-high-flags': dict(drives=0xFFE0, present=0xFFE0, switch=8),
    'hd-then-cd': dict(drives=3, present=2, alias={**HD0, **CD}, files=['D:\\data\\areas.bif']),
    # asking for the disc
    'ask-cd1': dict(drives=4, switch=4),
    'ask-cd2': dict(drives=8, switch=8, a5=1),
    'ask-cd3': dict(drives=0x10, switch=0x10, a5=0xFF),
    'ask-quit': dict(drives=2, switch=0),
    'ask-odd': dict(drives=2, switch=0x200),
}


def build(side, inp, pe, addrs, ctx):
    from pathlib import Path

    from machine import Machine, blk_alloc

    off = EXE_OFFS
    if side == 'ours':
        import layout
        pdb = Path(pe.path).with_suffix('.pdb')
        dimm = layout.our_offsets(pdb, 'CDimm')
        table = layout.our_offsets(pdb, 'CDimmKeyTable')
        off = {'field_EA': dimm['field_EA'][0]}
        for name in ('m_bInitialized', 'm_pResFileNameEntries', 'm_nResFiles'):
            off[name] = dimm['m_cKeyTable'][0] + table[name][0]

    this = blk_alloc(CASE['this_size'])
    index, name, drive, a5 = (blk_alloc(4) for _ in range(4))
    names, chitin = blk_alloc(0x100), blk_alloc(0x10)
    m = Machine(side, pe, addrs[side], 'thiscall', this, CASE['this_size'],
                [('nIndex', index, 4, 'val'), ('sResFileName', name, 4, 'ref'),
                 ('nDrive', drive, 4, 'ref'), ('a5', a5, 4, 'val')])
    lib = lib_model.Lib(m, side, addrs, files={f: b'' for f in inp.get('files', ())},
                        alias=inp.get('alias'))

    entries, text = b'', b''
    for n in NAMES:
        entries += struct.pack('<IIHH', 1, 12 * len(NAMES) + len(text), len(n) + 1,
                               inp.get('drives', 0))
        text += n + b'\0'
    m.uc.mem_write(names, entries + text)
    m.uc.mem_write(index, struct.pack('<I', inp.get('index', 0)))
    m.uc.mem_write(a5, struct.pack('<I', inp.get('a5', 0)))
    m.uc.mem_write(name, struct.pack('<I', lib.new_chars(b'old')))
    m.uc.mem_write(drive, struct.pack('<I', 0xAAAA5555))
    m.set_this(off['field_EA'], struct.pack('<H', inp.get('present', 0)))
    m.set_this(off['m_bInitialized'], struct.pack('<I', inp.get('init', 1)))
    m.set_this(off['m_pResFileNameEntries'], struct.pack('<I', names))
    m.set_this(off['m_nResFiles'], struct.pack('<I', len(NAMES)))
    m.uc.mem_write(addrs['gchitin_' + side], struct.pack('<I', chitin))

    def on_dimm(a):
        return a[0] == this

    def cdscan(mach, a):
        return 1, [on_dimm(a), a[1] & 0xFFFF]

    def cdswitch(mach, a):
        # The return is a WORD; what is above it is not part of the value.
        return 0x7F0000 | inp['switch'], [on_dimm(a), a[1] & 0xFFFF, lib.get(a[2]), a[3] & 0xFF]

    def finddir(mach, a):
        rec = [on_dimm(a), lib.get(a[1])]
        if inp.get('dir') is None:
            return 0, rec
        lib.put(a[2], inp['dir'])
        return 1, rec

    for spec in (dict(name='CDScan', key='cdscan', nargs=1, action=cdscan),
                 dict(name='CDSwitch', key='cdswitch', nargs=3, action=cdswitch),
                 dict(name='FindFileInDirectoryList', key='finddir', nargs=2, action=finddir)):
        m.add_stub(dict(spec, kind='code', addr=addrs[spec['key'] + '_' + side],
                        conv='thiscall', pop=4 * spec['nargs']))
    m.add_stub({'name': 'exit', 'kind': 'code' if side == 'orig' else 'iat',
                'addr': addrs['exit_' + side], 'conv': 'cdecl', 'nargs': 1, 'noreturn': True})
    # line, file and expression text are each image's own
    m.add_stub({'name': 'UtilAssert', 'kind': 'code', 'addr': addrs['assert_' + side],
                'conv': 'cdecl', 'nargs': 4, 'noreturn': True, 'arg_masks': [0, 0, 0, None]})
    return m
