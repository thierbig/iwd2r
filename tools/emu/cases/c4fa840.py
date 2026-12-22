"""0x4FA840 CMessageColorReset::Run -- deny loop, sprite gate, 8-slot
color-range reset from the sprite's own stats, ClearColorEffectsAll.

exe (annotated listing /tmp/t183/4FA840.txt): retry loop --
GetDeny(m_targetId, THREAD_ASYNCH, &pSprite, INFINITE) on receiver
game+0x372C ([0x8CF6DC] -> +0x1C54 -> +0x372C), looped while SHARED /
DENIED (cells 0x851870 / 0x851871); any other non-SUCCESS status exits
without the release.  On SUCCESS: vcall [vptr+4] (GetObjectType) and
`cmp al,0x31` -- the exe folds TYPE_SPRITE to the immediate 49, ours
loads its ?TYPE_SPRITE@CGameObject@@2EB cell (= 49, planted 0x31
ours-side only, c45c030 precedent).  Then an EIGHT-slot loop (esi
0..7, bound 0x4FA8F8 `cmp esi,8` / 0x4FA8FB `jl`): per slot the exe
reads the sprite's current stat byte [pSprite+0x5C8+i] (0x4FA8B8),
asserts m_animation != NULL (0x83f, .\\Include\\ObjAnimation.h,
UtilAssert 0x780C00), and vcalls [animvptr+0xA4]
SetColorRange(index, statByte) (0x4FA8F1) -- the value comes from the
sprite's header, NOT the message (CMessageColorReset carries no
payload).  Slot 7 reads pSprite+0x5CF, i.e. the byte after
m_colors[7], which in CCreatureFileHeader is m_effectVersion (+0x2B)
-- an in-struct read, both sides land on the same flat address (exe
inlines GetBaseStats to 0x5C8; ours calls it out-of-line ->
&m_baseStats 0x5A4 + .m_colors 0x24).  After the loop a second
m_animation != NULL assert (0x83c -- ours' out-of-line
CGameAnimation::ClearColorEffectsAll, ObjAnimation.h:2108) then the
no-arg vcall [animvptr+0x98] ClearColorEffectsAll (0x4FA92E).  Finally
ReleaseDeny(m_targetId, THREAD_ASYNCH, INFINITE).  ret (cdecl-clean,
no stack args).

Fixture: fake sprite with a hand-built vtable (GetObjectType stub at
+0x4, ret compared) and a separate animation-type object at
[pSprite+0x50F0] (vptr -> vtable with ClearColorEffectsAll stub at
+0x98 and SetColorRange stub at +0xA4, both byte args of the latter
compared; stub call counts are the observables); the 8 stat bytes at
pSprite+0x5C8 preseeded from the set so per-slot indexing and the
slot-7 m_effectVersion read are proven; constants SUCCESS/SHARED/
DENIED/THREAD_ASYNCH planted 0/4/5/4 both sides; chitin seam -- ours'
real GetObjectGame/GetObjectArray run natively over [chitin +
m_pObjectGame] = game + (0x372C - live m_cObjectArray) so ours'
GetDeny receiver matches the exe's (c4f9590 precedent).  rets scripts
drive the retry loop.  UtilAssert is stubbed noreturn both sides --
m_animation is planted non-NULL so neither assert may fire.
"""
from pathlib import Path
import struct

