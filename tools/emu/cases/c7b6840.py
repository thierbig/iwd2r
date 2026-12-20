"""0x7B6840 CVidBlitter::Blt(lpDDSurface, lpDestRect, lpDDSrcSurface,
lpSrcRect, dwFlags, lpDDBLTFX) [thiscall, ret 0x18].

Pure dispatch + passthrough (exe 0x7B6840..0x7b68a8): dwFlags = [esp+0x14]
@0x7b6840; `test ah,8` @0x7b6844 (DDBLT_DDFX 0x800) splits FX vs NoFX;
inside each block `test ah,0x80` @0x7b6852 / 0x7b6883 (DDBLT_KEYSRC
0x8000) picks the member fn pointer, all four sites real `call`s
forwarding the six args in order (dst, destRect, srcSurf, srcRect, flags,
fx -- pushes 0x7b684d..0x7b6865 are fx, flags, srcRect, srcSurf, destRect,
dst):
  DDFX set,   KEYSRC set   -> call [ecx+0xf4] @0x7b6868 (m_pfnSrcKeyBltFX)
  DDFX set,   KEYSRC clear -> call [ecx+0xf0] @0x7b6871 (m_pfnBltFX)
  DDFX clear, KEYSRC set   -> call [ecx+0xec] @0x7b6899 (m_pfnSrcKeyBltNoFX)
  DDFX clear, KEYSRC clear -> call [ecx+0xe8] @0x7b68a2 (m_pfnBltNoFX)
all `ret 0x18` @0x7b686e/0x7b6877/0x7b689f/0x7b68a8.
Ours src/CVidBlitter.cpp:122-136 is branch-for-branch identical (same four
slots, same argument order); slot offsets asserted against our PDB below.

Slot filling is Init's (0x7B6960, bpp==16): 0xE8 <- [ecx+3] SoftBlt
0x7b6a29 / DxBlt 0x7b6a35; 0xEC <- [ecx+2] SoftSrcKeyBlt 0x7b69fb / DxBlt
0x7b6a03; 0xF0 <- [ecx+4] mirror: SoftBlt 0x7b69ac / else DxBlt 0x7b69c1;
0xF4 <- mirror: SoftSrcKeyBlt 0x7b69b6 / else [ecx+2]: SoftSrcKeyBlt
0x7b69cb / DxBlt 0x7b69d3.

Two real Init configurations cover all four arms with distinct stub names
in every arm's wrong-slot dispatch (with only three soft targets, any one
config leaves a same-name collision in one arm):
  config A (m_bSoftBlt=1, m_bSoftSrcKeyBlt=1, mirror=0):
    0xE8 SoftBlt @0x7b6a29, 0xEC SoftSrcKeyBlt @0x7b69fb,
    0xF0 DxBlt @0x7b69c1,   0xF4 SoftSrcKeyBlt @0x7b69cb
    -> sets 1,2,3,6 (nokey arms; 0xE8 SoftBlt vs 0xF0 DxBlt distinct)
  config B (m_bSoftBlt=1, m_bSoftSrcKeyBlt=0, mirror=1):
    0xE8 SoftBlt @0x7b6a29, 0xEC DxBlt @0x7b6a03,
    0xF0 SoftBlt @0x7b69ac, 0xF4 SoftSrcKeyBlt @0x7b69b6
    -> sets 4,5 (key arms; 0xEC DxBlt vs 0xF4 SoftSrcKeyBlt distinct)
Every arm's DDFX-flip and KEYSRC-flip lands on a differently-named stub in
at least one config (config A's 0xEC-vs-0xF4 collision -- both
SoftSrcKeyBlt -- is closed by config B set4 on the same flags).

Each distinct slot target is stubbed AT its real per-side address (recording
stub, 6 stack args, pop 24, returns the set's HRESULT via default.ret), so
the call stream records WHICH slot was dispatched by stub name; the raw
forwarded arg stream (per-side block addresses + the flags cell value) is
compared, so a swapped/dropped/duplicated argument is a real DIFF.
"""

import struct
from pathlib import Path

CASE = {
    'name': 'CVidBlitter::Blt',
    'short': 'blitter-blt',
    'exe': 0x7B6840,
    'ours': ('map', '?Blt@CVidBlitter@@QAEHPAVIDirectDrawSurface@@PAURECT@@01IPAUDDBLTFX@@@Z'),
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
        'dxblt': 0x7B67E0,     # exe CVidBlitter::DxBlt
        'dxblt_ours': ('map', '?DxBlt@CVidBlitter@@QAEHPAVIDirectDrawSurface@@PAURECT@@01IPAUDDBLTFX@@@Z'),
    },
}


