"""0x5CDC60 CInfinity::DrawEllipse -- differential emu case.

exe: thiscall, ret 0xC, (const CPoint& ptCenter, const CSize& axes,
UINT rgbColor).  Listing /tmp/task113/5CDC60.asm; ours
src/CInfinity.cpp:1679-1692 `// 0x5CDC60`.  Shape:

  0x5CDC66-0x5CDC94 ptObjCenter stack temp: x = [esi+0x48]
  rViewPort.left - [esi+0x90] nCurrentX + [ptCenter]; y = [esi+0x4C]
  rViewPort.top - [esi+0x94] nCurrentY + [ptCenter+4];
  0x5CDC78 lea edi,[esi+0x48] (&rViewPort kept for the vcall).
  GetCurrentVideoMode chain TWICE, inlined (0x5CDC8D mov
  eax,[0x8CF6D8] g_pChitin; 0x5CDC98 +0x3C4 pActiveEngine; test/je ->
  xor eax,eax; 0x5CDCA2 +4 pVidMode): 0x5CDCB0 call 0x795FB0
  CVidMode::ApplyFadeAmount(color) then 0x5CCDCC push eax,
  0x5CDCD1... 0x5CDCCD call 0x795E00 ApplyBrightnessContrast.
  0x5CDCD2-0x5CDCE3 virtual call [edx+0x88] on the object at
  [esi+0x1C], pushes (&ptObjCenter, &axes, &rViewPort, color) -> BOOL
  returned.  4 pushes = the CRect overload.

  FINDING (vtable slot divergence, exe-confirmed): the exe's real
  vtables are ??_7CVidMode @ 0x85DE58 and ??_7CVidInf @ 0x85DF88
  (back-to-back in .rdata; the CVidInf copy differs from CVidMode's
  only at CVidInf's own override slots 0x74/0x7C/0x80/0xB8/0xC4/0xC8).
  exe CVidMode ladder: DoTextOut@0x7C (0x799E40, ret 0x18) /
  DoTextOut@0x80 (0x799E30, ret 0x14) -- both match ours' slot
  comments -- then an EXTRA 5-arg virtual at 0x84 (0x7961D0) that
  ours' CVidMode.h does not declare, then DrawEllipse CRect overload
  @0x88 (0x796050, ret 0x10 = 4 stack args -- exactly the 4 pushes at
  0x5CDCE3) and DDS overload @0x8C (0x7967F0, ret 0x14, dispatches on
  bpp [g_pChitin+0x7EA]).  Ours' fresh CVidInf vtable
  (??_7CVidInf@@6B@ @ 0xC7D478 in iwd2r.map) instead has CRect@0x84 /
  DDS@0x88: ours' ladder is missing the exe's slot-0x84 virtual, so
  both DrawEllipse slots sit 4 bytes low.  Ours' compiled
  CInfinity::DrawEllipse (0x65BE70: mov edx,[ecx]; call [edx+0x84])
  therefore reaches the SAME CRect-overload body ours' map pins
  (?DrawEllipse@CVidMode@@UAEHABVCPoint@@ABVCSize@@ABVCRect@@I@Z) --
  semantically identical, slot index differs.  Fixing the ladder
  would shift every later CVidMode/CVidInf slot (rows 13/15/16
  ours-side FX* plant offsets included), so it is recorded as a
  layout finding, not patched here.  The case plants the hook at the
  slot each side actually fetches: exe VT+0x88, ours VT+0x84.

Ours calls g_pChitin->GetCurrentVideoMode() OUT-OF-LINE
(src/CChitin.cpp:2433 NOTE: Inlined in many places, // 0x597E00)
where the exe inlined the chain, so ours' GetCurrentVideoMode stub is
inline_ok (filtered from the call comparison; its planted default ret
supplies the same VM pointer the exe's inlined chain loads from the
plant).  ApplyFadeAmount/ApplyBrightnessContrast and the virtual
DrawEllipse are hooked both sides (exe real addresses / pocket for
the vtable slot; ours map symbols).

Fixture: CInfinity this seeded rViewPort={10,20,800,600},
nCurrentX=7, nCurrentY=3, pVidMode=VM; CHITIN plant at 0x1C000000
(g_pChitin per-side -> CHITIN; [CHITIN+0x3C4]=ENGINE; [ENGINE+4]=VM;
[VM]=VT; the CRect-overload slot hook at VT+0x88 exe / VT+0x84
ours).  Set B zeroes
[CHITIN+0x3C4]: the exe's je/xor arm yields NULL and ours' stub ret
is 0 -- both sides then call Fade/Brightness with NULL this; the
virtual call still fires on the seeded pVidMode member.  Stack-temp
args normalize to the single 'STACK*' token on both sides
(machine._norm), so &ptObjCenter compares equal.

Sets A/C pin the chain order (vcall color == ApplyBrightnessContrast
ret, fed by ApplyFadeAmount ret); B pins the NULL-engine arm.
"""

