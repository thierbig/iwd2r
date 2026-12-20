"""0x7B68B0 CVidBlitter::BltFast(lpDDSurface, dwX, dwY, lpDDSrcSurface,
lpSrcRect, dwTrans) [thiscall, ret 0x18].

Pure dispatch + local-RECT construction (exe 0x7B68B0..0x7B695D):
dwTrans = [esp+0x18] @0x7b68b0; `test dl,1` @0x7b68b7 (DDBLTFAST_SRCCOLORKEY).
  set   -> both arms build a LOCAL dest RECT at [esp+0x20] (left=dwX,
           top=dwY, right=dwX+rect.right-rect.left @0x7b68d2-0x7b68df,
           bottom=dwY+rect.bottom-rect.top @0x7b68dc-0x7b68f6) and push
           lpDDSurface, &dest, lpDDSrcSurface, lpSrcRect, dwTrans, 0;
           srckey arm calls [ecx+0xfc] @0x7b6902 (m_pfnSrcKeyBltFast),
  clear -> same construction, calls [ecx+0xf8] @0x7b6950
           (m_pfnBltFast).  `ret 0x18` @0x7b690f/0x7b695d.
Ours src/CVidBlitter.cpp:122-157 is branch-for-branch identical (same
member-pointer slots, same push order, NULL lpDDBLTFX).

The slots are planted with the soft-fast configuration Init writes
(m_bSoftBltFast -> 0xF8=SoftBlt 0x7b7280 per 0x7b69f0, m_bSoftSrcKeyBltFast
-> 0xFC=SoftSrcKeyBlt 0x7b74f0 per 0x7b69de) and stubbed AT the real
per-side addresses, so the call stream records WHICH slot was dispatched by
stub name: a swapped 0xF8/0xFC plant, a wrong bit test, or a wrong mask
shows up as a DIFF in the sets below.  Each stub is action='copy_n' n=16:
it copies the callee's second stack arg (&dest, the locally-built RECT)
into the first (lpDDSurface block) -- the 16 dest bytes land in the
compared write sequence / final state at identical per-side block
addresses, so wrong rect arithmetic (right/bottom deltas, x/y offsets)
diffs byte-wise.  lpSrcRect is compared by arg_cstr (planted
NUL-terminated block -> the 16 pointed-to bytes, pointer-independent);
the &dest pointer itself is masked to 0 (each image's stack local sits at
a different address; its CONTENT is what copy_n captures).

Sets vary the SRCCOLORKEY bit (with DDBLTFAST_WAIT 0x100 as noise) to
cover both dispatch arms and dwX/dwY to value-check the rect math (the
planted src rect has right-left=0x11111111 != bottom-top=0x12111111, so a
swapped right/bottom formula cannot cancel out).
"""

CASE = {
    'name': 'CVidBlitter::BltFast',
    'short': 'blitter-bltfast',
    'exe': 0x7B68B0,
    'ours': ('map', '?BltFast@CVidBlitter@@QAEHPAVIDirectDrawSurface@@II0PAURECT@@I@Z'),
    'convention': 'thiscall',
    'this_class': None,
    'this_size': 0x100,
    'members': (),
    'field_mapped': False,
    'returns': 'u32',
    'vptr_norm': True,
    'extra': {
        'softblt': 0x7B7280,   # exe CVidBlitter::SoftBlt (functions.tsv)
        'softblt_ours': ('map', '?SoftBlt@CVidBlitter@@QAEHPAVIDirectDrawSurface@@PAURECT@@01IPAUDDBLTFX@@@Z'),
        'softkey': 0x7B74F0,   # exe CVidBlitter::SoftSrcKeyBlt
        'softkey_ours': ('map', '?SoftSrcKeyBlt@CVidBlitter@@QAEHPAVIDirectDrawSurface@@PAURECT@@01IPAUDDBLTFX@@@Z'),
    },
}