def build(side, inp, pe, addrs, ctx):
    # unicorn only loads in the emu venv -- import inside build (case contract)
    from machine import BLK_LO, BLK_PTR, Machine, blk_alloc

    a = lambda n: addrs[n if side == 'orig' else n + '_ours']
    if side == 'ours':
        from layout import our_offsets
        pdb = Path(pe.path).with_suffix('.pdb')
        oo = our_offsets(pdb, 'CVidBlitter')
        assert oo['m_pfnBltNoFX'][0] == 0xE8
        assert oo['m_pfnSrcKeyBltNoFX'][0] == 0xEC
        assert oo['m_pfnBltFX'][0] == 0xF0
        assert oo['m_pfnSrcKeyBltFX'][0] == 0xF4
    size = max(CASE['this_size'], ctx.get('our_end') or 0)
    BLK_PTR[0] = BLK_LO
    this = blk_alloc(size)
    srfc = blk_alloc(32)     # lpDDSurface: forwarded pointer, marker block
    drect = blk_alloc(20)    # lpDestRect: planted, NUL-terminated at +16
    srcsrf = blk_alloc(16)   # lpDDSrcSurface: forwarded pointer, marker block
    srect = blk_alloc(20)    # lpSrcRect: planted, NUL-terminated at +16
    fcell = blk_alloc(4)     # dwFlags: the dispatch word
    fx = blk_alloc(0x80)     # lpDDBLTFX: forwarded pointer, marker block

    m = Machine(side, pe, addrs[side], 'thiscall', this, size,
                [('lpDDSurface', srfc, 32, 'ref'),
                 ('lpDestRect', drect, 20, 'ref'),
                 ('lpDDSrcSurface', srcsrf, 16, 'ref'),
                 ('lpSrcRect', srect, 20, 'ref'),
                 ('dwFlags', fcell, 4, 'val'),
                 ('lpDDBLTFX', fx, 0x80, 'ref')])
    m.set_arg('dwFlags', 4, struct.pack('<I', inp['flags']))
    m.uc.mem_write(drect, struct.pack('<4I', 0x11111111, 0x33333333,
                                      0x22222222, 0x45444444) + b'\x00')
    m.uc.mem_write(srect, struct.pack('<4I', 0x51515151, 0x61616161,
                                      0x52525252, 0x62626262) + b'\x00')
    m.uc.mem_write(srcsrf, struct.pack('<4I', 0x5A5A5A5A, 0x5A5A5A5A,
                                       0x5A5A5A5A, 0x5A5A5A5A))
    m.uc.mem_write(srfc, b'\x41' * 32)
    m.uc.mem_write(fx, b'\x33' * 0x80)

    # Init slot configuration per set (real Init 0x7B6960 writes listed in
    # the docstring); stubs at the real per-side target addresses, one per
    # distinct target.
    cfg = {
        'A': {0xE8: ('softblt', 'CVidBlitter::SoftBlt'),
              0xEC: ('softkey', 'CVidBlitter::SoftSrcKeyBlt'),
              0xF0: ('dxblt', 'CVidBlitter::DxBlt'),
              0xF4: ('softkey', 'CVidBlitter::SoftSrcKeyBlt')},
        'B': {0xE8: ('softblt', 'CVidBlitter::SoftBlt'),
              0xEC: ('dxblt', 'CVidBlitter::DxBlt'),
              0xF0: ('softblt', 'CVidBlitter::SoftBlt'),
              0xF4: ('softkey', 'CVidBlitter::SoftSrcKeyBlt')},
    }[inp['cfg']]
    for slot, (key, _name) in cfg.items():
        m.uc.mem_write(this + slot, struct.pack('<I', a(key)))
    for key, name in (('softblt', 'CVidBlitter::SoftBlt'),
                      ('softkey', 'CVidBlitter::SoftSrcKeyBlt'),
                      ('dxblt', 'CVidBlitter::DxBlt')):
        m.add_stub({'name': name, 'kind': 'code', 'addr': a(key),
                    'conv': 'thiscall', 'nargs': 6, 'pop': 24,
                    'default': {'ret': inp['hr']}})
    return m


_BASE = dict(cfg='A', flags=0, hr=0)

SETS = {k: dict(_BASE, **v) for k, v in {
    # NoFX+nokey -> [ecx+0xe8] = SoftBlt (config A).
    'set1-nofx-nokey':   dict(),
    # DDFX only -> [ecx+0xf0] = DxBlt (config A); nonzero HRESULT checks
    # the eax passthrough.
    'set2-fx-nokey':     dict(flags=0x800, hr=0x088760DE),
    # KEYSRC only -> [ecx+0xec] = SoftSrcKeyBlt (config A; DDFX flip here
    # collides with 0xF4's name -- config B set4 closes it).
    'set3-key-nofx':     dict(flags=0x8000),
    # Same flags under config B -> [ecx+0xec] = DxBlt; both flips land on
    # differently-named stubs.
    'set4-key-nofx-B':   dict(cfg='B', flags=0x8000),
    # DDFX+KEYSRC -> [ecx+0xf4] = SoftSrcKeyBlt (config B).
    'set5-key-fx-B':     dict(cfg='B', flags=0x8800),
    # byte0 noise 0x40 + byte1 noise 0x10 with both dispatch bits clear:
    # noise must not flip the arm (still [ecx+0xe8] = SoftBlt, config A).
    'set6-noise':        dict(flags=0x1040),
}.items()}
