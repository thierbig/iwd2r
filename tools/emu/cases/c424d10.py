"""0x424D10 CBaldurChitin::SetSoftMirrorBlt(BOOLEAN a2, BOOLEAN a3).

Soft-blt ini setter, another clone of the verified
0x424BD0 SetSoftSrcKeyBltFast shape (survey row; ours
src/CBaldurChitin.cpp).  Listing 424d10..0x424d50 (exe, all boundaries
verified):

    mov al, [esp+4] / test al, al       value select: a2 ? "1" : "0"
    mov dl, [esp+8] / push esi
    mov [ecx+0x7F6], al               cVideo.cVidBlitter.m_bSoftMirrorBlt (0x424d1b)
    mov [ecx+0x8d8], dl                 cVidBlitter.field_E6 (0x424d21)
    mov esi, 0x8a6de0 "1" / jne 0x424d33 / mov esi, 0x8a6ddc "0"
    mov eax, [ecx] / call [eax+0xa0]    virtual GetIniFileName() (0x424d35,
                                        receiver live)
    push eax / push esi /               (SoftMirrorBlt 0x8a6c68,
        push 0x8a6c68 / push 0x8a6d64 / "Program Options" 0x8a6d64)
        call [0x847308]                 WritePrivateProfileStringA IAT
                                        (0x424d47, stdcall pop 16)
    pop esi / ret 8 (0x424d4e)

Same comparison surface as c424bd0: the two BYTE args pushed as 4-byte
stack slots from 1-byte blk arg cells, the two blk store lanes
(this+0x7F6 / this+0x8D8, write VALUES carry arg0/arg1 per set), the
stubbed virtual getter (exe 0x422de0 / ours map ?GetIniFileName@CBaldurChitin@@UAEPBDXZ,
receiver live, planted "chitin.ini" blk), and kernel32!WritePrivateProfileStringA
(exe iat slot 0x847308 stdcall pop 16 vs ours code cdecl
?WritePrivateProfileStringA@@YAHPBD000@Z pop 0) with all four LPCSTR
lanes compared by arg_cstr -- 'Program Options' / 'SoftMirrorBlt' /
value "1"|"0" / ini path; a wrong ternary arm is a real DIFF (the value
lane flips per set with arg0).

exe 0x7F6 = cVideo 0x7EA (CChitin.h:244 pin) + cVidBlitter 0x8
(CVideo.h:55 pin) + m_bSoftMirrorBlt 0x4 (CVidBlitter.h:40); exe
0x8D8 = same base + field_E6 0xE6 (CVidBlitter.h:45).  build() asserts
ours' live nested offsets == the exe literals via layout.nested_offset.

Expected verdicts: all four sets EQUAL -- same stores, same cstr lanes,
same stream.
"""

import struct
from pathlib import Path

CASE = {
    'name': 'CBaldurChitin::SetSoftMirrorBlt',
    'short': 'SetSoftMirrorBlt',
    'exe': 0x424D10,
    'ours': ('map', '?SetSoftMirrorBlt@CBaldurChitin@@QAEXEE@Z'),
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
            pdb, 'CChitin', ('cVideo', 'cVidBlitter', 'm_bSoftMirrorBlt'))
        off_e6 = layout.nested_offset(
            pdb, 'CChitin', ('cVideo', 'cVidBlitter', 'field_E6'))
        assert off_fast == 0x7F6 and off_e6 == 0x8D8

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
