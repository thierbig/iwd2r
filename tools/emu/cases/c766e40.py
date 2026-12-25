"""0x766E40 CMarker::Render(CVidMode*, INT, CGameSprite*) -- sprite overload.

Recticle-force wrapper (exe decode 0x766E40..0x766EED):
  bl = (pSprite->[0x5C] id == [pArea+0x24A] m_iPickedTarget)
  anim = [pSprite+0x50F0]; exe asserts anim != 0 (line 2091 -- never seeded
         null here, so the assert arm stays cold on both sides)
  rEllipse = anim vcall [+0x54]()                 ; GetEllipseRect -> CRect&
  if rEllipse.right(+8) != 0 and rEllipse.bottom(+0xC) != 0:
      if bl: m_nRecticleCounter++ (word, +2); m_type = RECTICLE (0)
      Render6(this, pVidMode, nSurface, pArea+0x4CC (CInfinity&),
              sprite vcall [+0x1C]() (GetPos -> CPoint&), right, bottom)
      if bl and --m_nRecticleCounter != 0 (signed word): keep type,
      else if bl and counter reached 0: m_type = ELLIPSE (1)

Fixture.  GetEllipseRect is stubbed on both sides: the exe vcalls it
through the animation vtable slot +0x54, ours calls the real out-of-line
body ?GetEllipseRect@CGameAnimation@@QAEABVCRect@@XZ (ours' GetAnimation
is `lea eax,[sprite+0x50EC]` -- an embedded CGameAnimation -- vs the
exe's stored pointer at +0x50F0; the receiver token therefore differs
by construction, so that stub's receiver is masked 0).  GetPos vcalls
[sprite vtable+0x1C] on BOTH sides identically; its return pointer is a
dedicated blob so the six-arg dest argument compares.  The six-arg
Render (exe 0x766EF0 / ours map) is stubbed with receiver and all six
arguments compared -- the marshalling is this function's job.  Sets
flip the stub-returned rect between zero (guards skip the whole body:
no six-arg lane, no counter/type writes) and nonzero (full body), wrap
the signed word counter through negative, drive bl both ways, and use
a high-bit id/picked pair to pin the 32-bit compare.
"""


CASE = {
    'name': 'CMarker::Render(sprite)',
    'short': 'cmarker-render-sprite',
    'exe': 0x766E40,
    # friendly name is ambiguous with the six-arg overload -> mangled
    'ours': '?Render@CMarker@@QAEXPAVCVidMode@@HPAVCGameSprite@@@Z',
    'convention': 'thiscall',
    'this_class': None,
    'this_size': 0x24,
    'members': (),
    'field_mapped': False,
    'returns': 'void',
    'extra': {
        # six-arg Render: callee stubbed, all args compared
        'render6_orig': 0x766EF0,
        'render6_ours': ('map',
                         '?Render@CMarker@@QAEXPAVCVidMode@@HPAVCInfinity@@'
                         'ABVCPoint@@HH@Z'),
        # ours' real out-of-line GetEllipseRect (exe vcalls slot +0x54)
        'ger_ours': ('map', '?GetEllipseRect@CGameAnimation@@QAEABVCRect@@XZ'),
    },
}

# exe-frozen offsets (iwd2.exe 0x766E40 decode)
EXE_SPRITE_ID = 0x5C          # mov eax,[esi+0x5c]  0x766E58
EXE_SPRITE_AREA = 0x12        # mov ebp,[esi+0x12]  0x766EAA
EXE_SPRITE_ANIM = 0x50F0      # mov eax,[esi+0x50f0] 0x766E4F
EXE_AREA_PICKED = 0x24A       # cmp ecx,edx via [eax+0x24a] 0x766E49
EXE_AREA_INF = 0x4CC          # lea ebp,[ebp+0x4cc] 0x766EBD
EXE_RECT_RIGHT = 8            # test [eax+8]  0x766E88 / [ecx+8]
EXE_RECT_BOTTOM = 0xC         # test [eax+0xc] 0x766E8F / [ecx+0xc]
EXE_VT_GETPOS = 0x1C          # call [eax+0x1c] 0x766EB1 (both images)
EXE_VT_GER = 0x54             # call [edx+0x54] 0x766E85 (exe only)

# CMarker layout: pack(2), size 0x24, static_assert-pinned in src/CMarker.h
M_TYPE = 0x0                  # /* 0000 */ BYTE
M_COUNTER = 0x2               # /* 0002 */ SHORT

STUB_PAGE = 0x61000000          # machine.STUB_PAGE
ER_STUB = STUB_PAGE + 0x160   # exe: planted into animation vtable slot
GP_STUB = STUB_PAGE + 0x180   # both: planted into sprite vtable slot +0x1C


