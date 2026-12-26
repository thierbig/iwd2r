"""0x4FA570 CMessageColorChange::Run -- deny loop, sprite gate, 7-color
fan-out.

exe (annotated listing /tmp/t183/4FA570.txt): retry loop --
GetDeny(m_targetId, THREAD_ASYNCH, &pSprite, INFINITE) on receiver
game+0x372C ([0x8CF6DC] -> +0x1C54 -> +0x372C), looped while SHARED /
DENIED (cells 0x851870 / 0x851871); any other non-SUCCESS status exits
without the release.  On SUCCESS: vcall [vptr+4] (GetObjectType) and
`cmp al,0x31` -- the exe folds TYPE_SPRITE to the immediate 49, ours
loads its ?TYPE_SPRITE@CGameObject@@2EB cell (= 49, planted 0x31
ours-side only, c45c030 precedent).  Then a 7-iteration loop (ebx 0..6)
per color byte: store m_colors[i] ([this+0xC+i]) at [pSprite+0x5C8+i]
(the exe inlines GetBaseStats; ours calls it out-of-line ->
&m_baseStats 0x5A4, .m_colors +0x24 -> the same flat 0x5C8+i), then
vcall [animvptr+0xA4] SetColorRange(range, value) where the exe passes
([0x85AB48] | i, m_colors[i]) -- the 0x85AB48 image byte is 0, so the
arg is i exactly, matching ours' plain index; the anim pointer is
[pSprite+0x50F0] inline in the exe, ours reaches the same cell via
GetAnimation() -> &m_animation 0x50EC and its out-of-line
CGameAnimation::SetColorRange reading [+4] (the ObjAnimation.h:2111
m_animation != NULL assert, UtilAssert 0x83f, never fires -- planted
non-NULL, UtilAssert stubbed noreturn both sides).  Finally
ReleaseDeny(m_targetId, THREAD_ASYNCH, INFINITE).  ret 0.

Fixture: fake sprite with a hand-built vtable (GetObjectType stub at
+0x4, ret compared) and a separate animation-type vtable at
[pSprite+0x50F0] (SetColorRange stub at +0xA4, both byte args
compared, call count is the observable); the 7 color slots at
pSprite+0x5C8 preseeded 0x99 so the loop's direct writes are proven;
constants SUCCESS/SHARED/DENIED/THREAD_ASYNCH planted 0/4/5/4 both
sides; chitin seam -- ours' real GetObjectGame/GetObjectArray run
natively over [chitin + m_pObjectGame] = game + (0x372C - live
m_cObjectArray) so ours' GetDeny receiver matches the exe's (c4f9590
precedent).  rets scripts drive the retry loop.
"""
from pathlib import Path
import struct

CASE = {
    'name': 'CMessageColorChange::Run',
    'short': 'deny loop -> sprite gate -> 7x color store + SetColorRange',
    'exe': 0x4FA570,
    'ours': 'CMessageColorChange::Run',
    'convention': 'thiscall',
    'this_class': 'CMessageColorChange',
    'this_size': 0x14,
    'members': ('m_targetId', 'm_colors'),
    'field_mapped': True,
    'extra': {
        'gd_orig': 0x599C70,
        'gd_ours': ('map',
                    '?GetDeny@CGameObjectArray@@QAEEHEPAPAVCGameObject@@I@Z'),
        'rd_orig': 0x59A010,
        'rd_ours': ('map', '?ReleaseDeny@CGameObjectArray@@QAEEHEI@Z'),
        'chitin_orig': 0x8CF6DC,
        'chitin_ours': ('map', '?g_pBaldurChitin@@3PAVCBaldurChitin@@A'),
        'suc_orig': 0x85186C,
        'suc_ours': ('map', '?SUCCESS@CGameObjectArray@@2EB'),
        'shr_orig': 0x851870,
        'shr_ours': ('map', '?SHARED@CGameObjectArray@@2EB'),
        'den_orig': 0x851871,
        'den_ours': ('map', '?DENIED@CGameObjectArray@@2EB'),
        'ta_orig': 0x851873,
        'ta_ours': ('map', '?THREAD_ASYNCH@CGameObjectArray@@2EB'),
        # exe folds TYPE_SPRITE into `cmp al,0x31`; ours reads its cell
        'tspr_ours': ('map', '?TYPE_SPRITE@CGameObject@@2EB'),
        'assert_orig': 0x780C00,
        'assert_ours': ('map', '?UtilAssert@CUtil@@SAXHPBD00@Z'),
    },
    'strings': [],
    'returns': 'void',
    'sets': ['full-path', 'colors-extreme', 'deny-miss', 'deny-retry',
             'deny-denied', 'non-sprite'],
}


