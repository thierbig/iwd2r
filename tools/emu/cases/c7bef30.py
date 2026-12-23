"""0x7BEF30 CVidPalette::SetType(nType).

Field writes then the three-way switch.  exe decode (annotate.py,
0x7BEF30-0x7BF019): word [+0x14]=nType (0x7bef3a), dword [+0x18]=0
(m_bSubRangesCalculated, 0x7bef45), byte [+0x16]=1 (m_bPaletteOwner,
0x7bef48); nType==0 -> [+8]=0, [+0xC]=-1 (0x7bf00d); nType==1 ->
[+0xC]=0x100 first (0x7bef75), delete old [+8] when nonzero
(operator_delete 0x7FC984, cdecl caller-cleans, 0x7bef80), operator_new
0x7FC95B(0x100<<2=0x400) -> [+8] (0x7bef8f), then the INLINED
g_pChitin->GetCurrentVideoMode walk (0x7bef98-0x7befb2, [0x8CF6D8] ->
[+0x3C4] NULL-guarded -> [+4]) and a VIRTUAL call [edx+0xDC] on the
mode (GetTransparentColor, vtable 0x85DE58 slot 0x37 = 0x799E50,
`mov eax,0xff00; ret` on both sides) whose 0xFF00 lands as byte
[+2]=al (R 0x00), [+1]=ah (G 0xFF), [+0]=shr16 (B 0x00); entries 1-3
rgb zeroed at +4/+8/+0xC (reserved bytes +7/+B/+F left as operator_new
garbage).  nType>=2 -> CUtil::UtilAssert 0x780C00 (NOT driven here:
noreturn termination records (name, args) and the assert args are
__LINE__/__FILE__, ours' literals differ from the exe's 0x1C6 /
0x8bd6e0 by construction).

Fixtures: operator_new stubbed `bump_new` BOTH sides (identical arena
addresses/contents, so the untouched reserved bytes compare); operator
delete stubbed inline_ok no-action BOTH sides (ours is the sized
??3@YAXPAXI@Z, exe the unsized 0x7FC984 -- recorded shapes would never
match; the delete-vs-not split still shows in the per-set calls count).
The fake vtable points at each side's REAL GetTransparentColor.
Ours (src/CVidPalette.cpp:571) matches arm-for-arm; it makes real
GetCurrentVideoMode + virtual GetTransparentColor calls where the exe
inlines the first and both run the second.
"""

import struct

CASE = {
    'name': 'CVidPalette::SetType',
    'short': 'SetType: nType switch, delete-guard, transcolor entry 0',
    'exe': 0x7BEF30,
    'ours': ('map', '?SetType@CVidPalette@@QAEXG@Z'),
    'convention': 'thiscall',
    'this_class': 'CVidPalette',
    'this_size': 0x24,
    'members': (),
    'field_mapped': False,
    'vptr_norm': False,
    'returns': 'void',
    'extra': {
        'nw': 0x7FC95B,                       # exe operator_new
        'nw_ours': ('map', '??2@YAPAXI@Z'),
        'dl': 0x7FC984,                       # exe operator_delete (unsized)
        'dl_ours': ('map', '??_V@YAXPAX@Z'),  # ours sized operator delete
        'gt': 0x799E50,                       # exe CVidMode::GetTransparentColor
        'gt_ours': ('map', '?GetTransparentColor@CVidMode@@UAEIXZ'),
        'chitin_orig': 0x8CF6D8,
        'chitin_ours': ('map', '?g_pChitin@@3PAVCChitin@@A'),
    },
}


def build(side, inp, pe, addrs, ctx):
    from machine import BLK_PTR, BLK_LO, Machine, blk_alloc
    a = lambda n: addrs[n if side == 'orig' else n + '_ours']
    BLK_PTR[0] = BLK_LO
    chitin = blk_alloc(0x1000)
    eng = blk_alloc(0x40)
    vm = blk_alloc(0x100)
    fvt = blk_alloc(0xE0)
    this = blk_alloc(0x24)
    nt = blk_alloc(4)
    m = Machine(side, pe, addrs[side], 'thiscall', this, 0x24,
                [('nType', nt, 4, 'val')])
    m.set_arg('nType', 0, struct.pack('<I', inp['nType']))
    m.add_stub({'name': 'operator_new', 'kind': 'code', 'addr': a('nw'),
                'conv': 'cdecl', 'nargs': 1, 'pop': 0,
                'arg_masks': [None], 'action': 'bump_new'})
    m.add_stub({'name': 'operator_delete', 'kind': 'code', 'addr': a('dl'),
                'conv': 'cdecl',
                'nargs': 1 if side == 'orig' else 2, 'pop': 0,
                'inline_ok': True})
    m.uc.mem_write(this, b'\x99' * 0x24)
    m.uc.mem_write(this + 8, struct.pack('<I', inp['oldpal']))
    m.uc.mem_write(chitin, b'\x99' * 0x1000)
    m.uc.mem_write(addrs['chitin_' + side], struct.pack('<I', chitin))
    m.uc.mem_write(chitin + 0x3C4, struct.pack('<I', eng))
    m.uc.mem_write(eng, b'\x77' * 0x40)
    m.uc.mem_write(eng + 4, struct.pack('<I', vm))
    m.uc.mem_write(vm, b'\x66' * 0x100)
    m.uc.mem_write(vm, struct.pack('<I', fvt))
    m.uc.mem_write(fvt, b'\x44' * 0xE0)
    m.uc.mem_write(fvt + 0xDC, struct.pack('<I', a('gt')))
    return m


SETS = {
    # TYPE_RESOURCE: old palette pointer nonzero but NOT deleted
    'type-0-oldpal': dict(nType=0, oldpal=0x70000000),
    # TYPE_RANGE realloc: delete old, new 0x400 block, entry 0 = 00 FF 00
    'type-1-realloc': dict(nType=1, oldpal=0x70000000),
    # TYPE_RANGE with NULL old palette: delete guard must not fire
    'type-1-nullpal': dict(nType=1, oldpal=0),
}
