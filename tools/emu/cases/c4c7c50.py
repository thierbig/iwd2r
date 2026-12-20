"""0x4C7C50 CGameObject::CompressTime(UINT dt), emulated against our
port of the same method (src/CGameObject.cpp CGameObject::CompressTime,
built ?CompressTime@CGameObject@@UAEEI@Z 0x5957a0).

Shape (exe 0x4C7C50..0x4C7C8E, listing this case's recon): read the
two threshold bytes -- exe byte [0x84ec0c]=15 and [0x84ec0d]=60
(0x4c7c55/0x4c7c5d), imul -> 900; ours byte [0xc79851]=60 and
[0xc79850]=15 (0x5957a3/0x5957aa), imul -> 900 (same product, same
frozen data both sides).  If dt <= 900 each side enters its assert
arm; otherwise the object's virtual slot 0x48 is called -- exe
`mov edx,[esi]; call [edx+0x48]` (0x4c7c84/0x4c7c88), ours
`mov eax,[ecx]; call [eax+0x48]` (0x5957b9/0x5957bb) -- then
`xor al,al; pop; ret 4` (returns FALSE in AL; the upper EAX bits are
dead register garbage on both sides -- exe leaves `or eax,-1`'s
0xffffff00 there on the full path, ours leaves the stub return -- so
the case declares 'u8' and compares exactly the AL byte the callers
read).

Waivers, all listing-verified:
1.  The slot-0x48 virtual is RemoveFromArea on both sides (exe vtable
    ??_7CGameObject 0x8486b0 slot 0x48 -> 0x4c7f60; ours ??_7CGameObject
    0xc586cc slot 0x48 -> ILT 0x41f1ae -> 0x596050).  The case plants a
    fake vtable block (identical blk address both sides) with slot 0x48
    = each side's REAL RemoveFromArea, so the real body runs under the
    emu and its teardown is compared end to end.
2.  Assert arm NOT driven (dt=1000 > 900 in every set): exe's release
    UtilAssert 0x780c00 (0x4c7c7c, args 0xd2/0x8ab240/0x8ab284/0)
    RETURNS and falls through to the virtual call at 0x4c7c84; ours'
    UTIL_ASSERT expands fatal (call ILT 0x4069ec -> 0x815b00 at
    0x5957d5 then int3 -- never returns).  This is the established
    UTIL_ASSERT macro-parity divergence (ours keeps asserts fatal;
    never copy UB / keep the guard), so the dt<=900 path is left
    undriven on purpose; the dt>900 path is the only reachable
    branch-driven path and it is fully driven.
3.  Threshold data parity is frozen, not planted: the bytes live in
    each side's own mapped image (exe [0x84ec0c]=0x0f, [0x84ec0d]=0x3c;
    ours [0xc79850]=0x0f, [0xc79851]=0x3c) and the body reads them
    itself -- the compare therefore also proves the DATA matches,
    without the case ever pinning an ours-side data address as a
    fixture literal.
4.  Inside the real RemoveFromArea the CGameArea::RemoveObject seam is
    stubbed COMPARED (exe 0x477550 / ours ?RemoveObject@CGameArea@@
    QAEXPAU__POSITION@@EH@Z), receiver+3 args compared -- the same
    seam case c4c7f60 verified end to end; its write-ORDER swap waiver
    (exe x/area/y/z vs ours area/x/y/z clears) applies to the 'full'
    set and gives it the EQUAL(state) ceiling documented there.
5.  Return width 'u8': both bodies end `xor al,al` (FALSE in AL); the
    upper EAX bits are dead on both sides (exe: `or eax,0xffffffff`
    from RemoveFromArea's x-clear survives in EAX on the full path;
    ours: the RemoveObject stub return).  CompressTime's own contract
    is the AL byte -- 'u8' compares exactly that.
6.  ours-side offsets are read live from the build PDB via layout
    (CGameObject m_pArea / m_posVertList / m_listType / m_id / m_pos /
    m_posZ); the exe-side offsets are frozen listing literals
    (0x12 / 0x16 / 0x1A / 0x5C / 6 / 0xA / 0xE).

Undriven: the dt<=900 assert arm (waiver 2 -- fatal on ours, returns
on the exe).  Everything past the threshold check is driven in both
sets (plain: NULL-area early return inside the real RemoveFromArea,
zero writes; full: the full teardown path including the RemoveObject
call).
"""
import struct
from pathlib import Path

