"""0x424BD0 CBaldurChitin::SetSoftSrcKeyBltFast(BOOLEAN a2, BOOLEAN a3).

Soft-src-key-blt-fast ini setter (survey row; ours
src/CBaldurChitin.cpp:1404).  Listing 0x424bd0..0x424c0e (exe, all
boundaries verified):

    mov al, [esp+4]                     arg0 (a2)
    test al, al                         value select: a2 ? "1" : "0"
    mov dl, [esp+8]                     arg1 (a3)
    push esi
    mov [ecx+0x7f2], al                 cVideo.cVidBlitter.m_bSoftSrcKeyBltFast
    mov [ecx+0x8d8], dl                 cVideo.cVidBlitter.field_E6
    mov esi, 0x8a6de0                   "1"
    jne 0x424bf3
    mov esi, 0x8a6ddc                   "0" (al==0)
    mov eax, [ecx] / call [eax+0xa0]    virtual GetIniFileName() (slot 0xa0,
                                        0x424bf5, receiver live)
    push eax / push esi /               ("SoftSrcKeyBltFast" 0x8a6c44,
        push 0x8a6c44 / push 0x8a6d64 / "Program Options" 0x8a6d64)
        call [0x847308]                 WritePrivateProfileStringA IAT
                                        (stdcall pop 16, 0x424c07)
    pop esi / ret 8

ours' source matches 1:1 (same two stores, same ternary, same WPPS
call order).  Ours' nested path lands at the identical offsets -- no
drift this low: exe 0x7F2 = cVideo 0x7EA (CChitin.h:244 pin) +
cVidBlitter 0x8 (CVideo.h:55 pin) + m_bSoftSrcKeyBltFast 0x0
(CVidBlitter.h:36), exe 0x8D8 = same base + field_E6 0xE6
(CVidBlitter.h:45); the +0x24 CBaldurChitin drift (424FF0/4257B0)
lives far above and does not reach cVideo.  build() asserts ours'
live nested offsets == the exe literals via layout.nested_offset.

Comparison surface = call stream + the two blk store lanes + the four
cstr lanes:

* the two BYTE args are pushed as 4-byte stack slots from 1-byte blk
  arg cells (Machine arg_blocks mode 'val', dword = the byte value; the
  exe reads only AL/DL);
* the virtual getter is stubbed at its real address both sides (exe
  0x422de0 / ours map ?GetIniFileName@@UAEPBDXZ, receiver live),
  default ret = a planted "chitin.ini" blk keeping the lpFileName lane
  a live data flow (c426ee0 shape);
* kernel32!WritePrivateProfileStringA -- exe iat slot 0x847308 (stdcall
  pop 16) vs ours code cdecl ?WritePrivateProfileStringA@@YAHPBD000@Z
  pop 0 (c424180 SleepEx rule); all four LPCSTR lanes compared by
  arg_cstr -- 'Program Options' / 'SoftSrcKeyBltFast' / value "1"|"0" /
  ini path must match as cstr: tokens, a wrong ternary arm is a real
  DIFF (the value lane flips per set with arg0);
* the two store lanes (this+0x7F2 / this+0x8D8) are blk writes and
  stay unmasked -- the write VALUES carry arg0/arg1 per set.

`this` is one chitin blk with a planted fake vtable (this+0 -> blk
table, slot +0xa0 -> the per-side getter stub, c42ffd0 pocket rule).

Expected verdicts: all four sets EQUAL -- same stores, same cstr
lanes, same stream.
"""

import struct
from pathlib import Path

CASE = {
    'name': 'CBaldurChitin::SetSoftSrcKeyBltFast',
    'short': 'SetSoftSrcKeyBltFast',
    'exe': 0x424BD0,
    'ours': ('map', '?SetSoftSrcKeyBltFast@CBaldurChitin@@QAEXEE@Z'),
    'convention': 'thiscall',
    'this_class': 'CBaldurChitin',
    'this_size': 0x2000,
    'members': (),
    'field_mapped': False,
    'returns': 'void',
    'extra': {
        'getini': 0x422DE0,        # exe CBaldurChitin::GetIniFileName
        'getini_ours': ('map', '?GetIniFileName@CBaldurChitin@@UAEPBDXZ'),
        'wpps': 0x847308,          # KERNEL32!WritePrivateProfileStringA IAT slot
        'wpps_ours': ('map', '?WritePrivateProfileStringA@@YAHPBD000@Z'),
    },
}


def build(side, inp, pe, addrs, ctx):
    from machine import BLK_LO, BLK_PTR, Machine, blk_alloc
    a = lambda n: addrs[n if side == 'orig' else n + '_ours']
    pdb = Path(pe.path).with_suffix('.pdb')

    if side == 'ours':
        import layout
        # exe stores m_bSoftSrcKeyBltFast at this+0x7F2 and field_E6 at
        # this+0x8D8 (0x424bdb / 0x424be1).  Ours' nested path must land at
        # the same two offsets -- cVideo 0x7EA + cVidBlitter 0x8 + member.
        off_fast = layout.nested_offset(
            pdb, 'CChitin', ('cVideo', 'cVidBlitter', 'm_bSoftSrcKeyBltFast'))
        off_e6 = layout.nested_offset(
            pdb, 'CChitin', ('cVideo', 'cVidBlitter', 'field_E6'))
        assert off_fast == 0x7F2 and off_e6 == 0x8D8

    BLK_PTR[0] = BLK_LO
    size = max(CASE['this_size'], ctx.get('our_end') or 0)
    this = blk_alloc(size)
    vt = blk_alloc(0x10)
    ini = blk_alloc(0x20)
    a1 = blk_alloc(4)
    a2 = blk_alloc(4)
    m = Machine(side, pe, addrs['orig' if side == 'orig' else 'ours'],
                CASE['convention'], this, size,
                [('a1', a1, 4, 'val'), ('a2', a2, 4, 'val')])
    m.set_arg('a1', 0, struct.pack('<I', inp['a1']))
    m.set_arg('a2', 0, struct.pack('<I', inp['a2']))

    # -- plants ------------------------------------------------------------
    m.uc.mem_write(this, struct.pack('<I', vt))
    m.uc.mem_write(vt + 0xA0, struct.pack('<I', a('getini')))
    m.uc.mem_write(ini, b'chitin.ini\x00')

    # -- stubs -------------------------------------------------------------
    m.add_stub({'name': 'CBaldurChitin::GetIniFileName', 'kind': 'code',
                'addr': a('getini'), 'conv': 'thiscall', 'nargs': 0,
                'pop': 0, 'default': {'ret': ini}})
    m.add_stub({'name': 'kernel32!WritePrivateProfileStringA',
                'kind': 'iat' if side == 'orig' else 'code',
                'addr': a('wpps'),
                'conv': 'stdcall' if side == 'orig' else 'cdecl', 'nargs': 4,
                'pop': 16 if side == 'orig' else 0,
                'arg_cstr': [True, True, True, True],
                'default': {'ret': 1}})
    return m


W = dict(a1=0, a2=0)

SETS = {
    'off-off': dict(W),
    'on-off': dict(W, a1=1),
    'off-on': dict(W, a2=1),
    'on-on': dict(W, a1=1, a2=1),
}
