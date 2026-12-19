"""0x5CE130 CInfinity::FXPrep -- differential emu case.

exe: thiscall, ret 0x14, (CRect& rFXRect, DWORD dwFlags,
INT nDestSurface, const CPoint& ptPos, const CPoint& ptReference).
Listing /tmp/task113/5CE130.asm; ours src/CInfinity.cpp `// 0x5CE130`.
Shape:

  0x5CE13A esi = dwFlags & 0x80.
  guard:    bit set AND [esp+0x30] (nDestSurface) == -1 ->
            0x5CE149 xor eax,eax ret 0x14 (FALSE, no tail call).
  bit set (0x5CE158): receiver = [this+0x1C] pVidMode (0x5CE183);
            computed pt.x = ptPos.x + [this+0x48] rViewPort.left
            - [this+0x90] nCurrentX (0x5CE160-0x5CE173, stored
            [esp+0x14] 0x5CE17C); pt.y = ptPos.y + [this+0x4C]
            rViewPort.top - [this+0x94] nCurrentY (0x5CE180-0x5CE195,
            stored [esp+0x24] 0x5CE198); tail 0x5CE19C call 0x79C770
            CVidInf::FXPrep(rFXRect&, dwFlags, computedPt&,
            ptReference&, &rViewPort) -- pushes 0x5CE16E/0x5CE17B/
            0x5CE18A/0x5CE190/0x5CE197.
  else (0x5CE1AA): receiver [this+0x1C]; eight stack dwords zeroed
            (0x5CE1AD-0x5CE1C9: the two CPoint(0,0) temporaries and
            CRect(0,0,0,0) share the zeroed window, rViewPort-local
            at [esp+0x14..0x20]); same 5-arg tail, stub-supplied ret.

The computed CPoint lives on the stack at identical addresses both
sides -- its stores land in the write lane and the stub captures the
5 passed pointers (rViewPort& = this+0x48, same block both sides).

Fixture: CInfinity this (pVidMode/rViewPort/nCurrentX/nCurrentY via
exe literals 0x1C/0x48/0x90/0x94 orig, LIVE ours via
layout.our_offsets), ref blocks for rFXRect (16B), ptPos (8B),
ptReference (8B), val cells for dwFlags/nDestSurface.  One stub:
CVidInf::FXPrep (exe 0x79C770 / ours map symbol), nargs 5 pop 0x14,
'default' ret controlled per set -- its return flows out as ours'.

Returns 'u32': FALSE guard, stub passthrough both arms.
"""

CASE = {
    'name': 'CInfinity::FXPrep',
    'short': 'FXPrep viewport offset + arm select',
    'exe': 0x5CE130,
    'ours': 'CInfinity::FXPrep',
    'convention': 'thiscall',
    'this_class': 'CInfinity',
    'this_size': 0xA0,
    'members': (),
    'field_mapped': False,
    'returns': 'u32',
    'extra': {
        'fxp_orig': 0x79C770,
        'fxp_ours': ('map', '?FXPrep@CVidInf@@QAEHAAVCRect@@IABVCPoint@@1ABV2@@Z'),
    },
}


def build(side, inp, pe, addrs, ctx):
    import struct
    from pathlib import Path
    from machine import BLK_LO, BLK_PTR, Machine, blk_alloc
    p = struct.pack
    BLK_PTR[0] = BLK_LO
    this = blk_alloc(CASE['this_size'])
    rect = blk_alloc(16)        # rFXRect&
    flg = blk_alloc(4)
    dst = blk_alloc(4)
    pos = blk_alloc(8)          # ptPos&
    ref = blk_alloc(8)          # ptReference&

    m = Machine(side, pe, addrs[side], 'thiscall', this, CASE['this_size'],
                [('rFXRect', rect, 16, 'ref'), ('dwFlags', flg, 4, 'val'),
                 ('nDestSurface', dst, 4, 'val'), ('ptPos', pos, 8, 'ref'),
                 ('ptReference', ref, 8, 'ref')])
    m.set_arg('dwFlags', 0, p('<I', inp['flags']))
    m.set_arg('nDestSurface', 0, p('<i', inp['dest']))

    # per-side offsets: exe literals vs ours' LIVE PDB layout
    if side == 'orig':
        off_vmode, off_vp = 0x1C, 0x48
        off_cx, off_cy = 0x90, 0x94
    else:
        import layout
        pdb = Path(pe.path).with_suffix('.pdb')
        ci = layout.our_offsets(pdb, 'CInfinity')
        off_vmode = ci['pVidMode'][0]
        off_vp = ci['rViewPort'][0]
        off_cx = ci['nCurrentX'][0]
        off_cy = ci['nCurrentY'][0]

    vp = inp.get('vp', (100, 200, 300, 400))
    m.uc.mem_write(rect, p('<4i', 11, 22, 33, 44))
    m.uc.mem_write(pos, p('<2i', inp.get('ptx', 7), inp.get('pty', 9)))
    m.uc.mem_write(ref, p('<2i', 13, 17))
    m.uc.mem_write(this + off_vp, p('<4i', *vp))
    m.uc.mem_write(this + off_cx, p('<i', inp.get('cx', 10)))
    m.uc.mem_write(this + off_cy, p('<i', inp.get('cy', 20)))
    # pVidMode: the stub never derefs the receiver; keep it non-NULL
    # (identical sentinel both sides) so a stray deref faults loudly
    m.uc.mem_write(this + off_vmode, p('<I', 0x5E1D00D))

    m.add_stub({'name': 'fxp', 'addr': addrs['fxp_' + side],
                'kind': 'code', 'conv': 'thiscall', 'nargs': 5,
                'pop': 0x14, 'default': {'ret': inp['fxp']}})
    return m


SETS = {
    # dwFlags&0x80 set AND nDestSurface==-1 -> FALSE, no tail call
    # (0x5CE149)
    'A-guard-m1-false': dict(flags=0x80, dest=-1, fxp=1),
    # bit set: computed pt = pt + rViewPort.topleft - nCurrentXY
    # = (7+100-10, 9+200-20) = (97, 189); stub passthrough TRUE
    'B-bitset-basic': dict(flags=0x81, dest=3, fxp=1),
    # negative sums: vp (-50,-60,..), current (70,80), pt (-5,-7)
    # -> computed (-125,-147)
    'C-bitset-negative': dict(flags=0x80, dest=0, fxp=1,
                              vp=(-50, -60, -40, -30), cx=70, cy=80,
                              ptx=-5, pty=-7),
    # bit clear -> else arm: zeroed CPoint/CRect temporaries, same
    # tail (0x5CE1AA), TRUE passthrough
    'D-else-zeros': dict(flags=0, dest=0, fxp=1),
    # bit clear (other flag bit only), stub returns FALSE
    'E-else-otherbit-false': dict(flags=0x40, dest=0, fxp=0),
    # bit set, dest != -1, stub returns FALSE -> passthrough FALSE
    'F-bitset-fxp-false': dict(flags=0x80, dest=1, fxp=0),
}
