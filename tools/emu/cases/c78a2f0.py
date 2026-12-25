"""CResFile::OpenFile (exe 0x78A2F0): open an archive (.BIF) and read its tables.

Closes the file if it was open, asks CDimm for the archive's path (GetResFileName), resolves
the alias, opens it, and reads the 20-byte header.  A packed archive ("BIFC") is unpacked into
the cache folder first (WriteSetUp, CResCache::CopyFile) and the copy is opened instead.  Then
the two resource tables are read, and a path that starts with "cd" marks an archive that needs
a disc (field_38).  Every failure closes the file, frees what was read and returns 0.

Files, strings, memory and the alias list are working models (tools/emu/lib_model.py): which
path is opened with which flags, every seek and read, and every block allocated and freed are
compared in order.  GetResFileName, WriteSetUp, CopyFile and CloseFile have rows of their own;
they are scripted here with their arguments compared.  Compared after the run: the three
table pointers, the open flag and the disc flag.

Not driven: a failed allocation (ours cannot return NULL from new).  Kept from the exe: when
unpacking fails the header is not freed (NOTE lines in the source).
"""
import struct

import lib_model

CASE = {
    'name': 'CResFile::OpenFile',
    'short': 'CResFile::OpenFile',
    'exe': 0x78A2F0,
    'ours': ('map', '?OpenFile@CResFile@@QAEHXZ'),
    'convention': 'thiscall',
    'this_class': 'CResFile',
    'this_size': 0x3C,
    'members': ('m_nIndex', 'm_bOpen', 'm_cFile', 'm_pHeader', 'm_pVarEntries',
                'm_pFixedEntries', 'field_38'),
    'field_mapped': False,
    'extra': {
        'gchitin_orig': 0x8CF6D8,
        'gchitin_ours': ('map', '?g_pChitin@@3PAVCChitin@@A'),
        'vtfile_ours': ('map', '??_7CFile@@6B@'),
        'closefile_orig': 0x78A080,
        'closefile_ours': ('map', '?CloseFile@CResFile@@QAEHXZ'),
        'resname_orig': 0x786520,
        'resname_ours': ('map', '?GetResFileName@CDimm@@QAEHIAAVCString@@AAGE@Z'),
        'setup_orig': 0x789480,
        'setup_ours': ('map', '?WriteSetUp@CDimm@@QAEHABVCString@@AAV2@@Z'),
        'copy_orig': 0x78C4F0,
        'copy_ours': ('map', '?CopyFile@CResCache@@QAEHIABVCString@@00@Z'),
        'new1_ours': ('map', '??2@YAPAXI@Z'),
        'delarr_ours': ('map', '??_V@YAXPAXI@Z'),
        **lib_model.extra('cstring', 'cfile', 'alias', 'mem'),
    },
    'returns': 'u32',
}


def bif(var=2, fixed=1, magic=b'BIFFV1  ', cut=None, at=0x18):
    """An archive: the header, some padding, then the two tables."""
    head = magic + struct.pack('<III', var, fixed, at)
    data = head.ljust(at, b'\x77') + b''.join(
        struct.pack('<IIIHH', i, 0x100 * i, 0x20, 0x3F2, 0) for i in range(var)) + b''.join(
        struct.pack('<IIIIHH', i << 14, 0x900, 3, 0x1400, 0x3EB, 0) for i in range(fixed))
    return data[:cut] if cut is not None else data


HD, CD, CACHE = 'data\\AREAS.BIF', 'cd2\\data\\AREAS.BIF', 'cache\\data\\TWO.BIF'
PACK = bif(magic=b'BIFCV1.0')
FULL = 0x18 + 2 * 16 + 20