def build(side, inp, pe, addrs, ctx):
    from machine import BLK_LO, BLK_PTR, Machine, blk_alloc
    BLK_PTR[0] = BLK_LO
    this = blk_alloc(0x24)
    sprite = blk_alloc(0x5100)   # exe seeds [0x50F0]
    area = blk_alloc(0x500)      # exe/ours lea [area+0x4CC]
    svtbl = blk_alloc(0x30)
    avtbl = blk_alloc(0x60)
    rect = blk_alloc(0x10)
    pos = blk_alloc(0x10)
    pvobj = blk_alloc(8)
    a_ns = blk_alloc(4)

    m = Machine(side, pe, addrs[side], 'thiscall', this, 0x24, [
        ('pVidMode', pvobj, 8, 'ref'),
        ('nSurface', a_ns, 4, 'val'),
        ('pSprite', sprite, 8, 'ref'),
    ])

    m.set_arg('nSurface', 0, (0x2E).to_bytes(4, 'little'))
    m.uc.mem_write(pvobj, (0x795FB000).to_bytes(4, 'little'))
    m.uc.mem_write(pvobj + 4, (0x795FB100).to_bytes(4, 'little'))

    # CMarker: type seeded ELLIPSE so the RECTICLE/restore transitions show
    m.set_this(M_TYPE, bytes([inp.get('type', 1)]))
    m.set_this(M_COUNTER, inp.get('counter', 0).to_bytes(2, 'little',
                                                         signed=True))
    m.set_this(4, bytes(range(4, 0x24)))

    # sprite: vtable, area, id, animation pointer (ours never reads the
    # animation memory -- its GetAnimation is lea [sprite+0x50EC])
    sid = inp.get('id', 0x1234)
    picked = inp.get('picked', 0x1234)
    m.uc.mem_write(sprite, struct_pack(svtbl))
    m.uc.mem_write(sprite + EXE_SPRITE_AREA, struct_pack(area))
    m.uc.mem_write(sprite + EXE_SPRITE_ID, struct_pack(sid))
    m.uc.mem_write(sprite + EXE_SPRITE_ANIM, struct_pack(avtbl))
    m.uc.mem_write(area + EXE_AREA_PICKED, struct_pack(picked))

    m.uc.mem_write(svtbl + EXE_VT_GETPOS, struct_pack(GP_STUB))
    # exe chase is two levels: mov ecx,[esi+0x50f0]; mov edx,[ecx];
    # call [edx+0x54] (0x766E7D..0x766E85) -- avtbl is its own vtable,
    # slot +0x54 = GetEllipseRect.  ours leas the animation and calls
    # CGameAnimation::GetEllipseRect directly, so it never reads avtbl.
    m.uc.mem_write(avtbl, struct_pack(avtbl))
    m.uc.mem_write(avtbl + EXE_VT_GER, struct_pack(ER_STUB))

    m.uc.mem_write(rect + EXE_RECT_RIGHT,
                   struct_pack(inp.get('right', 40)))
    m.uc.mem_write(rect + EXE_RECT_BOTTOM,
                   struct_pack(inp.get('bottom', 30)))
    m.uc.mem_write(pos, struct_pack(inp.get('posx', 10)))
    m.uc.mem_write(pos + 4, struct_pack(inp.get('posy', 20)))

    m.add_stub({'name': 'GetEllipseRect', 'kind': 'code',
                'addr': ER_STUB if side == 'orig' else addrs['ger_ours'],
                'conv': 'thiscall', 'nargs': 0, 'pop': 0,
                # receiver masked: ours' animation token is sprite+0x50EC
                # (embedded CGameAnimation) vs exe's stored pointer
                'arg_masks': [0],
                'default': {'ret': rect}})
    m.add_stub({'name': 'GetPos', 'kind': 'code',
                'addr': GP_STUB,
                'conv': 'thiscall', 'nargs': 0, 'pop': 0,
                'arg_masks': [None],
                'default': {'ret': pos}})
    m.add_stub({'name': 'Render6', 'kind': 'code',
                'addr': addrs['render6_' + side],
                'conv': 'thiscall', 'nargs': 6, 'pop': 0x18,
                'arg_masks': [None] * 7,
                'default': {'ret': 0}})
    return m


def struct_pack(v):
    return (v & 0xFFFFFFFF).to_bytes(4, 'little')


def _s(**kw):
    d = dict(id=0x1234, picked=0x1234, right=40, bottom=30,
             counter=0, type=1)
    d.update(kw)
    return d


SETS = {
    'r-picked': _s(),
    # bl false: no counter/type writes, Render6 still runs
    'r-notpicked': _s(id=0x999),
    # counter 1 -> 2 -> 1: decrement does not reach 0, type stays RECTICLE
    'r-counter1': _s(counter=1),
    # word wrap: 0xFFFE -> 0xFFFF through ++, signed jle skips the restore
    'r-counterwrap': _s(counter=-2),
    # flip set: stub-returned rect.right == 0 -> whole body skipped
    'r-rect0right': _s(right=0),
    # flip set: rect.bottom == 0 -> second guard skips the body
    'r-rect0bottom': _s(bottom=0),
    # high-bit equal pair pins the 32-bit id compare
    'r-idwide': _s(id=0x80001234, picked=0x80001234),
    # bl false with wrapped counter: neither the bump nor the restore runs
    'r-notpicked-wrap': _s(id=0x777, counter=-2),
}