CASE = {
    'name': 'CMessageColorReset::Run',
    'short': 'deny loop -> sprite gate -> 8x SetColorRange + ClearColorEffectsAll',
    'exe': 0x4FA840,
    'ours': 'CMessageColorReset::Run',
    'convention': 'thiscall',
    'this_class': 'CMessageColorReset',
    'this_size': 0x8,
    'members': ('m_targetId',),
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
    SCEF = STUB_PAGE + 0x120            # anim vtable +0x98 ClearColorEffectsAll
    SCRAP = STUB_PAGE + 0x140           # anim vtable +0xA4 SetColorRange

    this = blk_alloc(0x8)
    pobj = blk_alloc(0x5100)            # covers the anim ptr at +0x50F0
    sprvt = blk_alloc(0x70)             # sprite vtable
    anobj = blk_alloc(0x10)             # animation-type object (vptr at 0)
    animvt = blk_alloc(0xB0)            # its vtable (0x98 / 0xA4)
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

    # Message blob = `this`: vt dummy, m_targetId +4 (no payload).
    m.uc.mem_write(this + 0x0, struct.pack('<I', 0))
    m.set_this(off['m_targetId'], struct.pack('<I', inp['tid']))

    # Fake sprite: vtable (GetObjectType), 8 preseeded stat bytes at
    # +0x5C8 the loop reads (slot 7 = header+0x2B m_effectVersion),
    # animation-type object ptr at +0x50F0 -> vptr -> vtable.
    m.uc.mem_write(pobj, struct.pack('<I', sprvt))
    m.uc.mem_write(sprvt + 0x04, struct.pack('<I', GTOT))
    m.uc.mem_write(pobj + 0x5C8, bytes(inp['colors']))
    m.uc.mem_write(pobj + 0x50F0, struct.pack('<I', anobj))
    m.uc.mem_write(anobj, struct.pack('<I', animvt))
    m.uc.mem_write(animvt + 0x98, struct.pack('<I', SCEF))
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

    # CGameAnimationType::SetColorRange(range, value) -- BYTE params
    # compared at byte width (masks align to raw with this at index 0):
    # ours' slot-7 value push is `mov cl,[header+0x2b]` into an ECX that
    # still holds pSprite, then `push ecx` -- upper bits are unspecified
    # per the x86 ABI and the callee reads the byte.  Call count is a
    # primary observable (exe 8).
    m.add_stub({'name': 'CGameAnimationType::SetColorRange', 'kind': 'code',
                'addr': SCRAP, 'conv': 'thiscall', 'nargs': 2, 'pop': 8,
                'arg_masks': [None, 0xFF, 0xFF], 'default': {'ret': 0}})

    # CGameAnimationType::ClearColorEffectsAll() -- no args, call
    # count observable (1 on the sprite path, 0 otherwise).
    m.add_stub({'name': 'CGameAnimationType::ClearColorEffectsAll',
                'kind': 'code', 'addr': SCEF, 'conv': 'thiscall',
                'nargs': 0, 'pop': 0, 'default': {'ret': 0}})

    # m_animation != NULL (ObjAnimation.h 0x83f loop / 0x83c tail) --
    # planted non-NULL so neither may fire; noreturn fails loudly.
    m.add_stub({'name': 'CUtil::UtilAssert', 'kind': 'code',
                'addr': addrs['assert_' + side], 'conv': 'cdecl',
                'nargs': 4, 'pop': 0, 'noreturn': True})

    return m


W = dict(tid=0x1234, otype=0x31, deny='hit',
         colors=[0x10, 0x21, 0x32, 0x43, 0x54, 0x65, 0x76, 0x87])

SETS = {
    # Deny hit on first try: 8 SetColorRange(i, stat[i]) vcalls (slot
    # 7 from the m_effectVersion byte) + 1 ClearColorEffectsAll +
    # ReleaseDeny.
    'full-path': dict(W),
    # Saturated stat bytes under the full path.
    'colors-extreme': dict(W, tid=0xFFFFFFFF, colors=[0xFF] * 8),
    # GetDeny returns the miss status (2): single call, no release,
    # no sprite work.
    'deny-miss': dict(W, deny='miss'),
    # SHARED twice then SUCCESS: two loop rounds, then the full path.
    'deny-retry': dict(W, deny='retry'),
    # SHARED then DENIED then SUCCESS: both retry gates exercised.
    'deny-denied': dict(W, deny='denied'),
    # GetObjectType != TYPE_SPRITE: straight to ReleaseDeny, zero
    # animation vcalls, stat bytes keep their preseed.
    'non-sprite': dict(W, otype=0x30),
}
