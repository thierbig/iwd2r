"""0x52A640 CProjectile::GetSourcePosition(nObjectId, CPoint& pt,
BOOLEAN bLaunchOffset) -- static cdecl (exe 0x52A640-0x52ACB8; ours
CProjectile.cpp:3047, mangled ?GetSourcePosition@CProjectile@@SAXHAAVCPoint@@E@Z).

Evidence docs/evidence/52A640.md.  Vanilla:
  g_pBaldurChitin (0x8CF6DC) -> [chitin+0x1C54] CInfGame -> array at
  game+0x372C; GetShare(id, THREAD_ASYNCH, &pObj, -1); miss returns with
  NO ReleaseShare.  Hit: GetObjectType() (vtable +4) selects
    generic 0x00/0x01/0x10/0x20/0x30/0x31/0x40/0x50 -> GetPos (vtable
    +0x1C) copied into *pt;
    0x11 container -> dword CPoint at +0x89A;
    0x21 door -> two zero-extended WORDs at +0x650/+0x652;
    0x41 trigger -> dword CPoint at +0x616;
    default -> UtilAssert line 0xE06 (UNDRIVEN, excluded: exe's assert
    returns and falls on, ours' noreturn UtilAssert is a different
    assert-semantics arm).
  With bLaunchOffset && GetObjectType() == TYPE_SPRITE 0x31:
    m_nDirection (exe +0x5380, ours live) selects 16 pair arms; straight
    arms call GetEllipseRect once: 0/1 +bottom>>1 to y, 4/5 -2*right to
    x and +1 to y, 8/9 -2*bottom to y, 12/13 +2*right to x and +1 to y.
    Diagonal arms 2/3, 6/7, 10/11, 14/15 compute the ellipse radius in
    16-bit squares: a=bottom^2, b=right^2, product=(a*b)/(a+b) signed
    32-bit divide, truncated sqrt, then +/-2*offset on x and y.  The
    exe inlines this at 0x52A79A-0x52A889; ours calls the real
    CProjectile::GetLaunchOffset (CProjectile.cpp:3150).  Domain values
    are chosen so 16-bit squares do not wrap; default direction assert
    line 0xE50 UNDRIVEN, excluded (same reason).
  Tail: ReleaseShare(id, THREAD_ASYNCH, -1) on every hit.

Fixture / layout drift (per-side plants, verified in disassembly):
  - chitin -> CInfGame -> CGameObjectArray: g2.plant_g2 seam.  exe
    inlines [chitin+0x1C54] + 0x372C; ours runs its real GetObjectGame
    0x40ca40 / GetObjectArray 0x63a5b0.  The array receiver arrives at
    the SAME absolute game+0x372C on both sides, so GetShare /
    ReleaseShare receivers compare unmasked.
  - exe m_animation at sprite+0x50F0 is a POINTER to a CGameAnimation
    whose vtable slot +0x54 is GetEllipseRect; ours embeds CGameAnimation
    at sprite+offs(m_animation) (live 0x4774) with CGameAnimationType*
    at +4, and its real GetEllipseRect 0x4dd050 virtual-calls slot +0x54
    on that type object.  Both sides are handed the SAME anim object
    blob (exe: sprite+0x50F0 = anim; ours: sprite+offs+4 = anim) whose
    first dword is the shared fake vtable with +0x54 = one stub.  The
    stub's `this` therefore compares equal.
  - object type positions: CGameContainer/CGameDoor/CGameTrigger read
    directly at exe literals 0x89A/0x650/0x652/0x616 vs ours live PDB
    offsets (0x880/0x658/0x65A/0x616).
  - vtable slots +4 (GetObjectType) and +0x1C (GetPos) are shared
    STUB_PAGE pocket stubs; the object blob is the same address on both
    sides.

Waivers:
  - CGameAnimationType::GetEllipseRect stub is inline_ok: the exe's
    inlined GetLaunchOffset invokes the virtual slot FOUR times per
    diagonal arm (re-fetching the same rect), ours' real GetLaunchOffset
    calls GetEllipseRect once and reads both right/bottom from the
    returned CRect.  Same compiler-shape asymmetry, same values; final
    pt state still pins the math.
  - GetShare/ReleaseShare flag args masked 0xFF (BYTE read from each
    side's own image; planted 1 at THREAD_ASYNCH both sides).  &pObj is
    a stack local ('STACK*' both sides) on both sides.

Second read (Task 259, whole listing 0x52A640-0x52ACB8 against the
source, stack slots named): same in every arm -- both switch byte maps
(0x52ACD0 types -> 0/0/1/2/0/3/0/4, 0x52AD44 directions -> 00 00 11 11
.. 77 77) and jump tables, door WORDs zero-extended, m_nDirection sign
extended then `ja 0xF`, `sar ecx,1` on bottom, 16-bit `imul` squares,
(a*b)/(a+b) by idiv, CRT sqrt + ftol, `shl ...,1` on right, the four
apply blocks, ReleaseShare tail.  New sets decide what the 30 left
open: odd and negative-odd bottom (sar), 16-bit wrap of the squares
(positive product), right*2 carry out of bit 31, and the two noreturn
asserts (direction default, NULL animation type).  NOT decidable here:
a negative product (both squares wrapped, e.g. 200x200) -- the exe's
CRT sqrt takes its domain path (0x7E80AE -> 0x7EED17 -> raise -> the
CRT signal machinery -> __getptd -> TlsGetValue through IAT 0x847284),
and the emulator supplies no TLS imports, so the side errors; in the
game every m_rEllipse is a compile-time literal (right/bottom <= 64),
so the squares never wrap in play.
  - UtilAssert is a noreturn stub with all four args masked (line,
    file, expression differ by build); both sides must stop there.
"""

