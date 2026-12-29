"""0x686DE0 CScreenWorld::EngineGameInit, in a made-up world (tools/emu/world.py).

5 sets, found by the search in that module; they reach 65 of the 66
basic blocks of the original.
No set reaches 0x68729F, and none can: 0x68729F is the drain loop's
loop-back count test (cmp [esi+0x1188],ebx / jne 0x687242); every round
enters it by mid-TB fallthrough from the delete tail 0x68729c, and the
block counter fires only at TB starts, so it never counts -- provably
executed (draw-0 --one: 3 rounds, n0/n1 delete m_pTrigger+data, n2 with
m_pTrigger pinned 0 takes je 0x687296). Counted entry would need the
je 0x687253 taken = RemoveHead 0x7fbe77 returning NULL while m_nCount
(the same [esi+0x1188]) != 0 -- a corrupt list; stubbing the callee
loops forever. Same undrivable state as ~CScreenWorld's miss 0x68675E
(0x6866C0). Side-by-side verified arm for arm: 29 member stores, the 10
panel SetActive calls (19/21/7/6/8/9/17/22/0 then GetPanel_22_0 ->
TRUE with the GetPanel_22_0 prelude inlined twice at 0x687165 and
0x6871b4), GetControl(1) with the merged-push trick (push ebp=1 at
0x6871de is GetControl's arg), field_11F0/field_11F4 guards writing
CInfinity::stru_8E79B8.bottom (ds:0x8e79c4) from field_11F8, field_1204
= 0 (the fix), the 11th GetPanel receiver spelled lea ecx,[esi+0x30] in
the exe (= this->m_cUIManager; ours spells it m_pEngineWorld->GetManager()
-> which is the same object since this == m_pEngineWorld during init,
GetManager 0x427850 returns &m_cUIManager).

Without the fix (0x687207, the byte at 0x1204 was not cleared) the sets draw-1,
draw-4 differ.
"""
import world

# skip: the first use of iwd2r::CurrentScreenLayout() fills our own layout table (not in the exe).
CASE = world.case(0x686DE0, 1253, 'CScreenWorld', 'CScreenWorld::EngineGameInit',
                  skip=('new#0+0x4', 'new#0+0x8', 'new#0+0xc'))

SETS = {
    'draw-0': {'seed': 0, 'set': {
        'chitin.field_4A2C[0]': 1,
        'chitin.field_4A2C[1]': 0,
        'this.m_deathSoundList.n2.data.m_pTrigger': 0,
    }},
    'draw-1': {'seed': 3, 'set': {'chitin.field_4A2C[0]': 0, 'chitin.field_4A2C[1]': 0}},
    'draw-2': {'seed': 4, 'set': {'chitin.field_4A2C[0]': 0, 'chitin.field_4A2C[1]': 0}},
    'draw-3': {'seed': 0, 'set': {'chitin.field_4A2C[0]': 1, 'chitin.field_4A2C[1]': 0}},
    'draw-4': {'seed': 5, 'set': {'chitin.field_4A2C[0]': 1, 'chitin.field_4A2C[1]': 0}},
}


def build(side, inp, pe, addrs, ctx):
    return world.build(CASE, side, inp, pe, addrs, ctx)