CHITIN = 0x1C000000
ENGINE = CHITIN + 0x100
VM = CHITIN + 0x200
VT = CHITIN + 0x400
POCKET = 0x467718          # exe dead-code nop pocket (fake vtable slot)

CASE = {
    'name': 'CInfinity::DrawEllipse',
    'short': 'DrawEllipse: viewport-offset temp, GetCurrentVideoMode '
             'Fade/Brightness chain, virtual DrawEllipse',
    'exe': 0x5CDC60,
    'ours': ('map', '?DrawEllipse@CInfinity@@QAEHABVCPoint@@ABVCSize@@I@Z'),
    'convention': 'thiscall',
    'this_class': 'CInfinity',
    'this_size': 0x2B0,
    'members': ('pVidMode', 'rViewPort', 'nCurrentX', 'nCurrentY'),
    'field_mapped': True,
    'returns': 'u32',
    'extra': {
        'gchitin_orig': 0x8CF6D8,          # exe g_pChitin
        'gchitin_ours': ('map', '?g_pChitin@@3PAVCChitin@@A'),
        'fade_orig': 0x795FB0,             # exe CVidMode::ApplyFadeAmount
        'fade_ours': ('map', '?ApplyFadeAmount@CVidMode@@QAEII@Z'),
        'abc_orig': 0x795E00,              # exe ApplyBrightnessContrast
        'abc_ours': ('map', '?ApplyBrightnessContrast@CVidMode@@QAEII@Z'),
        'vcall_orig': POCKET,              # fake vtable slot target (exe)
        'vcall_ours': ('map',
                       '?DrawEllipse@CVidMode@@UAEHABVCPoint@@ABVCSize@@'
                       'ABVCRect@@I@Z'),
        'gvm_ours': ('map',
                     '?GetCurrentVideoMode@CChitin@@QAEPAVCVidMode@@XZ'),
    },
}


