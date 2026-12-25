"""Differential emu case: CWorldMap::sub_55A450(CString) @ 0x55A450.

Body (docs/evidence/55A450.md): 246 bytes 0x55A450-0x55A543, private
thiscall, one by-value CString param (param-slot-value fixture: the slot
holds m_pchData, blob is CStringData-shaped). Map-number lookup for
world-map area resrefs: len<=3 (exe 0x55a470, ecx=[eax-8]) or a NUL in
bytes 0..2 (exe 0x55a479-85) -> 0; else nNumber = atoi(sResArea.Mid(2))
(exe Mid call 0x55a492 -> 0x7fa93d one-arg, atoi call 0x55a49c ->
0x7e7b8e); nNumber < 4000 (cmp 0xfa0, exe 0x55a4a4) -> 0; nNumber < 6000
(cmp 0x1770, exe 0x55a4dd) -> 1; else 2 (exe 0x55a533). VC6 SEH frame
(push -1 / scope 0x81e820 / fs:[0]) with per-arm temp+arg dtors
(0x7fcc1a): the <4000 arm dtors temp at 0x55a4b3 then falls into the
shared arg-dtor 0x55a4b8/xor-eax tail; <6000 arm 0x55a4ec/0x55a4fd -> 1;
>=6000 arm 0x55a519/0x55a52a -> 2. The exe RVOs Mid(2) into a caller
frame temp (sret pushed at 0x55a48d = the push-ecx home, ecx=&arg at
0x55a48e) and passes the temp's m_pchData to atoi (0x55a497
ecx=[esp+4]); ours (compat/mfc_string.obj Mid out-of-line per the build
map) does the same against its own frame.

Fixture: c5840e0 precedent -- Mid is mechanism-stubbed on BOTH sides
under the same name (one-arg shape: stack = [sret, nFirst], thiscall
pop 8) delivering the substring through rets_writes into the caller's
sret slot ('ret': 'arg0'), with the substring CStringData planted per
side at identical BLK addresses, so atoi's arg (the temp's m_pchData)
compares NATIVELY -- no mask. atoi is recorded on both sides (exe CRT
thunk 0x7e7b8e / ours ucrt import) and its rets are scripted from the
same integer the sim parses, so the 4000/6000 boundary decisions compare
through the real return-value stream. The temp/arg CString dtors are
inline_ok (the exe dtors 2x per long arm through 0x7fcc1a; ours dtors
through ??1CString@@QAE@XZ; per-side compiler traffic, c5840e0 opass/dtor
precedent -- no opass here: the Mid result feeds atoi directly as a
temporary, no assignment). The SEH frame never fires (no exceptions);
the fs:[0] swaps are harnessed. this (CWorldMap) is never dereferenced.

All seven sets exercise the four return arms: len<=3, NUL-in-prefix,
<4000 (with the exact-4000 boundary), 4000..5999, >=6000.
"""

import struct

CASE = {
    'name': 'CWorldMap::sub_55A450',
    'short': 'map_lookup',
    'exe': 0x55A450,
    'ours': 'CWorldMap::sub_55A450',
    'convention': 'thiscall',
    'this_class': 'CWorldMap',
    'this_size': 0x40,
    'members': (),
    'field_mapped': True,
    'returns': 'u32',
    'extra': {
        'mid_orig': 0x7FA93D, 'mid_ours': ('map', '?Mid@CString@@QBE?AV1@H@Z'),
        'atoi_orig': 0x7E7B8E, 'atoi_ours': ('map', '?iwd2r_atol@@YAHPBD@Z'),
        'dtor_orig': 0x7FCC1A, 'dtor_ours': ('map', '??1CString@@QAE@XZ'),
    },
}


def _mid_reaches(cmd):
    """Mirror of the exe gate: len>3 and bytes 0..2 all non-NUL."""
    return len(cmd) > 3 and cmd[0] != 0 and cmd[1] != 0 and cmd[2] != 0


SETS = {
    'ar2000': dict(cmd=b'AR2000'),   # atoi 2000 < 4000        -> 0
    'ar4000': dict(cmd=b'AR4000'),   # exact 4000 boundary     -> 1
    'ar4500': dict(cmd=b'AR4500'),   # 4000..5999              -> 1
    'ar6100': dict(cmd=b'AR6100'),   # >= 6000                 -> 2
    'short3': dict(cmd=b'AR1'),      # len<=3 arm, no Mid/atoi -> 0
    'nulmid': dict(cmd=b'A\x00R6'),  # byte[1]==0 arm          -> 0
    'empty': dict(cmd=b''),          # len 0 arm               -> 0
}


def build(side, inp, pe, addrs, ctx):
    from machine import BLK_LO, BLK_PTR, Machine, blk_alloc
    BLK_PTR[0] = BLK_LO
    this = blk_alloc(0x40)  # never dereferenced; sanity window only
    cmd = inp['cmd']
    n = len(cmd)
    reach = _mid_reaches(cmd)
    # 12 spare tail bytes per blob: plant() writes the 12-byte header
    # BEFORE the data pointer, so the next block's header must clear this
    # blob's data end (c5840e0 set4 lesson).
    blob = blk_alloc(25 + n)
    midp = blk_alloc(25 + (n - 2)) if reach else None
    m = Machine(side, pe, addrs[side], 'thiscall', this, 0x40,
                # Slot width is the 4-byte param slot itself (c583e60
                # precedent); 'ref' pushes the address = m_pchData.
                [('sResArea', blob + 12, 4, 'ref')])

    def plant(ptr, data):
        m.uc.mem_write(ptr - 12, struct.pack('<iii', 1, len(data), 0x40)
                       + data + b'\0')

    plant(blob + 12, cmd)
    # 0x100 NUL padding past the terminator so any scan past the NUL sees
    # the same zeros both sides (c5840e0 set9 lesson).
    m.uc.mem_write(blob + 12 + n + 1, bytes(0x100))
    if midp is not None:
        plant(midp, cmd[2:])

    # Temp/arg dtors: inline_ok compiler traffic, per-side frames -> mask ecx.
    m.add_stub({'name': 'dtor', 'kind': 'code', 'addr': addrs['dtor_' + side],
                'conv': 'thiscall', 'nargs': 0, 'pop': 0, 'arg_masks': [0],
                'inline_ok': True, 'default': {'ret': 0}})

    # Mid(int): sret stub; substring planted at identical BLK addr, so the
    # m_pchData the caller hands to atoi compares natively.
    mid_spec = {'name': 'mid', 'kind': 'code', 'addr': addrs['mid_' + side],
                'conv': 'thiscall', 'nargs': 2, 'pop': 8,
                'ret': 'arg0', 'arg_masks': [None, 0], 'inline_ok': True}
    if midp is not None:
        mid_spec['rets_writes'] = [[(0, [midp])]]
    else:
        mid_spec['default'] = {'ret': 0}
    m.add_stub(mid_spec)

    # CRT atoi: recorded, rets scripted from the sim-parsed integer; static
    # CRT thunk on the exe side, IAT slot on ours (c5840e0 precedent).
    m.add_stub({'name': 'atoi',
                'kind': 'iat' if side == 'ours' else 'code',
                'addr': addrs['atoi_' + side],
                'conv': 'cdecl', 'nargs': 1, 'pop': 0,
                'rets': [int(cmd[2:])] if reach else [0]})
    return m
