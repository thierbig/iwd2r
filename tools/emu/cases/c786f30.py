"""CDimm::LocalGetResourceSize (exe 0x786F30) - DWORD thiscall(CRes* pRes),
ret 4: the size of a resource that is a loose file in one of the extra folders.

  0x786F82  no resource -> 0
  0x786F8D  a fixed-size type answers for itself (anything but -1)
  0x786FD8  no key table entry -> 0
  0x787068  the folder is number ~id >> 20 of the list (unsigned shift)
  0x787105  folder + name + "." + type opened read-only, flags 0x8000; its
            length, or 0 when it is not there (0x787122)

Runs on the model file system of tools/emu/lib_model.py: the path opened is
compared by content.
"""
import struct

import lib_model

CASE = {
    'name': 'CDimm::LocalGetResourceSize',
    'short': 'CDimm::LocalGetResourceSize',
    'exe': 0x786F30,
    'ours': ('map', '?LocalGetResourceSize@CDimm@@QAEIPAVCRes@@@Z'),
    'convention': 'thiscall', 'this_class': 'CDimm', 'this_size': 0x10,
    'members': (),
    'field_mapped': False,
    'vptr_norm': True,
    'extra': {**lib_model.RES_EXTRA,
              **lib_model.extra('cstring', 'cfile', 'mem_ours')},
    'returns': 'u32',
}

FILES = {'override\\AR1000.ARE': b'x' * 77}
SETS = {
    'null': dict(null=True),
    'fixed-size': dict(size=0x1000, files=FILES),
    'fixed-size-zero': dict(size=0, files=FILES),
    'fixed-size-negative': dict(size=-2, files=FILES),
    'no-entry': dict(entry=False, files=FILES),
    'file': dict(files=FILES),
    'file-empty': dict(files={'override\\AR1000.ARE': b''}),
    'file-missing': dict(files={}),
    'folder-1': dict(res_id=0xFFE00000, files=FILES),
    'folder-of-archive-id': dict(res_id=0x00000005, files=FILES),
    'folder-no-slash': dict(folder=b'mods', files={'modsAR1000.ARE': b'abc'}),
    'folder-not-found': dict(folder=None, files={'AR1000.ARE': b'abc'}),
    'name-8': dict(resref=b'ABCDEFGH', rtype=0xFFFF, ext=b'2DA',
                   files={'override\\ABCDEFGH.2DA': b'12345678'}),
    'name-empty': dict(resref=b'\0' * 8, files={'override\\.ARE': b'1'}),
    'type-unknown': dict(ext=b'', files={'override\\AR1000.': b'1234'}),
}


def build(side, inp, pe, addrs, ctx):
    from machine import Machine, blk_alloc

    this, arg = blk_alloc(CASE['this_size']), blk_alloc(4)
    m = Machine(side, pe, addrs[side], 'thiscall', this, CASE['this_size'],
                [('pRes', arg, 4, 'val')])
    inp = dict(inp)
    null, files = inp.pop('null', False), inp.pop('files', None)
    lib = lib_model.Lib(m, side, addrs, files=files)
    res = lib_model.plant_res(lib, pe, addrs, this, **inp)
    m.uc.mem_write(arg, struct.pack('<I', 0 if null else res))
    return m