SETS = {
    'both-tables': dict(files={HD: bif()}),
    'was-open': dict(files={HD: bif()}, was_open=1),
    'no-fixed': dict(files={HD: bif(fixed=0)}),
    'no-var': dict(files={HD: bif(var=0)}),
    'empty-tables': dict(files={HD: bif(0, 0)}),
    'tables-far': dict(files={HD: bif(3, 2, at=0x50)}),
    'from-disc': dict(name=CD, files={CD: bif()}),
    'disc-upper-case': dict(name='CD2\\a.bif', files={'CD2\\a.bif': bif()}),
    'name-one-letter': dict(name='c', files={'c': bif()}),
    'no-name': dict(name=None),
    'missing': dict(files={}),
    'alias': dict(files={'d:\\iwd2\\AREAS.BIF': bif()}, alias={HD: 'd:\\iwd2\\AREAS.BIF'}),
    'alias-to-disc': dict(files={CD: bif()}, alias={HD: CD}),
    'header-short': dict(files={HD: bif(cut=19)}),
    'header-empty': dict(files={HD: b''}),
    'wrong-magic': dict(files={HD: bif(magic=b'KEY V1  ')}),
    'wrong-version': dict(files={HD: bif(magic=b'BIFFV1.1')}),
    'var-short': dict(files={HD: bif(cut=0x18 + 31)}),
    'fixed-short': dict(files={HD: bif(cut=FULL - 1)}),
    'fixed-short-no-var': dict(files={HD: bif(0, 1, cut=0x18 + 19)}),
    # packed archives
    'packed': dict(files={HD: PACK}, unpacked=bif()),
    'packed-version-ignored': dict(files={HD: bif(magic=b'BIFCxxxx')}, unpacked=bif()),
    'packed-from-disc': dict(name=CD, files={CD: PACK}, unpacked=bif()),
    'packed-alias': dict(files={'d:\\A.BIF': PACK}, unpacked=bif(), alias={HD: 'd:\\A.BIF'}),
    'packed-alias-of-copy': dict(files={HD: PACK, 'e:\\c.bif': bif(1, 0)}, unpacked=bif(),
                                 alias={CACHE: 'e:\\c.bif'}),
    'packed-cache-on-cd': dict(files={HD: PACK}, unpacked=bif(), folder=b'cd_cache\\'),
    'packed-no-keytable': dict(files={HD: PACK}, unpacked=bif(), keytable=0),
    'packed-index-past-end': dict(files={HD: PACK}, unpacked=bif(), index=2),
    'packed-index-0': dict(files={HD: PACK}, unpacked=bif(), index=0),
    'packed-setup-fails': dict(files={HD: PACK}, unpacked=bif(), setup=0),
    'packed-copy-fails': dict(files={HD: PACK}),
    'packed-copy-missing': dict(files={HD: PACK}, unpacked=bif(), lost=True),
    'packed-copy-short': dict(files={HD: PACK}, unpacked=bif(cut=12)),
    # the copy's magic is not looked at again
    'packed-copy-still-packed': dict(files={HD: PACK}, unpacked=PACK),
}