def build(side, inp, pe, addrs, ctx):
    import struct
    from pathlib import Path
    from machine import BLK_LO, BLK_PTR, Machine, blk_alloc
    p = struct.pack
    BLK_PTR[0] = BLK_LO
    this = blk_alloc(CASE['this_size'])
    pc = blk_alloc(8)              # const CPoint& ptCenter
    ax = blk_alloc(8)              # const CSize& axes
    col = blk_alloc(4)             # UINT rgbColor

    m = Machine(side, pe, addrs[side], 'thiscall', this, CASE['this_size'],
                [('ptCenter', pc, 8, 'ref'),
                 ('axes', ax, 8, 'ref'),
                 ('rgbColor', col, 4, 'val')])
    m.set_arg('ptCenter', 0, p('<ii', inp['px'], inp['py']))
    m.set_arg('axes', 0, p('<ii', inp['cx'], inp['cy']))
    m.set_arg('rgbColor', 0, p('<I', inp['color']))

    # per-side offsets: exe literals vs ours' LIVE PDB layout
    if side == 'orig':
        off_vp, off_cx, off_cy, off_vm = 0x48, 0x90, 0x94, 0x1C
    else:
        import layout
        pdb = Path(pe.path).with_suffix('.pdb')
        ci = layout.our_offsets(pdb, 'CInfinity')
        off_vp = ci['rViewPort'][0]
        off_cx = ci['nCurrentX'][0]
        off_cy = ci['nCurrentY'][0]
        off_vm = ci['pVidMode'][0]

    m.uc.mem_write(this + off_vp, p('<4i', 10, 20, 800, 600))
    m.uc.mem_write(this + off_cx, p('<i', 7))
    m.uc.mem_write(this + off_cy, p('<i', 3))
    m.uc.mem_write(this + off_vm, p('<I', VM))
    m.uc.mem_write(pc, p('<ii', inp['px'], inp['py']))
    m.uc.mem_write(ax, p('<ii', inp['cx'], inp['cy']))

    # CHITIN plant: g_pChitin -> CHITIN; pActiveEngine (+0x3C4) -> ENGINE;
    # ENGINE->pVidMode (+4) -> VM; VM vptr -> VT; the CRect-overload slot
    # each side fetches -> per-side hook (exe 0x88 per 0x5CDCE3, ours 0x84
    # per the slot-divergence finding in the docstring)
    m.uc.mem_map(CHITIN, 0x3000)
    m.uc.mem_write(addrs['gchitin_' + side], p('<I', CHITIN))
    m.uc.mem_write(CHITIN + 0x3C4, p('<I', 0 if inp['null_engine'] else ENGINE))
    m.uc.mem_write(ENGINE + 4, p('<I', VM))
    m.uc.mem_write(VM, p('<I', VT))
    m.uc.mem_write(VT + (0x88 if side == 'orig' else 0x84),
                   p('<I', addrs['vcall_' + side]))

    m.add_stub({'name': 'CVidMode::ApplyFadeAmount', 'kind': 'code',
                'addr': addrs['fade_' + side], 'conv': 'thiscall',
                'nargs': 1, 'pop': 4, 'arg_masks': [None, None],
                'default': {'ret': inp['fade']}})
    m.add_stub({'name': 'CVidMode::ApplyBrightnessContrast', 'kind': 'code',
                'addr': addrs['abc_' + side], 'conv': 'thiscall',
                'nargs': 1, 'pop': 4, 'arg_masks': [None, None],
                'default': {'ret': inp['abc']}})
    m.add_stub({'name': 'CVidMode::DrawEllipse', 'kind': 'code',
                'addr': addrs['vcall_' + side], 'conv': 'thiscall',
                'nargs': 4, 'pop': 0x10, 'arg_masks': [None] * 5,
                'default': {'ret': inp['vc']}})
    if side == 'ours':
        # exe inlines the chain (0x5CDC8D-0x5CDCA7); ours calls out-of-line.
        m.add_stub({'name': 'CChitin::GetCurrentVideoMode', 'kind': 'code',
                    'addr': addrs['gvm_ours'], 'conv': 'thiscall',
                    'nargs': 0, 'pop': 0, 'arg_masks': [None],
                    'inline_ok': True,
                    'default': {'ret': 0 if inp['null_engine'] else VM}})
    return m


SETS = {
    'A-basic': dict(px=1000, py=500, cx=100, cy=50, color=0x11223344,
                    fade=0x0AAA0001, abc=0x0BBB2222, vc=1, null_engine=False),
    'C-chain2': dict(px=-300, py=70, cx=-5, cy=9, color=0x55667788,
                     fade=0x0012345, abc=0x006789A, vc=0, null_engine=False),
    'B-null-engine': dict(px=64, py=-32, cx=1, cy=2, color=0xDEADBEEF,
                          fade=0x0CCC0333, abc=0x0DDD4444, vc=1,
                          null_engine=True),
}