import struct
from pathlib import Path

CASE = {
    'name': 'CProjectile::GetSourcePosition',
    'short': 'CProjectile::GetSourcePosition',
    'exe': 0x52A640,
    'ours': ('map',
             '?GetSourcePosition@CProjectile@@SAXHAAVCPoint@@E@Z'),
    'convention': 'cdecl',
    'this_class': None,
    'this_size': 4,
    'members': (),
    'field_mapped': False,
    'vptr_norm': False,
    'strings': [],
    'extra': {
        'getshare_orig': 0x599A50,
        'getshare_ours': ('map',
                          '?GetShare@CGameObjectArray@@QAEEHEPAPAVCGameObject@@I@Z'),
        'releaseshare_orig': 0x599E70,
        'releaseshare_ours': ('map',
                              '?ReleaseShare@CGameObjectArray@@QAEEHEI@Z'),
        'chitin_orig': 0x8CF6DC,
        'chitin_ours': ('map', '?g_pBaldurChitin@@3PAVCBaldurChitin@@A'),
        'suc_orig': 0x85186C,
        'suc_ours': ('map', '?SUCCESS@CGameObjectArray@@2EB'),
        'ta_orig': 0x851873,
        'ta_ours': ('map', '?THREAD_ASYNCH@CGameObjectArray@@2EB'),
        'ua_ours': ('map', '?UtilAssert@CUtil@@SAXHPBD00@Z'),
    },
    'returns': 'void',
}

# exe literals (objdump 0x52a640-0x52acb8)
EXE_ANIM_PTR = 0x50F0       # m_animation POINTER member on exe sprite
EXE_DIR = 0x5380            # m_nDirection SHORT
EXE_CONTAINER_POS = 0x89A
EXE_DOOR_X = 0x650
EXE_DOOR_Y = 0x652
EXE_TRIGGER_POS = 0x616
TYPE_SPRITE = 0x31
EXE_UA = 0x780C00             # CUtil::UtilAssert

OBJ_SZ = 0x5400             # exe sprite extent 0x5380+2; covers 0x89E too

