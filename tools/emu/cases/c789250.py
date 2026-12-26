"""0x789250 CDimm::WriteResourceWithData(sDirName, pRes, lpBuf, dwSize): writes
a resource as folder + name.ext and moves its key to that folder: the new id
keeps the low 20 bits and carries the inverted folder number above them.  A
resource in use is only marked (0x7893E7); a free one is dropped and renumbered."""
import struct

import gfx_model as gm
import layout
import lib_model

STUBS = {'Find': (0x786080, '?FindDirectoryInDirectoryList@CDimm@@QAEHABVCString@@@Z', 'thiscall', 1),
         'Add': (0x782240, '?AddToDirectoryList@CDimm@@QAEHABVCString@@H@Z', 'thiscall', 2),
         'Write': (0x789090, '?WriteFile@CDimm@@QAEHABVCString@@0PAXI@Z', 'thiscall', 4),
         'Dump': (0x785C10, '?Dump@CDimm@@QAEHPAVCRes@@HH@Z', 'thiscall', 3),
         'SetID': (0x77E630, '?SetID@CRes@@QAEXI@Z', 'thiscall', 1)}
CASE = gm.case(0x789250, '?WriteResourceWithData@CDimm@@QAEHABVCString@@PAVCRes@@PAXI@Z',
               'CDimm::WriteResourceWithData', 'u32', STUBS)
CASE['extra'].update(lib_model.extra('cstring', 'crt'))
CASE['extra'].update(lib_model.RES_EXTRA)
_B = dict(find=(3, 3), id=0xFFF12345, key_id=0xFFF12345, demands=0, write=1, add=1, ref=b'AR1000\0\0', res=1, entry=1)
SETS = {'moved': {}, 'in-use': dict(demands=1), 'same-id': dict(key_id=0xFFC12345), 'no-entry': dict(entry=0),
        'no-resource': dict(res=0), 'folder-added': dict(find=(80, 5)), 'folder-not-added': dict(find=(80, 5), add=0),
        'folder-0': dict(find=(0, 0)), 'write-fails': dict(write=0), 'write-2': dict(write=2),
        'eight-letters': dict(ref=b'ABCDEFGH'), 'negative-demands': dict(demands=-1)}
SETS = {k: dict(_B, **v) for k, v in SETS.items()}


def build(side, inp, pe, addrs, ctx):
    g = gm.Gfx(side, pe, addrs, ctx, stubs=STUBS, crt=False)
    dimm = gm.CHITIN + g.off('CChitin', 'cDimm')
    find = list(inp['find'])
    folder = g.string(b'temp\\')
    data = g.blob(b'data!')
    at = [0]
    g.on('Find', lambda this, s: (find.pop(0), [this == dimm, lib.get(s)]))
    g.on('Add', lambda this, s, r: (inp['add'], [this == dimm, lib.get(s), r]))
    g.on('Write', lambda this, d, f, b, n: (inp['write'], [this == dimm, lib.get(d), lib.get(f), b == data, n]))
    g.on('Dump', lambda this, r, a, b: (1, [this == dimm, r == at[0], a, b]))
    g.on('SetID', lambda this, i: (0, [this == at[0], hex(i)]))
    m = g.start([0] * 4, this=dimm)
    lib = lib_model.Lib(m, side, addrs)
    res = at[0] = lib_model.plant_res(lib, pe, addrs, dimm, resref=inp['ref'], res_id=inp['id'], entry=bool(inp['entry']))
    # src/CDimmKeyTable.h carries no exe-offset annotations, so g.off cannot
    # resolve the entry on the orig side: ours comes live from the PDB, orig
    # is the exe layout (resRef@0, pRes@8, nID@0xC, cf. plant_res's koff).
    nid = (layout.our_offsets(ctx['pdb'], 'CDimmKeyTableEntry')['nID'][0] if side == 'ours' else 0xC)
    # the case's own CChitin carries the virtual the planted one brought
    chitin = g.read(g.a('gch'), 'I')[0]
    g.write(gm.CHITIN, 'I', g.read(chitin, 'I')[0])
    g.write(g.a('gch'), 'I', gm.CHITIN)
    g.write(res + g.off('CRes', 'field_40'), 'i', inp['demands'])
    key = g.read(res + g.off('CRes', 'm_pDimmKeyTableEntry'), 'I')[0]
    if key:
        g.write(key + nid, 'I', inp['key_id'])
        m.at_end.append(lambda: ['key', hex(g.read(key + nid, 'I')[0])])
    m.at_end.append(lambda: ['flags', hex(g.read(res + g.off('CRes', 'dwFlags'), 'I')[0])])
    for i, v in enumerate((folder, res if inp['res'] else 0, data, 5)):
        m.set_arg('a%d' % i, 0, struct.pack('<I', v))
    return m
