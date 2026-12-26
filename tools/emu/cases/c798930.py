"""0x798930 CVidMode::DrawRecticle(rd, ddsd, pRect, color) vs ours.

Both sides are 4-argument bpp dispatchers over g_pChitin->cVideo.m_nBpp
(thiscall, ret 0x10; callee-cleans arm call) -- same shape as the
0x7961D0 DrawEllipse dispatcher, different arm slots:
- exe 0x798930: `mov edx,[0x8cf6d8]` / `xor eax,eax` /
  `mov ax,word [edx+0x7ea]` 0x798938, switch: 0x10 -> 0x798986
  `call [eax+0x3c]` 0x79899c (16bpp), 0x18 -> 0x79896a
  `call [eax+0x40]` 0x798980 (24bpp), 0x20 falls through to 0x79894e
  `call [eax+0x44]` 0x798964 (32bpp), default 0x79899f `ret 0x10`
  (eax = m_nBpp, unobserved).  Each arm pushes its four stack args
  verbatim from [esp+0x10] descending (color, pRect, ddsd, rd),
  `mov eax,[ecx]`, dispatch; the arm callee-cleans the four pushed
  dwords (pop 16), then the dispatcher `ret 0x10` pops its own frame.
- ours (built disasm 0x83f570, Dec 20 build): identical switch, SAME
  arm slots +0x3C/+0x40/+0x44, same chitin m_nBpp composite 0x7EA,
  but dispatches by tail-jmp (`pop ebp; jmp [eax+slot]`).  The same
  thiscall pop-16 stub serves both shapes: via call the stub `ret`
  pops stub-ret + 4 args; via tail-jmp it unwinds the four forwarded
  args + dispatcher frame.
Fixture (c7961d0 shape): synthetic vtable planted at this+0, per-side
chitin block with the m_nBpp word and the per-side g_pChitin plant
(setup writes bypass the recorded state).  The four forwarded
arguments are planted tokens at distinct block addresses, so the
firing arm stub's argument record pins the forwarding ORDER; the
color dword is compared unmasked.  Return is 'void': the dispatcher's
eax (default arm) and the stub's ret are plumbing, not the contract.
Sets cover 16/24/32bpp (each hitting a different vtable slot), the
default bpp 8 arm (no call, nothing observable), and a NULL pRect
forwarded through the 16bpp arm.
"""

from struct import pack

CASE = {
    'name': 'CVidMode::DrawRecticle(dispatcher)',
    'short': 'c798930',
    'exe': 0x798930,
    'ours': '?DrawRecticle@CVidMode@@UAEXABUCVIDMODE_RECTICLE_DESCRIPTION@@ABUDDSURFACEDESC@@PBVCRect@@I@Z',
    'convention': 'thiscall',
    'this_class': 'CVidMode',
    'this_size': 0x100,
    'members': (),
    'field_mapped': False,
    'extra': {
        'gpchitin_orig': 0x8CF6D8,   # mov edx,[0x8cf6d8] 0x798930
        'gpchitin_ours': ('map', '?g_pChitin@@3PAVCChitin@@A'),
    },
    'returns': 'void',
    'vptr_norm': True,
}

_CHITIN_SZ = 0x940         # covers the m_nBpp word at composite 0x7EA

# exe composite offset of CChitin.cVideo.m_nBpp, frozen from the
# 0x798930 disassembly; ours reads the same pair via layout below.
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
    rd = blk_alloc(0x40)
    ddsd = blk_alloc(0x6C)
    rclip = blk_alloc(0x10)
    zeroc = blk_alloc(4)
    color = blk_alloc(4)

    # NULL pointer arg must be a 'val' cell holding 0: a 'ref' cell is
    # seeded by the Machine (nbytes at the cell), so cell 0 faults.
    m = Machine(side, pe, addrs[side], 'thiscall', vm, size,
                [('rd', rd, 0x40, 'ref'),
                 ('ddsd', ddsd, 0x6C, 'ref'),
                 ('rClip', zeroc, 4, 'val') if inp['rclip_null']
                 else ('rClip', rclip, 0x10, 'ref'),
                 ('color', color, 4, 'val')])

    # fake vtable at this+0 (over the normalized vptr): one stub per
    # bpp arm; slots verified EQUAL on ours' built disasm 0x83f590/96/9c.
    m.uc.mem_write(vm, pack('<I', vt))
    # per-side chitin: m_nBpp word + g_pChitin plant (setup, unrecorded)
    m.uc.mem_write(ch + off['bpp'], pack('<H', inp['bpp']))
    m.uc.mem_write(addrs['gpchitin_' + side], pack('<I', ch))
    m.uc.mem_write(color, pack('<I', inp['color']))

    disp4 = {'name': 'CVidMode::DrawRecticle<bpp>', 'conv': 'thiscall',
             'nargs': 4, 'pop': 16,
             'default': {'ret': 0},
             'arg_masks': [None, None, None, None, None]}
    # same slots on both sides; one fires per set (by bpp)
    for slot, label in ((0x3C, '16'), (0x40, '24'), (0x44, '32')):
        m.add_stub(dict(disp4, name='CVidMode::DrawRecticle' + label,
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
