"""0x547040 CRuleTables::GetSaveAdjustmentForSourceSprite, in a made-up world (tools/emu/world.py).

7 sets, found by the search in that module plus two hand-added; they reach
17 of the 18 basic blocks of the original. The one miss, 0x54705F, is the
add esp,0x10 dead tail after the noreturn CUtil::UtilAssert 0x780C00 call
in the pSprite==NULL path (the assert stub does not return).

- 'bane-bonus' pins nClass=CAIOBJECTTYPE_C_CLERIC(3), nSpecialization=
  SPECMASK_CLERIC_BANE(0x200000), nSavingThrow=0x10, m_nWIS=42 so all three
  legs of the cleric-of-Bane +1 bonus pass: the exe compares bl(nClass)==3
  (0x5470E8), then after the epilogue pops esi/ebx (0x5470E7/0x5470EB) reads
  the arg slots directly -- [esp+0x14] nSpecialization==0x200000 (0x5470EE)
  and [esp+0xc] nSavingThrow==0x10 (0x5470F8) -- and takes the inc eax at
  0x5470FF; ours matches (both sides return 17).
- 'null-sprite' passes pSprite=NULL: both sides fire the assert pair at
  0x54704A (call CUtil::UtilAssert 0x780C00, id 0x1b31 orig / ours
  __LINE__ 3911), EQUAL(assert).
"""
import world

CASE = world.case(0x547040, 195, 'CRuleTables', 'CRuleTables::GetSaveAdjustmentForSourceSprite')

SETS = {
    'draw-0': {'seed': 13},
    'draw-1': {'seed': 19},
    'draw-2': {'seed': 22},
    'draw-3': {'seed': 0},
    'draw-4': {'seed': 1},
    'bane-bonus': {'seed': 13, 'set': {'arg0.m_derivedStats.m_nWIS': 42, 'arg2': 16,
                                       'arg3': 3, 'arg4': 2097152, 'arg5': 0}},
    'null-sprite': {'seed': 19, 'set': {'arg0': 0}},
}


def build(side, inp, pe, addrs, ctx):
    return world.build(CASE, side, inp, pe, addrs, ctx)