import layout

pack = struct.pack

CASE = {
    'name': 'CGameObject::CompressTime',
    'short': 'compress: if dt > 15*60 call the RemoveFromArea virtual',
    'exe': 0x4C7C50,
    'ours': ('map', '?CompressTime@CGameObject@@UAEEI@Z'),
    'convention': 'thiscall',
    'this_class': 'CGameObject',
    'this_size': 0x68,
    'members': (),
    'field_mapped': False,
    'returns': 'u8',
    'image': [],
    'extra': {
        'ro_orig': 0x477550,
        'ro_ours': ('map', '?RemoveObject@CGameArea@@QAEXPAU__POSITION@@EH@Z'),
        'rfa_orig': 0x4C7F60,
        'rfa_ours': ('map', '?RemoveFromArea@CGameObject@@UAEXXZ'),
    },
}

W = {'dt': 1000, 'has_area': True, 'has_vl': True, 'lt': 2, 'id': 0x1234,
     'x': -2, 'y': -3, 'z': 5}

SETS = {
    # detached object: the real RemoveFromArea early-returns (zero
    # writes) -> strict EQUAL end to end.
    'plain': dict(W, has_area=False, has_vl=False),
    # attached object: full teardown path incl. the RemoveObject seam.
    'full': dict(W),
}


def build(side, inp, pe, addrs, ctx):
    from machine import BLK_LO, BLK_PTR, Machine, blk_alloc

    BLK_PTR[0] = BLK_LO

    size = max(CASE['this_size'], ctx.get('our_end') or 0)
    obj = blk_alloc(size)
    vt = blk_alloc(0x100)
    dtb = blk_alloc(4)
    area = blk_alloc(0x100)
    vlist = blk_alloc(0x100)

    m = Machine(side, pe, addrs[side], 'thiscall', obj, CASE['this_size'],
                [])
    m.arg_blocks = [('dt', dtb, 4, 'val')]

    if side == 'orig':
        go = {'m_pArea': 0x12, 'm_posVertList': 0x16, 'm_listType': 0x1A,
              'm_id': 0x5C, 'm_pos': 6, 'm_posZ': 0xE}
    else:
        pdb = Path(pe.path).with_suffix('.pdb')
        eo = layout.our_offsets(pdb, 'CGameObject')
        go = {k: eo[k][0] for k in ('m_pArea', 'm_posVertList',
                                    'm_listType', 'm_id', 'm_pos', 'm_posZ')}

    # zero the object, then plant exactly what the set asks for.
    m.uc.mem_write(obj, b'\x00' * size)
    area_ptr = area if inp['has_area'] else 0
    vlist_ptr = vlist if inp['has_vl'] else 0
    m.uc.mem_write(obj + go['m_pArea'], pack('<I', area_ptr))
    m.uc.mem_write(obj + go['m_posVertList'], pack('<I', vlist_ptr))
    m.uc.mem_write(obj + go['m_listType'], pack('<B', inp['lt']))
    m.uc.mem_write(obj + go['m_id'], pack('<I', inp['id']))
    m.uc.mem_write(obj + go['m_pos'], pack('<ii', inp['x'], inp['y']))
    m.uc.mem_write(obj + go['m_posZ'], pack('<i', inp['z']))
    # fake vtable: slot 0x48 = each side's REAL RemoveFromArea (waiver 1).
    m.uc.mem_write(obj, pack('<I', vt))
    m.uc.mem_write(vt + 0x48, pack('<I', addrs['rfa_' + side]))
    m.uc.mem_write(dtb, pack('<I', inp['dt']))

    # inside the real RemoveFromArea (waiver 4).
    m.add_stub({'name': 'CGameArea::RemoveObject', 'kind': 'code',
                'addr': addrs['ro_' + side], 'conv': 'thiscall',
                'nargs': 3, 'pop': 12,
                'arg_masks': [None, None, None, None],
                'default': {'ret': 0}})

    return m