def build(side, inp, pe, addrs, ctx):
    from machine import BLK_LO, BLK_PTR, STUB_PAGE, Machine, blk_alloc

    BLK_PTR[0] = BLK_LO

    GTOT = STUB_PAGE + 0x100            # sprite vtable +0x04 GetObjectType
    SCRAP = STUB_PAGE + 0x120           # anim-type vtable +0xA4 SetColorRange

    this = blk_alloc(0x14)
    pobj = blk_alloc(0x5100)            # covers the anim ptr at +0x50F0
    sprvt = blk_alloc(0x70)             # sprite vtable
    anobj = blk_alloc(0x10)             # animation-type object (vptr at 0)
    animvt = blk_alloc(0xB0)            # its vtable (+0xA4 SetColorRange)
    game = blk_alloc(0x10)
    chitin = blk_alloc(0x2000)

    m = Machine(side, pe, addrs[side], 'thiscall', this, CASE['this_size'],
                [])
    off = ctx['off'][side]

    # Per-image layout seam (exe frozen; ours live from the PDB so a
    # main layout change can not rot the fixture).  c4f9590 precedent.
    EXE_ARRAY_OFF = 0x372C              # CInfGame m_cObjectArray
    if side == 'ours':
        import layout
        pdb = Path(pe.path).with_suffix('.pdb')
        game_in_chitin = (layout.our_offsets(pdb, 'CBaldurChitin')
                          ['m_pObjectGame'][0])
        array_off = (layout.our_offsets(pdb, 'CInfGame')
                     ['m_cObjectArray'][0])
        game_pad = EXE_ARRAY_OFF - array_off
    else:
        game_in_chitin, game_pad = 0x1C54, 0

    # Message blob = `this`: vt dummy, m_targetId +4, m_colors +0xC
    m.uc.mem_write(this + 0x0, struct.pack('<I', 0))
    m.set_this(off['m_targetId'], struct.pack('<I', inp['tid']))
    m.set_this(off['m_colors'], bytes(inp['colors']))

    # Fake sprite: vtable (GetObjectType), 7 preseeded color slots at
    # +0x5C8 the loop overwrites, animation-type vtable ptr at +0x50F0.
    m.uc.mem_write(pobj, struct.pack('<I', sprvt))
    m.uc.mem_write(sprvt + 0x04, struct.pack('<I', GTOT))
    m.uc.mem_write(pobj + 0x5C8, b'\x99' * 7)
    m.uc.mem_write(pobj + 0x50F0, struct.pack('<I', anobj))
    m.uc.mem_write(anobj, struct.pack('<I', animvt))
    m.uc.mem_write(animvt + 0xA4, struct.pack('<I', SCRAP))

    m.uc.mem_write(addrs['chitin_' + side], struct.pack('<I', chitin))
    m.uc.mem_write(chitin + game_in_chitin,
                   struct.pack('<I', game + game_pad))
    m.uc.mem_write(addrs['suc_' + side], bytes([0]))    # SUCCESS
    m.uc.mem_write(addrs['shr_' + side], bytes([4]))    # retry state 1
    m.uc.mem_write(addrs['den_' + side], bytes([5]))    # retry state 2
    m.uc.mem_write(addrs['ta_' + side], bytes([4]))     # THREAD_ASYNCH
    if side == 'ours':
        m.uc.mem_write(addrs['tspr_ours'], bytes([0x31]))

    gd = {'name': 'CGameObjectArray::GetDeny', 'kind': 'code',
          'addr': addrs['gd_' + side], 'conv': 'thiscall',
          'nargs': 4, 'pop': 16,
          'arg_masks': [None, None, 0xFF, 0, None]}
    if inp['deny'] == 'miss':
        gd['default'] = {'ret': 2}
    else:
        gd['default'] = {'writes': [(2, [pobj])], 'ret': 0}
        if inp['deny'] == 'retry':
            gd['rets'] = [4, 4]
        elif inp['deny'] == 'denied':
            gd['rets'] = [4, 5]
    m.add_stub(gd)

    m.add_stub({'name': 'CGameObjectArray::ReleaseDeny', 'kind': 'code',
                'addr': addrs['rd_' + side], 'conv': 'thiscall',
                'nargs': 3, 'pop': 12, 'default': {'ret': 0},
                'arg_masks': [None, None, 0xFF, None]})

    m.add_stub({'name': 'CGameObject::GetObjectType', 'kind': 'code',
                'addr': GTOT, 'conv': 'thiscall', 'nargs': 0, 'pop': 0,
                'arg_masks': [0], 'default': {'ret': inp['otype']}})

    # CGameAnimationType::SetColorRange(range, value) -- both byte args
    # compared; 7 calls on the full path, none on non-sprite/miss.
    m.add_stub({'name': 'CGameAnimationType::SetColorRange', 'kind': 'code',
                'addr': SCRAP, 'conv': 'thiscall', 'nargs': 2, 'pop': 8,
                'arg_masks': [0xFF, 0xFF], 'default': {'ret': 0}})

    # m_animation != NULL (ObjAnimation.h:2111) -- planted non-NULL so
    # this must never fire; noreturn fails loudly if it does.
    m.add_stub({'name': 'CUtil::UtilAssert', 'kind': 'code',
                'addr': addrs['assert_' + side], 'conv': 'cdecl',
                'nargs': 4, 'pop': 0, 'noreturn': True})

    return m


W = dict(tid=0x1234, otype=0x31, deny='hit',
         colors=[0x11, 0x22, 0x33, 0x44, 0x55, 0x66, 0x00])

SETS = {
    # Deny hit on first try: 7 color stores at pSprite+0x5C8 and 7
    # SetColorRange(range=i, value=m_colors[i]) vcalls, ReleaseDeny.
    'full-path': dict(W),
    # Saturated payload under the full path.
    'colors-extreme': dict(W, tid=0xFFFFFFFF,
                           colors=[0xFF] * 7),
    # GetDeny returns the miss status (2): single call, no release,
    # no sprite work.
    'deny-miss': dict(W, deny='miss'),
    # SHARED twice then SUCCESS: two loop rounds, then the full path.
    'deny-retry': dict(W, deny='retry'),
    # SHARED then DENIED then SUCCESS: both retry gates exercised.
    'deny-denied': dict(W, deny='denied'),
    # GetObjectType != TYPE_SPRITE: straight to ReleaseDeny, the
    # preseeded color slots and zero SetColorRange calls prove the
    # loop is gated.
    'non-sprite': dict(W, otype=0x30),
}