VT_OBJT = 0x100             # shared pocket: GetObjectType vtable +4
VT_POS = 0x110              # shared pocket: GetPos vtable +0x1C
VT_ELL = 0x120              # shared pocket: GetEllipseRect vtable +0x54


def build(side, inp, pe, addrs, ctx):
    from machine import BLK_LO, BLK_PTR, STUB_PAGE, Machine, blk_alloc
    import g2

    g2.AUX_PTR[0] = g2.AUX_LO
    BLK_PTR[0] = BLK_LO

    if side == 'ours':
        import layout
        pdb = Path(pe.path).with_suffix('.pdb')
        o_spr = layout.our_offsets(pdb, 'CGameSprite')
        off_dir = o_spr['m_nDirection'][0]
        off_anim = o_spr['m_animation'][0]
        off_cont = layout.our_offsets(pdb,
                                      'CGameContainer')['m_posTrapOrigin'][0]
        o_door = layout.our_offsets(pdb, 'CGameDoor')
        off_doorx = o_door['m_posXTrapOrigin'][0]
        off_doory = o_door['m_posYTrapOrigin'][0]
        off_trig = layout.our_offsets(pdb,
                                      'CGameTrigger')['m_posTrapOrigin'][0]
        assert off_dir + 2 <= OBJ_SZ
        assert off_anim + 8 <= OBJ_SZ
        assert off_cont + 8 <= OBJ_SZ
        assert off_trig + 8 <= OBJ_SZ
        assert max(off_doorx, off_doory) + 2 <= OBJ_SZ
        g2offs = g2.ours_g2_offsets(pdb)
    else:
        off_dir = EXE_DIR
        off_anim = EXE_ANIM_PTR
        off_cont = EXE_CONTAINER_POS
        off_doorx, off_doory = EXE_DOOR_X, EXE_DOOR_Y
        off_trig = EXE_TRIGGER_POS
        g2offs = None

    nidb = blk_alloc(4)
    ptb = blk_alloc(8)
    lbb = blk_alloc(4)
    posb = blk_alloc(8)
    vtable = blk_alloc(0x100)
    rect = blk_alloc(0x10)

    m = Machine(side, pe, addrs[side], 'cdecl', 0, 0,
                [('id', nidb, 4, 'val'),
                 ('pt', ptb, 8, 'ref'),
                 ('launch', lbb, 4, 'val')])
    uc = m.uc

    m.uc.mem_map(g2.AUX_LO, g2.AUX_SZ)
    game = g2.aux_alloc(g2.GAME_SZ)
    chitin = g2.aux_alloc(g2.CHITIN_SZ)
    obj = g2.aux_alloc(OBJ_SZ)
    anim = g2.aux_alloc(0x40)
    animvt = g2.aux_alloc(0x100)

    # arguments
    typ = inp.get('type', 0x31)
    launch = int(inp.get('launch', 0))   # BOOLEAN byte: any value
    uc.mem_write(nidb, struct.pack('<i', inp.get('id', 0x1234)))
    uc.mem_write(ptb, struct.pack('<ii', inp.get('ptx', 10),
                                  inp.get('pty', 20)))
    uc.mem_write(lbb, struct.pack('<I', launch))
    # static bytes planted like c46d140: SUCCESS=0, THREAD_ASYNCH=1
    uc.mem_write(addrs['suc_' + side], bytes([0]))
    uc.mem_write(addrs['ta_' + side], bytes([1]))

    # g2 seam: exe inline [chitin+0x1C54] + 0x372C, ours real accessors
    g2.plant_g2(m, side, addrs, game, chitin,
                {'tstop': 0, 'tcast': 0}, offs=g2offs)

    # object + fake vtable
    uc.mem_write(obj, struct.pack('<I', vtable))
    uc.mem_write(vtable + 0x04, struct.pack('<I', STUB_PAGE + VT_OBJT))
    uc.mem_write(vtable + 0x1C, struct.pack('<I', STUB_PAGE + VT_POS))
    px, py = inp.get('pos', (5000, 6000))
    uc.mem_write(posb, struct.pack('<ii', px, py))

    if typ == 0x11:
        tx, ty = inp.get('trap', (123, 456))
        uc.mem_write(obj + off_cont, struct.pack('<ii', tx, ty))
    elif typ == 0x21:
        dx, dy = inp.get('door', (0xFFFF, 0x8001))
        uc.mem_write(obj + off_doorx, struct.pack('<H', dx & 0xFFFF))
        uc.mem_write(obj + off_doory, struct.pack('<H', dy & 0xFFFF))
    elif typ == 0x41:
        tx, ty = inp.get('trap', (789, -321))
        uc.mem_write(obj + off_trig, struct.pack('<ii', tx, ty))

    rl, rt, rr, rb = inp.get('rect', (0, 0, 40, 64))
    uc.mem_write(rect, struct.pack('<iiii', rl, rt, rr, rb))
    if typ == TYPE_SPRITE and launch:
        d = inp.get('dir', 0)
        # any SHORT: outside 0..15 both sides take the default assert
        uc.mem_write(obj + off_dir, struct.pack('<h', (d + 0x8000) % 0x10000 - 0x8000))
        # exe: m_animation pointer at +0x50F0 -> anim object;
        # ours: embedded CGameAnimation's m_animation ptr at off_anim+4.
        animp = 0 if inp.get('animnull', False) else anim
        if side == 'orig':
            uc.mem_write(obj + off_anim, struct.pack('<I', animp))
        else:
            uc.mem_write(obj + off_anim + 4, struct.pack('<I', animp))
        uc.mem_write(anim, struct.pack('<I', animvt))
        uc.mem_write(animvt + 0x54, struct.pack('<I', STUB_PAGE + VT_ELL))

    # --- stubs
    hit = inp.get('miss', False) is False
    gs = {'name': 'CGameObjectArray::GetShare', 'kind': 'code',
          'addr': addrs['getshare_' + side], 'conv': 'thiscall',
          'nargs': 4, 'pop': 16,
          'arg_masks': [None, None, 0xFF, None, None]}
    if hit:
        gs['default'] = {'writes': [(2, [obj])], 'ret': 0}
    else:
        gs['default'] = {'ret': 2}
    m.add_stub(gs)
    m.add_stub({'name': 'CGameObjectArray::ReleaseShare', 'kind': 'code',
                'addr': addrs['releaseshare_' + side], 'conv': 'thiscall',
                'nargs': 3, 'pop': 12,
                'arg_masks': [None, None, 0xFF, None],
                'default': {'ret': 0}})
    m.add_stub({'name': 'CGameObject::GetObjectType', 'kind': 'code',
                'addr': STUB_PAGE + VT_OBJT, 'conv': 'thiscall',
                'nargs': 0, 'pop': 0, 'default': {'ret': typ}})
    m.add_stub({'name': 'CGameObject::GetPos', 'kind': 'code',
                'addr': STUB_PAGE + VT_POS, 'conv': 'thiscall',
                'nargs': 0, 'pop': 0, 'default': {'ret': posb}})
    m.add_stub({'name': 'CGameAnimationType::GetEllipseRect',
                'kind': 'code', 'addr': STUB_PAGE + VT_ELL,
                'conv': 'thiscall', 'nargs': 0, 'pop': 0,
                'default': {'ret': rect}, 'inline_ok': True})
    # default-direction / NULL animation-type asserts: noreturn, args
    # (line, file, expression) differ by build and are masked.
    m.add_stub({'name': 'CUtil::UtilAssert', 'kind': 'code',
                'addr': EXE_UA if side != 'ours' else addrs['ua_ours'],
                'conv': 'cdecl', 'nargs': 4, 'pop': 0,
                'arg_masks': [0, 0, 0, 0], 'default': {'ret': 0},
                'noreturn': True})
    return m


