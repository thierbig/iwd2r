"""0x78EC90 CChitin::AllocResObject(int nType) -> CRes* [virtual].

Res-factory switch: exe maps nType through a 6-entry jump table at
0x78EED0 after the range checks -- entry prologue `cmp eax,0x3e8; jg
0x78eddc; je 0x78eda3` peels type 1000 off first, the t>1000 block at
0x78EDDC re-dispatches 1003/1004/1100/default, the jump table covers
t=1..6 with slots 2 and 3 pointing at the SHARED default target
0x78EDEF.  Every branch is the same tail: `push <sizeof>; call operator
new 0x7FC95B (cdecl, caller pops 4); mov [esp+0x10],eax; test eax,eax;
je 0x78eebb (xor eax,eax / ret 4); mov ecx,eax; call <ctor>; restore
fs:[0]; add esp,0xc; ret 4` (SEH frame; per-branch EH-state stores at
[esp+8] -- stack lane dropped by the verdict, c404090 doctrine).

Table (verified dwords in iwd2.exe at 0x78EED0, t=1..6) and ours'
switch (src/CChitin.cpp:1441) agree class-for-class, and the ctor
addresses are the ones our source already names via `// 0xADDR`
comments, so the callee-name rule is satisfied without re-binding:

  1     0x77EB90 CResBitmap   0x6C     4     0x77E6C0 CResWave  0x68
  5     0x4028F0 CResBinary   0x58     6     0x77F330 CResPLT   0x5C
  1000  0x77F3F0 CResCell     0x82     1003  0x780650 CResTile  0x64
  1004  0x780240 CResMosaic   0x64     1100  0x77FC80 CResCellHeader 0x7A
  dflt  0x77E250 CRes         0x50     (2, 3 -> default, both sides)

sizeofs are EQUAL ours<->exe per layout.our_offsets for all nine
classes, so the `push <sizeof>` argument to operator new compares
equal per set -- that comparison IS the assertion; the new block the
stub hands back is planted once per set with BLK_PTR reset at the top
of build(), so both lanes record the same single-plant address as the
stub ret and the function's return value.

Stubs: operator new (cdecl, nargs=1, pop=0 -- caller cleans; a pop=4
desyncs ESP) and the nine out-of-line ctors (thiscall, nargs=0,
pop=0, default ret = the new block) registered simultaneously per
side at their distinct call sites; only the branch's own pair fires.
`new-null-t1` scripts the operator new stub ret to 0 (rets bypasses
default entirely) to prove the exe `test eax,eax; je 0x78eebb` NULL
guard and ours' guard take the same path -- function returns NULL, no
ctor call recorded, on both sides.

Sets: the eight typed branches, t=2 and t=7 plus 9999 into the
default branch (2 via table slot, 7 via `ja default`, 9999 via the
`jg` path), and the NULL-guard flip.
"""

import struct

CASE = {
    'name': 'CChitin::AllocResObject',
    'short': 'AllocResObject: res factory by nType',
    'exe': 0x78EC90,
    'ours': ('map', '?AllocResObject@CChitin@@UAEPAVCRes@@H@Z'),
    'convention': 'thiscall',
    'this_class': None,
    'this_size': 0x200,          # unused by the function on both sides
    'members': (),
    'field_mapped': False,
    'returns': 'ptr',
    'extra': {
        'new_orig': 0x7FC95B,    # operator new (exe)
        'new_ours': ('map', '??2@YAPAXI@Z'),
        'ctor_bmp_orig': 0x77EB90,
        'ctor_bmp_ours': ('map', '??0CResBitmap@@QAE@XZ'),
        'ctor_wav_orig': 0x77E6C0,
        'ctor_wav_ours': ('map', '??0CResWave@@QAE@XZ'),
        'ctor_bin_orig': 0x4028F0,
        'ctor_bin_ours': ('map', '??0CResBinary@@QAE@XZ'),
        'ctor_plt_orig': 0x77F330,
        'ctor_plt_ours': ('map', '??0CResPLT@@QAE@XZ'),
        'ctor_cell_orig': 0x77F3F0,
        'ctor_cell_ours': ('map', '??0CResCell@@QAE@XZ'),
        'ctor_tile_orig': 0x780650,
        'ctor_tile_ours': ('map', '??0CResTile@@QAE@XZ'),
        'ctor_mos_orig': 0x780240,
        'ctor_mos_ours': ('map', '??0CResMosaic@@QAE@XZ'),
        'ctor_hdr_orig': 0x77FC80,
        'ctor_hdr_ours': ('map', '??0CResCellHeader@@QAE@XZ'),
        'ctor_res_orig': 0x77E250,
        'ctor_res_ours': ('map', '??0CRes@@QAE@XZ'),
    },
}

# nType -> (stub key, sizeof); 'dflt' covers 2, 3, 7 and anything else.
TYPES = {
    1: ('bmp', 0x6C), 4: ('wav', 0x68), 5: ('bin', 0x58), 6: ('plt', 0x5C),
    1000: ('cell', 0x82), 1003: ('tile', 0x64), 1004: ('mos', 0x64),
    1100: ('hdr', 0x7A),
}
DFLT = ('res', 0x50)

SETS = {
    't1-bitmap': {'t': 1},
    't4-wave': {'t': 4},
    't5-binary': {'t': 5},
    't6-plt': {'t': 6},
    't1000-cell': {'t': 1000},
    't1003-tile': {'t': 1003},
    't1004-mosaic': {'t': 1004},
    't1100-cellheader': {'t': 1100},
    't2-default-cres': {'t': 2},
    't7-default-cres': {'t': 7},
    't9999-default-cres': {'t': 9999},
    'new-null-t1': {'t': 1, 'newret': 0},
}


def build(side, inp, pe, addrs, ctx):
    from machine import BLK_LO, BLK_PTR, Machine, blk_alloc
    p = struct.pack
    BLK_PTR[0] = BLK_LO
    this = blk_alloc(CASE['this_size'])
    ncell = blk_alloc(4)
    key, size = TYPES.get(inp['t'], DFLT)
    nb = blk_alloc(size)     # sizeof parity ours<->exe makes the pushed
                             # size args equal; same plant both sides
    m = Machine(side, pe, addrs[side], 'thiscall', this, CASE['this_size'],
                [('nType', ncell, 4, 'val')])
    m.set_arg('nType', 0, p('<I', inp['t']))

    new_spec = {'name': 'operator new', 'kind': 'code',
                'addr': addrs['new_' + side], 'conv': 'cdecl',
                'nargs': 1, 'pop': 0, 'inline_ok': False}
    if inp.get('newret') is not None:
        new_spec['rets'] = [inp['newret']]   # NULL-guard flip set
    else:
        new_spec['default'] = {'ret': nb}
    m.add_stub(new_spec)

    for ckey in ('bmp', 'wav', 'bin', 'plt', 'cell', 'tile', 'mos',
                 'hdr', 'res'):
        m.add_stub({'name': 'ctor.' + ckey, 'kind': 'code',
                    'addr': addrs['ctor_' + ckey + '_' + side],
                    'conv': 'thiscall', 'nargs': 0, 'pop': 0,
                    'default': {'ret': nb}, 'inline_ok': False})
    return m