def build(side, inp, pe, addrs, ctx):
    import struct
    from pathlib import Path

    from machine import BLK_LO, BLK_PTR, Machine, blk_alloc

    a = lambda n: addrs[n if side == 'orig' else n + '_ours']
    if side == 'ours':
        from layout import our_offsets
        pdb = Path(pe.path).with_suffix('.pdb')
        oo = our_offsets(pdb, 'CVidBlitter')
        assert oo['m_pfnBltFast'][0] == 0xF8
        assert oo['m_pfnSrcKeyBltFast'][0] == 0xFC
    size = max(CASE['this_size'], ctx.get('our_end') or 0)
    BLK_PTR[0] = BLK_LO
    this = blk_alloc(size)
    srfc = blk_alloc(32)     # lpDDSurface: the stub's copy_n lands the
                             # locally-built dest RECT here (write-seq)
    srcsrf = blk_alloc(16)   # lpDDSrcSurface: untouched marker block
    rect = blk_alloc(20)     # lpSrcRect: planted, NUL-terminated at +16
    xcell = blk_alloc(4)
    ycell = blk_alloc(4)
    tcell = blk_alloc(4)

    m = Machine(side, pe, addrs[side], 'thiscall', this, size,
                [('lpDDSurface', srfc, 32, 'ref'),
                 ('dwX', xcell, 4, 'val'),
                 ('dwY', ycell, 4, 'val'),
                 ('lpDDSrcSurface', srcsrf, 16, 'ref'),
                 ('lpSrcRect', rect, 20, 'ref'),
                 ('dwTrans', tcell, 4, 'val')])
    m.set_arg('dwX', 1, struct.pack('<I', inp['x']))
    m.set_arg('dwY', 2, struct.pack('<I', inp['y']))
    m.set_arg('dwTrans', 5, struct.pack('<I', inp['trans']))
    l, t, r, b = inp['rect']
    m.uc.mem_write(rect, struct.pack('<4I', l, t, r, b) + b'\x00')
    m.uc.mem_write(srcsrf, struct.pack('<4I', 0x5A5A5A5A, 0x5A5A5A5A,
                                       0x5A5A5A5A, 0x5A5A5A5A))

    # Soft-fast slot configuration (Init 0x7b69f0 / 0x7b69de): real target
    # addresses in the slots, stubs at those addresses.  arg_cstr[4] turns
    # lpSrcRect into its pointed-to bytes; &dest (raw[2]) is masked to 0.
    for slot, key, name in ((0xF8, 'softblt', 'CVidBlitter::SoftBlt'),
                            (0xFC, 'softkey', 'CVidBlitter::SoftSrcKeyBlt')):
        m.uc.mem_write(this + slot, struct.pack('<I', a(key)))
        m.add_stub({'name': name, 'kind': 'code', 'addr': a(key),
                    'conv': 'thiscall', 'nargs': 6, 'pop': 24,
                    'action': 'copy_n', 'n': 16,
                    'arg_masks': [None, None, 0, None, None, None, None],
                    'arg_cstr': [False, False, False, False, True,
                                 False, False]})
    return m


_BASE = dict(x=0x01010101,  # lint: ok dwX coordinate value, not an address
             y=0x23232323, trans=1,
             rect=(0x11111111, 0x33333333, 0x22222222, 0x45444444))

SETS = {k: dict(_BASE, **v) for k, v in {
    # SRCCOLORKEY set -> [ecx+0xfc] / m_pfnSrcKeyBltFast = SoftSrcKeyBlt.
    'set1-srckey':       dict(),
    # bit0 set with noise bit (DDBLTFAST_DONOTWAIT 0x2): same arm.
    'set2-srckey-noise': dict(trans=0x3),
    # bit0 clear -> [ecx+0xf8] / m_pfnBltFast = SoftBlt; fresh x/y so the
    # dest rect math is value-checked in the other arm too.
    'set3-nokey':        dict(x=0x41424344, y=0x0A0B0C0D, trans=0),
    # DDBLTFAST_WAIT (0x100) with bit0 clear: noise must not flip the arm.
    'set4-nokey-wait':   dict(x=0x41424344, y=0x0A0B0C0D, trans=0x100),
    # both bits: bit0 wins.
    'set5-srckey-wait':  dict(x=0x41424344, y=0x0A0B0C0D, trans=0x101),
    # zero coordinates: dest = (0, 0, 0x11111111, 0x12111111).
    'set6-zero-xy':      dict(x=0, y=0, trans=0),
}.items()}