SETS = {
    '00-share-miss': dict(miss=True, type=0x31, launch=0),
    '01-type-00': dict(type=0x00, launch=0),
    '02-type-01': dict(type=0x01, launch=0),
    '03-type-10': dict(type=0x10, launch=0, pos=(-100, -200)),
    '04-type-20': dict(type=0x20, launch=0),
    '05-type-30': dict(type=0x30, launch=0),
    '06-type-31-nolaunch-dir-ignored': dict(type=0x31, launch=0, dir=99),
    '07-type-40': dict(type=0x40, launch=0),
    '08-type-50': dict(type=0x50, launch=0, pos=(0x7FFFFFF0, 0x7FFFFFF0)),
    '09-container': dict(type=0x11, launch=0,
                         trap=(-3456, 7890)),
    '10-door-words': dict(type=0x21, launch=0, door=(0xFFFF, 0x8001)),
    '11-trigger': dict(type=0x41, launch=0, trap=(789, -321)),
    '12-launch-nonsprite-container': dict(type=0x11, launch=1,
                                          trap=(11, 22)),
    **{'dir-%02d' % d: dict(type=0x31, launch=1, dir=d, pos=(100, 200),
                            rect=(0, 0, 40, 64))
       for d in range(16)},
    # diagonal with values that round/truncate differently than 40/64
    'dir-03-diag-odd': dict(type=0x31, launch=1, dir=3, pos=(-7, 9),
                            rect=(0, 0, 30, 50)),
    # second read: sar on an odd and a negative-odd bottom
    'dir-00-bottom-odd': dict(type=0x31, launch=1, dir=0, pos=(100, 200),
                              rect=(0, 0, 40, 7)),
    'dir-01-bottom-neg-odd': dict(type=0x31, launch=1, dir=1,
                                  pos=(100, 200), rect=(0, 0, 40, -7)),
    'dir-08-bottom-neg': dict(type=0x31, launch=1, dir=8, pos=(100, 200),
                              rect=(0, 0, 40, -7)),
    # second read: right*right wraps in 16 bits (200*200 = -25536 as SHORT)
    'dir-02-wrap-positive': dict(type=0x31, launch=1, dir=2, pos=(100, 200),
                                 rect=(0, 0, 200, 100)),
    'dir-10-wrap-positive': dict(type=0x31, launch=1, dir=10, pos=(100, 200),
                                 rect=(0, 0, 200, 100)),
    # second read: right*2 carries out of bit 31 (shl ecx,1)
    'dir-04-right-shl-carry': dict(type=0x31, launch=1, dir=4,
                                   pos=(100, 200), rect=(0, 0, 0x40000000, 64)),
    'dir-12-right-shl-carry': dict(type=0x31, launch=1, dir=12,
                                   pos=(100, 200), rect=(0, 0, 0x40000000, 64)),
    # second read: the two noreturn asserts
    'dir-neg-assert': dict(type=0x31, launch=1, dir=-1, pos=(100, 200)),
    'dir-16-assert': dict(type=0x31, launch=1, dir=16, pos=(100, 200)),
    'dir-00-anim-null-assert': dict(type=0x31, launch=1, dir=0,
                                    pos=(100, 200), animnull=True),
    # second read: the apply blocks carry out of LONG range
    'dir-02-pos-overflow': dict(type=0x31, launch=1, dir=2,
                                pos=(0x7FFFFFF0, 0x7FFFFFF0)),
    'dir-04-pos-overflow': dict(type=0x31, launch=1, dir=4,
                                pos=(0x7FFFFFF0, 0x7FFFFFF0)),
    'dir-08-pos-overflow': dict(type=0x31, launch=1, dir=8,
                                pos=(100, -0x7FFFFFF9)),
    # second read: bLaunchOffset is tested as a byte (any non-zero is true)
    'launch-byte-0x80': dict(type=0x31, launch=0x80, dir=13, pos=(100, 200)),
    'launch-byte-0x100-truncated': dict(type=0x31, launch=0x100, dir=13,
                                        pos=(100, 200)),
    'dir-03-anim-null-assert': dict(type=0x31, launch=1, dir=3,
                                    pos=(100, 200), animnull=True),
}
