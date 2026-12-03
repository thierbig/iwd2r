"""0x49FC90 IcewindCGameEffectSuppressHPDisplay::Copy(this).

Batch-B7 template (docs/evidence/49FC90.md; same shape as c4a08c0): one GetItemEffect/new/
ctor/delete/CopyFromBase shape shared by eight Copy rows.  The exe body
(0x4a08c0..0x4a0906) is:
    call 0x4A4B00 CGameEffect::GetItemEffect -> ITEM_EFFECT* (ECX=this)
    push 0x18c; call 0x7FC95B operator new
    test/eax je NULL arm (puVar2 = 0, ctor skipped)
    else: push flag=0;; push [ecx+0x88],[ecx+0x84],[ecx+0x10c],lea ecx+[0x7c]
          push ITEM_EFFECT; call 0x48C310 CGameEffect::CGameEffect
          mov [eax], 0x84bae8           (vtable 0x84bae8)
    call 0x7FC984 operator delete(ITEM_EFFECT)   -- unconditional
    CopyFromBase(this + 4)                     -- receiver = the new block
    return the new block (or 0)

Stub plan -- identical stub NAME per side so the recorded call streams
compare (c4a0880 sibling precedent):
  GetItemEffect: thiscall nargs 0, 'plain' returning a pre-allocated blk
    ITEM_EFFECT block (nothing derefs it -- it only flows into the ctor and
    delete args, which normalize to the same blk offset per side).
  operator new: cdecl nargs 1, 'bump_new' (the pushed size is itself part
    of the recorded arg stream, so exe 0x18c vs ours sizeof(class) is
    compared); inp['new_null'] switches it to 'plain' ret 0 -> the NULL
    arm: ctor+vtable skipped, delete + CopyFromBase still run, return 0.
  CGameEffect::CGameEffect (base ctor): exe hook 0x48C310 (the exe inlines
    the derived ctor: direct base call + own vtable store); ours the map's
    ??0CGameEffect@@QAE@PAUItem_effect_st@@ABVCPoint@@HV2@H@Z -- ours' real
    derived ctor runs NATIVELY (empty body, just forwards FALSE) so the
    flag literal flows through real code on both sides; thiscall nargs 6
    pop 0x18 'plain'.
  operator delete: cdecl nargs 1 'plain' -- its arg is the blk-resident
    ITEM_EFFECT, not a bump block, so there is nothing for 'free' to do.
  CopyFromBase: thiscall nargs 1 pop 4 'plain' -- receiver = the new block
    (heap), stack arg = this+4 (the CGameEffectBase subobject); 0x48C670
    itself is a separate row, not this one.

vptr_norm zaps the per-image derived-vtable store (exe does it inline after
the stubbed ctor; ours inside the native derived ctor).

Not drivable arms, both images: the `if (in_ECX==0)` guard around the
this+4 upcast (Machine always sets ECX); GetItemEffect's real body.

Sets: happy decode values; all-zero; negative dwords; 0x7fffffff edges;
0x80000000 sign edges; distinct-values arg-order guard; operator-new
returning NULL.
"""

import struct

BASE_MANGLED = '??0CGameEffect@@QAE@PAUItem_effect_st@@ABVCPoint@@HV2@H@Z'

# `this` offsets, identical on both images (exe Copy reads exactly these;
# ours' compiled Copy is checked against them by the arg stream itself):
OFF_SRC_X = 0x7C        # CPoint m_source.x (passed by reference)
OFF_SRC_Y = 0x80        # CPoint m_source.y
OFF_SRC_ID = 0x10C      # m_sourceID
OFF_TGT_X = 0x84        # CPoint m_target.x (passed by value)
OFF_TGT_Y = 0x88        # CPoint m_target.y
THIS_SIZE = 0x190       # covers 0x10C with slack; no field hidden
EFF_SIZE = 0x40         # fake ITEM_EFFECT block, never dereferenced

