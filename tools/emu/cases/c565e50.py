"""0x565E50 IcewindCGameEffectAnimalRage::ApplyEffect, in a made-up world (tools/emu/world.py).

5 draw sets, found by the search in that module; the 9 sets together cover
all 36 basic blocks of the original (the stock search corpus pass reports
23/36 because it bypasses the case's build() and thus every loop fixture).
The 4 loop sets plant one node in the
GetAllInRange target list (rets_writes into the caller's list object at
stack slot 5; layout per compat/mfc_list.h: vptr/head/tail/count, matching
the exe ctor that stores the block size at +0x18) so the share loop at
0x565f75 runs with a planted heap node {pNext:0, pPrev:0, data:0x4002}:

- loop-nomatch: GetShare succeeds, sub_5852A0 ret 0 -> ReleaseShare and the
  loop back-edge (0x565fbe..0x565fe4).
- loop-deleted: GetShare ret 2 (not SUCCESS) -> the jne back-edge 0x565faa
  skips ReleaseShare.
- loop-match: sub_5852A0 ret 1 -> EquipMostDamagingMelee, rand#0 50
  keeps rand()%100 out of the berserk branch (0x565fe6..0x566015).
- loop-berserk: rand#0 4 -> CreateEffectBerserk + AddEffect
  (0x566022..0x56603d).  The rand#N key is the CRT response lambda's tag
  (world.py 'rand'/'iwd2r_rand' both draw from it, no .ret suffix).

All loop steering rides in 'set' keys ('loop-mode'/'sub-ret'/'gshare-rc'):
the search corpus keeps only seed/set/fix per set, so a custom top-level key
would vanish in the coverage pass and the loop blocks would count as missed.

The exe reads the node's data value straight into GetShare (0x565f7d mov
ebp,[eax+8], 0x565f98 push ebp) and ours casts GetNext()'s pointer value to
LONG without a dereference (src/IcewindCGameEffects.cpp:2462), so the
planted dword is the object id on both sides.  operator delete is stubbed
'free' on both sides because ours' inlined list dtor deletes the node while
the exe's stays auto-stubbed (c40e4b0 pattern); 'free' does not scrub, so
the planted bytes stay identical in the final-state compare.
"""
import struct

import world

CASE = world.case(0x565E50, 544, 'IcewindCGameEffectAnimalRage', 'IcewindCGameEffectAnimalRage::ApplyEffect', clean=True)

NODE = 0x11080000    # planted CList node {pNext:0, pPrev:0, data:id}
TARGET = 0x11090000  # planted GetShare out-pointer target
TARGET_ID = 0x4002

CASE['extra'].update({
    'gair8_orig': 0x46CD20,
    'gair8_ours': ('map', '?GetAllInRange@CGameArea@@QAEXPAU__POSITION@@ABVCPoint@@ABVCAIObjectType@@FPBEAAV?$CTypedPtrList@VCPtrList@@PAH@@HH@Z'),
    'gs_orig': 0x599A50,
    'gs_ours': ('map', '?GetShare@CGameObjectArray@@QAEEHEPAPAVCGameObject@@I@Z'),
    'rs_orig': 0x599E70,
    'rs_ours': ('map', '?ReleaseShare@CGameObjectArray@@QAEEHEI@Z'),
    'sub_orig': 0x5852A0,
    'sub_ours': ('map', '?sub_5852A0@IcewindMisc@@SAEPAVCGameSprite@@0@Z'),
    'eq_orig': 0x75DFD0,
    'eq_ours': ('map', '?EquipMostDamagingMelee@CGameSprite@@QAEFXZ'),
    'suc_orig': 0x85186C,
    'suc_ours': ('map', '?SUCCESS@CGameObjectArray@@2EB'),
    'ta_orig': 0x851873,
    'ta_ours': ('map', '?THREAD_ASYNCH@CGameObjectArray@@2EB'),
    'elt_orig': 0x8485E8,
    'elt_ours': ('map', '?EFFECT_LIST_TIMED@CGameAIBase@@2EB'),
    'opdel_orig': 0x7FC984,
    'opdel_ours': ('map', '??3@YAXPAXI@Z'),
})

