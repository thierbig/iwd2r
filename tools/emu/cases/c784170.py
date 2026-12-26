"""CDimm::DirectoryCopyFiles (exe 0x784170) - BOOL thiscall(const CString&
sSource, const CString& sDest), ret 8: copies every plain file of a directory.

The strings are real: lib_model's CString, alias and find helpers work on a
small file system, and every effect is recorded by content.  So the compared
stream shows which name was resolved, which path went to WriteSetUp, the find
pattern, and both CopyFileA paths in order with bFailIfExists.

WriteSetUp gets the destination as the caller named it (0x78421C pushes edi =
sDest, not the resolved copy at [esp+0x10]) plus "foo.bar"; it resolves the
alias itself.  The find pattern and both copy paths use the resolved names.
A failed copy makes the result FALSE and the loop goes on (0x784352).
"""
import struct

import lib_model

CASE = {
    'name': 'CDimm::DirectoryCopyFiles',
    'short': 'CDimm::DirectoryCopyFiles',
    'exe': 0x784170,
    'ours': ('map', '?DirectoryCopyFiles@CDimm@@QAEHABVCString@@0@Z'),
    'convention': 'thiscall', 'this_class': 'CDimm', 'this_size': 0x10,
    'members': (),
    'field_mapped': False,
    'vptr_norm': True,
    'extra': {
        'gchitin_orig': 0x8CF6D8,
        'gchitin_ours': ('map', '?g_pChitin@@3PAVCChitin@@A'),
        'wsu_orig': 0x789480,
        'wsu_ours': ('map', '?WriteSetUp@CDimm@@QAEHABVCString@@AAV2@@Z'),
        'cpf_orig': 0x847278,
        'cpf_ours': ('map', '?CopyFileA@@YAHPBD0H@Z'),
        **lib_model.extra('cstring', 'alias', 'win32'),
    },
    'returns': 'u32',
}

W = dict(alias={'SRC:': 'C:\\src\\', 'DST:': 'C:\\dst\\'}, src=b'SRC:', dst=b'DST:',
         files=['C:\\src\\a.are', 'C:\\src\\b.sto'], dirs=[], setup=1, copy=[1, 1])

SETS = {
    'ok': dict(W),
    # no alias: the names are used as given
    'plain': dict(W, alias={}, src=b'C:\\src\\', dst=b'D:\\out\\'),
    'source-alias-only': dict(W, alias={'SRC:': 'C:\\src\\'}, dst=b'D:\\out\\'),
    # WriteSetUp FALSE: no find at all
    'writefail': dict(W, setup=0),
    # nothing to find: FALSE, and no FindClose
    'findfail': dict(W, files=[]),
    # directories are reported first and skipped
    'dirskip': dict(W, dirs=['C:\\src\\sub']),
    'only-dirs': dict(W, dirs=['C:\\src\\sub', 'C:\\src\\sub2'], files=[]),
    # a failed copy sticks and the rest is still copied
    'copyfail-first': dict(W, copy=[0, 1]),
    'copyfail-last': dict(W, copy=[1, 0]),
}


def build(side, inp, pe, addrs, ctx):
    from machine import BLK_LO, BLK_PTR, Machine, blk_alloc

    BLK_PTR[0] = BLK_LO
    this = blk_alloc(CASE['this_size'])
    src, dst, chitin = blk_alloc(4), blk_alloc(4), blk_alloc(0x10)
    m = Machine(side, pe, addrs[side], CASE['convention'], this, CASE['this_size'],
                [('sSource', src, 4, 'ref'), ('sDest', dst, 4, 'ref')])
    lib = lib_model.Lib(m, side, addrs, files={f: b'' for f in inp['files']},
                        dirs=inp['dirs'], alias=inp['alias'])
    for cell, text in ((src, inp['src']), (dst, inp['dst'])):
        m.uc.mem_write(cell, struct.pack('<I', lib.new_chars(text)))
    m.uc.mem_write(addrs['gchitin_' + side], struct.pack('<I', chitin))
    copies = list(inp['copy'])

    def write_setup(_m, a):
        name = lib.get(a[1])
        lib.put(a[2], name)
        return inp['setup'], [a[0] == this, name]

    def copy_file(_m, a):
        return copies.pop(0), [lib.chars(a[0]), lib.chars(a[1]), a[2]]

    exe = side == 'orig'
    m.add_stub({'name': 'CDimm::WriteSetUp', 'kind': 'code', 'addr': addrs['wsu_' + side],
                'conv': 'thiscall', 'nargs': 2, 'pop': 8, 'action': write_setup})
    m.add_stub({'name': 'CopyFileA', 'kind': 'iat' if exe else 'code',
                'addr': addrs['cpf_' + side], 'conv': 'stdcall' if exe else 'cdecl',
                'nargs': 3, 'pop': 12 if exe else 0, 'action': copy_file})
    return m