def build(side, inp, pe, addrs, ctx):
    from pathlib import Path

    from machine import Machine, blk_alloc
    pack = struct.pack
    off = ctx['off'][side]
    this = blk_alloc(0x60)
    m = Machine(side, pe, addrs[side], 'thiscall', this, CASE['this_size'], [])
    lib = lib_model.Lib(m, side, addrs, files=inp.get('files'), alias=inp.get('alias'))

    dimm, cache, table = 0x542, 0xF0, 0x24C
    folder, inited, names, count, name_at = 0x108, 0, 4, 8, 4
    if side == 'ours':
        import layout
        pdb = Path(pe.path).with_suffix('.pdb')
        at = lambda cls, member: layout.our_offsets(pdb, cls)[member][0]
        dimm = at('CChitin', 'cDimm')
        cache, table = at('CDimm', 'cResCache'), at('CDimm', 'm_cKeyTable')
        folder = at('CResCache', 'm_sDirName')
        inited = at('CDimmKeyTable', 'm_bInitialized')
        names = at('CDimmKeyTable', 'm_pResFileNameEntries')
        count = at('CDimmKeyTable', 'm_nResFiles')

    # the main object: the cache folder and the key table with two archive names
    chitin = lib.big_block(0x4000)
    m.uc.mem_write(addrs['gchitin_' + side], pack('<I', chitin))
    m.uc.mem_write(chitin + dimm + cache + folder,
                   pack('<I', lib.new_chars(inp.get('folder', b'cache\\'))))
    entries = lib.big_block(0x80)
    for i, text in enumerate((b'data\\ONE.BIF', b'data\\TWO.BIF')):
        m.uc.mem_write(entries + 12 * i, pack('<III', 0x9999, 0x20 + 0x20 * i, 0x9999))
        m.uc.mem_write(entries + 0x20 + 0x20 * i, text + b'\0')
    keys = chitin + dimm + table
    m.uc.mem_write(keys + inited, pack('<I', inp.get('keytable', 1)))
    m.uc.mem_write(keys + names, pack('<I', entries))
    m.uc.mem_write(keys + count, pack('<I', 2))

    # the archive object
    cfile = this + off['m_cFile']
    m.uc.mem_write(cfile, pack('<I', lib_model.EXE_CFILE_VTBL if side == 'orig'
                               else addrs['vtfile_ours']))
    m.uc.mem_write(this + off['m_nIndex'], pack('<I', inp.get('index', 1)))
    m.uc.mem_write(this + off['m_bOpen'], pack('<I', inp.get('was_open', 0)))

    def stub(name, key, conv, nargs, action):
        m.add_stub({'name': name, 'kind': 'code', 'addr': addrs[key], 'conv': conv,
                    'nargs': nargs, 'pop': 4 * nargs if conv == 'thiscall' else 0,
                    'action': action})

    def closefile(mach, a):
        mach.uc.mem_write(this + off['m_bOpen'], pack('<I', 0))
        return 1, [a[0] == this]

    def resname(mach, a):
        name = inp.get('name', HD)
        if name is not None:
            lib.put(a[2], name.encode())
            mach.uc.mem_write(a[3], pack('<H', 2))
        return int(name is not None), [a[0] == chitin + dimm, a[1], a[4] & 0xFF]

    def setup(mach, a):
        lib.put(a[2], b'temp\\' + lib.get(a[1]))
        return inp.get('setup', 1), [a[0] == chitin + dimm, lib.get(a[1])]

    def copyfile(mach, a):
        ok = inp.get('unpacked') is not None
        if ok and not inp.get('lost'):
            lib.files[(inp.get('folder', b'cache\\') + lib.get(a[2])).decode()] = inp['unpacked']
        return int(ok), [a[0] == chitin + dimm + cache, a[1]] + [lib.get(x) for x in a[2:5]]

    stub('CResFile::CloseFile', 'closefile_' + side, 'thiscall', 0, closefile)
    stub('CDimm::GetResFileName', 'resname_' + side, 'thiscall', 4, resname)
    stub('CDimm::WriteSetUp', 'setup_' + side, 'thiscall', 2, setup)
    stub('CResCache::CopyFile', 'copy_' + side, 'thiscall', 4, copyfile)
    if side == 'ours':
        stub('m_new', 'new1_ours', 'cdecl', 1, lib.m_new)
        stub('m_delete', 'delarr_ours', 'cdecl', 1, lib.m_delete)

    def end():
        def block(member):
            ptr = lib.u32(this + off[member])
            return [member, lib.blocks.get(ptr, ptr)]

        return ['after', block('m_pHeader') + block('m_pVarEntries') + block('m_pFixedEntries')
                + ['open', lib.u32(this + off['m_bOpen']),
                   'disc', m.uc.mem_read(this + off['field_38'], 1)[0],
                   'files open', sorted(f[0] for f in lib.open_files.values())]]

    m.at_end.append(end)
    return m