SETS = {
    'draw-0': {'seed': 0},
    'draw-1': {'seed': 1},
    'draw-2': {'seed': 13},
    'draw-3': {'seed': 6},
    'draw-4': {'seed': 12},
    'loop-nomatch': {'seed': 0, 'set': {'loop-mode': 1, 'sub-ret': 0}},
    'loop-deleted': {'seed': 0, 'set': {'loop-mode': 1, 'gshare-rc': 2}},
    'loop-match': {'seed': 0, 'set': {'loop-mode': 1, 'sub-ret': 1, 'rand#0': 50}},
    'loop-berserk': {'seed': 0, 'set': {'loop-mode': 1, 'sub-ret': 1, 'rand#0': 4}},
}


def build(side, inp, pe, addrs, ctx):
    m = world.build(CASE, side, inp, pe, addrs, ctx)
    # steering rides in 'set' keys: the search corpus keeps only seed/set/fix
    # per set, so a custom key would vanish in the coverage pass (and with it
    # every loop block); unknown 'set' keys are inert for plain draws.
    s = inp.get('set') or {}
    if not s.get('loop-mode'):
        return m

    # one planted node, both sides: {pNext:0, pPrev:0, data:id}; TARGET is
    # only insurance for the GetShare out-pointer (nothing dereferences it).
    m.uc.mem_write(NODE, struct.pack('<III', 0, 0, TARGET_ID))
    m.uc.mem_write(TARGET, struct.pack('<III', 0, 0, 0))
    # static initializers never run in the emu; bake the constants both
    # sides read (c46d140 pattern for the CGameObjectArray statics).
    m.uc.mem_write(addrs['suc_' + side], bytes([0]))
    m.uc.mem_write(addrs['ta_' + side], bytes([1]))
    m.uc.mem_write(addrs['elt_' + side], bytes([1]))

    rc = s.get('gshare-rc', 0)

    def gshare(mch, raw):
        mch.uc.mem_write(raw[3], struct.pack('<I', TARGET))
        return rc, None

    # replaces the auto GetAllInRange stub on both sides; &targets is stack
    # slot 5 (receiver excluded), list object gets vptr=0 (never read),
    # head=tail=NODE, count=1.  Raw arg 3 is &CAIObjectType::ANYONE, a
    # per-image static the auto stub normalizes ('""') and a plain stub
    # records raw (exe 0x8c7748 vs ours 0xf34c20) -- mask it.
    m.add_stub({'name': 'CGameArea::GetAllInRange', 'kind': 'code',
                'addr': addrs['gair8_' + side], 'conv': 'thiscall',
                'nargs': 8, 'pop': 32,
                'arg_masks': [None, None, None, 0, None, None, None, None, None],
                'default': {'ret': 0},
                'rets_writes': [[(5, [0, NODE, NODE, 1])]]})
    m.add_stub({'name': 'CGameObjectArray::GetShare', 'kind': 'code',
                'addr': addrs['gs_' + side], 'conv': 'thiscall',
                'nargs': 4, 'pop': 16,
                'arg_masks': [None, None, 0xFF, 0, None],
                'action': gshare})
    m.add_stub({'name': 'CGameObjectArray::ReleaseShare', 'kind': 'code',
                'addr': addrs['rs_' + side], 'conv': 'thiscall',
                'nargs': 3, 'pop': 12, 'default': {'ret': 0}})
    m.add_stub({'name': 'IcewindMisc::sub_5852A0', 'kind': 'code',
                'addr': addrs['sub_' + side], 'conv': 'cdecl',
                'nargs': 2, 'pop': 0, 'default': {'ret': s.get('sub-ret', 0)}})
    m.add_stub({'name': 'CGameSprite::EquipMostDamagingMelee', 'kind': 'code',
                'addr': addrs['eq_' + side], 'conv': 'thiscall',
                'nargs': 0, 'pop': 0, 'default': {'ret': 0}})
    m.add_stub({'name': 'operator delete', 'kind': 'code',
                'addr': addrs['opdel_' + side],
                'conv': 'cdecl' if side == 'orig' else 'stdcall',
                'nargs': 1 if side == 'orig' else 2, 'pop': 0,
                'arg_masks': [0] if side == 'orig' else [0, 0xFF],
                'action': 'free', 'inline_ok': True})
    return m