CASE = {
    'name': 'IcewindCGameEffectProtectionFromEvil::Copy',
    'short': 'SuppressHPDisplay::Copy',
    'exe': 0x49FC90,
    'ours': 'IcewindCGameEffectSuppressHPDisplay::Copy',
    'convention': 'thiscall',
    'this_class': None,             # offsets hardcoded above (docstring)
    'this_size': THIS_SIZE,
    'members': (),
    'field_mapped': False,
    'extra': {'base_orig': 0x48C310, 'base_ours': ('map', BASE_MANGLED),
              'geteff_orig': 0x4A4B00,
              'geteff_ours': ('map', 'CGameEffect::GetItemEffect'),
              'new_orig': 0x7FC95B, 'new_ours': ('map', '??2@YAPAXI@Z'),
              'del_orig': 0x7FC984, 'del_ours': ('map', '??3@YAXPAX@Z'),
              'cfb_orig': 0x48C670,
              'cfb_ours': ('map', 'CGameEffect::CopyFromBase')},
    'vptr_norm': True,
    'returns': 'ptr',
}


def build(side, inp, pe, addrs, ctx):
    from machine import BLK_LO, BLK_PTR, Machine, blk_alloc
    BLK_PTR[0] = BLK_LO
    eff = blk_alloc(EFF_SIZE)
    this = blk_alloc(THIS_SIZE)
    m = Machine(side, pe, addrs[side], 'thiscall', this, THIS_SIZE, [])

    def seed(off, val):
        m.set_this(off, struct.pack('<i', val))

    seed(OFF_SRC_X, inp['srcx'])
    seed(OFF_SRC_Y, inp['srcy'])
    seed(OFF_SRC_ID, inp['srcid'])
    seed(OFF_TGT_X, inp['x'])
    seed(OFF_TGT_Y, inp['y'])

    m.add_stub({'name': 'CGameEffect::GetItemEffect',
                'kind': 'code', 'addr': addrs['geteff_' + side],
                'conv': 'thiscall', 'nargs': 0, 'pop': 0,
                'action': 'plain', 'ret': eff})
    m.add_stub({'name': 'operator new',
                'kind': 'code', 'addr': addrs['new_' + side],
                'conv': 'cdecl', 'nargs': 1, 'pop': 0, 'ret': 0,
                'inline_ok': True,
                'action': 'plain' if inp.get('new_null') else 'bump_new'})
    m.add_stub({'name': 'CGameEffect::CGameEffect',
                'kind': 'code', 'addr': addrs['base_' + side],
                'conv': 'thiscall', 'nargs': 6, 'pop': 0x18,
                'action': 'plain', 'ret': 0})
    m.add_stub({'name': 'operator delete',
                'kind': 'code', 'addr': addrs['del_' + side],
                'conv': 'cdecl', 'nargs': 1, 'pop': 0,
                'action': 'plain', 'ret': 0})
    m.add_stub({'name': 'CGameEffect::CopyFromBase',
                'kind': 'code', 'addr': addrs['cfb_' + side],
                'conv': 'thiscall', 'nargs': 1, 'pop': 4,
                'action': 'plain', 'ret': 0})
    return m


SET_IN = dict(srcx=1024, srcy=768, srcid=0x1234, x=100, y=50)

SETS = {
    # happy decode-shaped values
    's01-decode': dict(SET_IN),
    # zero everywhere: the flag literal (0) and the arg stream must survive
    's02-zero': dict(srcx=0, srcy=0, srcid=0, x=0, y=0),
    # negative / sign-extended dwords on every seeded slot
    's03-negative': dict(srcx=-1, srcy=-2, srcid=-3, x=-32768, y=-4),
    # 0x7fffffff edges
    's04-edges': dict(srcx=0x7FFFFFFF, srcy=0x7FFFFFFE, srcid=0x7FFFFFFD,
                      x=32767, y=32766),
    # 0x80000000 sign edges
    's05-sign-edge': dict(srcx=-2147483648, srcy=2147483647,
                          srcid=-2147483648, x=-2147483648, y=2147483647),
    # distinct dwords everywhere: arg-order guard for the ctor shuffle
    's06-swap-guard': dict(srcx=0xAAA0001, srcy=0xBBB0002, srcid=0xCCC0003,
                           x=7, y=9),
    # operator new returns NULL: ctor+vtable skipped, delete + CopyFromBase
    # still run (receiver 0, arg this+4), return 0
    's07-new-null': dict(SET_IN, new_null=True),
}
