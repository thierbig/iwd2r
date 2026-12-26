"""0x7961D0 CVidMode::DrawEllipse(pt, axis, ddsd, pRect, color) vs ours.

Both sides are 5-argument bpp dispatchers over g_pChitin->cVideo.m_nBpp
(thiscall, ret 0x14; callee-cleans arm call):
- exe 0x7961D0: `mov edx,[0x8cf6d8]` 0x7961d0 / `xor eax,eax` /
  `mov ax,word [edx+0x7ea]` 0x7961d8 (m_nBpp zero-extended), switch:
  0x10 -> 0x796230 `call [eax+4]` 0x79624b (16bpp), 0x18 -> 0x79620f
  `call [eax+0x10]` 0x79622a (24bpp), fall-through 0x20 ->
  `call [eax+0x1c]` 0x796209 (32bpp), default 0x79624e `ret 0x14`
  (eax = m_nBpp, unobserved).  Each arm pushes its five stack args
  verbatim from [esp+0x14] descending (color, pRect, ddsd, axis, pt),
  loads `mov eax,[ecx]` (vptr), and dispatches; the ARM callee-cleans
  the five pushed dwords (pop 20), then the dispatcher `ret 0x14`
  pops its own frame.
- ours (built disasm 0x83b010, Dec 20 build): identical switch over
  g_pChitin (mapped symbol) and chitin m_nBpp at the same composite
  0x7EA, SAME arm slots +4/+0x10/+0x1C, but dispatches by tail-jmp
  (`pop ebp; jmp [eax+slot]`) instead of call+ret.  The same thiscall
  pop-20 stub serves both shapes: via call the stub's `ret` pops
  stub-ret + 5 args; via tail-jmp the stub's return address IS the
  dispatcher's return address and `ret 20` unwinds the five forwarded
  args + dispatcher frame.
Fixture (c796050 shape): synthetic vtable planted at this+0 over the
normalized vptr, per-side chitin block with the m_nBpp word and the
per-side g_pChitin plant (setup writes bypass the recorded state).
All five forwarded arguments are planted tokens at distinct block
addresses, so the firing arm stub's argument record pins the
forwarding ORDER (a swapped push sequence would permute the tokens);
the color dword is compared unmasked.  Return is 'void': the
dispatcher's eax (default arm) and the stub's ret are plumbing, not
the contract.  Sets cover 16/24/32bpp (each hitting a different
vtable slot), the default bpp 8 arm (no call, nothing observable),
and a NULL pRect forwarded through the 16bpp arm.
"""

from struct import pack

CASE = {
    'name': 'CVidMode::DrawEllipse(dispatcher)',
    'short': 'c7961d0',
    'exe': 0x7961D0,
    'ours': '?DrawEllipse@CVidMode@@UAEXABVCPoint@@ABVCSize@@ABUDDSURFACEDESC@@PBVCRect@@I@Z',
    'convention': 'thiscall',
    'this_class': 'CVidMode',
    'this_size': 0x100,
    'members': (),
    'field_mapped': False,
    'extra': {
        'gpchitin_orig': 0x8CF6D8,   # mov edx,[0x8cf6d8] 0x7961d0
        'gpchitin_ours': ('map', '?g_pChitin@@3PAVCChitin@@A'),
    },
    'returns': 'void',
    'vptr_norm': True,
}

_CHITIN_SZ = 0x940         # covers the m_nBpp word at composite 0x7EA

# exe composite offset of CChitin.cVideo.m_nBpp, frozen from the
# 0x7961D0 disassembly; ours reads the same pair via layout below.
_EXE_OFFS = {'bpp': 0x7EA}


def _build_offsets(side, pe):
    if side == 'ours':
        import layout
        from pathlib import Path
        pdb = Path(pe.path).with_suffix('.pdb')
        # composite CChitin -> cVideo -> m_nBpp (probed equal to 0x7EA)
        return {'bpp': layout.nested_offset(pdb, 'CChitin',
                                            ('cVideo', 'm_nBpp'))}
    return dict(_EXE_OFFS)


def build(side, inp, pe, addrs, ctx):
    from machine import BLK_LO, BLK_PTR, Machine, blk_alloc
    BLK_PTR[0] = BLK_LO

    off = _build_offsets(side, pe)

    size = max(CASE['this_size'], ctx.get('our_end') or 0)
    vm = blk_alloc(size)
    vt = blk_alloc(0x100)
    ch = blk_alloc(_CHITIN_SZ)
    pt = blk_alloc(8)
    ax = blk_alloc(8)
    ddsd = blk_alloc(0x6C)
    rclip = blk_alloc(0x10)
    zeroc = blk_alloc(4)
    color = blk_alloc(4)

    # NULL pointer arg must be a 'val' cell holding 0: a 'ref' cell is
    # seeded by the Machine (nbytes at the cell), so cell 0 faults.
    m = Machine(side, pe, addrs[side], 'thiscall', vm, size,
                [('pt', pt, 8, 'ref'),
                 ('axis', ax, 8, 'ref'),
                 ('ddsd', ddsd, 0x6C, 'ref'),
                 ('rClip', zeroc, 4, 'val') if inp['rclip_null']
                 else ('rClip', rclip, 0x10, 'ref'),
                 ('color', color, 4, 'val')])

    # fake vtable at this+0 (over the normalized vptr): one stub per
    # bpp arm; slots verified EQUAL on ours' built disasm 0x83b030/3c/42.
    m.uc.mem_write(vm, pack('<I', vt))
    # per-side chitin: m_nBpp word + g_pChitin plant (setup, unrecorded)
    m.uc.mem_write(ch + off['bpp'], pack('<H', inp['bpp']))
    m.uc.mem_write(addrs['gpchitin_' + side], pack('<I', ch))
    m.uc.mem_write(color, pack('<I', inp['color']))

    disp5 = {'name': 'CVidMode::DrawEllipse<bpp>', 'conv': 'thiscall',
             'nargs': 5, 'pop': 20,
             'default': {'ret': 0},
             'arg_masks': [None, None, None, None, None, None]}
    # same slots on both sides; one fires per set (by bpp)
    for slot, label in ((0x04, '16'), (0x10, '24'), (0x1C, '32')):
        m.add_stub(dict(disp5, name='CVidMode::DrawEllipse' + label,
                        addr=vt + slot, kind='iat'))
    return m


_SETS_BASE = {
    'bpp': 0x10,
    'color': 0x00C0C0C0,   # lint: ok
    'rclip_null': 0,
}

SETS = {
    's1-16bpp':            dict(_SETS_BASE),
    's2-24bpp':            dict(_SETS_BASE, bpp=0x18),
    's3-32bpp':            dict(_SETS_BASE, bpp=0x20),
    's4-default-8bpp':     dict(_SETS_BASE, bpp=8),
    's5-16bpp-null-rclip': dict(_SETS_BASE, rclip_null=1,
                                color=0x00FF8000),   # lint: ok
}
