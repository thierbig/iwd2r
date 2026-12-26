"""CDimm::FindFileInDirectoryList (exe 0x786180) - BOOL thiscall(const CString&
sFile, CString& sDir), ret 8: the first extra folder that holds a file.

0x7861B7 walks m_lDirectories; 0x7861E2 looks for folder + file (the folder is
the left operand: `push ebp` the file, then `push edx` the folder); 0x78620A the
first hit is copied to the output (0x786252) and ends the walk with TRUE.  No
hit -> FALSE, output untouched.

Runs on the model file system of tools/emu/lib_model.py: the names looked for
are compared by content.
"""
import struct

import lib_model

CASE = {
    'name': 'CDimm::FindFileInDirectoryList',
    'short': 'CDimm::FindFileInDirectoryList',
    'exe': 0x786180,
    'ours': ('map', '?FindFileInDirectoryList@CDimm@@QAEHABVCString@@AAV2@@Z'),
    'convention': 'thiscall', 'this_class': 'CDimm', 'this_size': 0x2A8,
    'members': (),
    'field_mapped': False,
    'vptr_norm': True,
    'extra': lib_model.extra('cstring', 'cfilefind', 'mem_ours'),
    'returns': 'u32',
}

DIRS = (b'override\\', b'mods\\', b'music')
SETS = {
    'empty-list': dict(dirs=(), files=['override\\a.bif']),
    'hit-first': dict(files=['override\\a.bif']),
    'hit-second': dict(files=['mods\\a.bif']),
    'hit-both': dict(files=['mods\\a.bif', 'override\\a.bif']),
    'hit-last-no-slash': dict(files=['musica.bif']),
    'miss': dict(files=['other\\a.bif', 'a.bif', 'a.bifmods\\']),
    'file-with-folder': dict(file=b'data\\a.bif', files=['mods\\data\\a.bif']),
    'file-empty': dict(file=b'', files=['music']),
}


def build(side, inp, pe, addrs, ctx):
    from pathlib import Path

    from machine import Machine, blk_alloc

    head = 0x27C                       # m_lDirectories 0x278, m_pNodeHead +4
    if side == 'ours':
        import layout
        pdb = Path(pe.path).with_suffix('.pdb')
        head = (layout.our_offsets(pdb, 'CDimm')['m_lDirectories'][0]
                + layout.our_offsets(pdb, 'CList<CString,CString>')['m_pNodeHead'][0])
    this, name, out = blk_alloc(CASE['this_size']), blk_alloc(4), blk_alloc(4)
    dirs = inp.get('dirs', DIRS)
    nodes = [blk_alloc(12) for _ in dirs]
    m = Machine(side, pe, addrs[side], 'thiscall', this, CASE['this_size'],
                [('sFile', name, 4, 'ref'), ('sDir', out, 4, 'ref')])
    lib = lib_model.Lib(m, side, addrs, files={f: b'' for f in inp['files']})
    m.uc.mem_write(name, struct.pack('<I', lib.new_chars(inp.get('file', b'a.bif'))))
    m.uc.mem_write(out, struct.pack('<I', lib.new_chars(b'old')))
    for i, d in enumerate(dirs):       # CNode: pNext, pPrev, data
        m.uc.mem_write(nodes[i], struct.pack(
            '<III', nodes[i + 1] if i + 1 < len(nodes) else 0, nodes[i - 1] if i else 0,
            lib.new_chars(d)))
    m.set_this(head, struct.pack('<I', nodes[0] if nodes else 0))
    return m
