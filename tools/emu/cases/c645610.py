"""0x645610 CUIControlButtonMapAreaMap::AddNote, in a made-up world (tools/emu/world.py).

10 sets: 4 from the search in that module, 3 deeper ones of an earlier round
and 3 by hand for the loop's later rounds and the empty list; they reach 20
of the 23 basic blocks of the original.
'panel-null'/'control-null' pin the pure GetPanel(2)/GetControl(arg0) lookups
to NULL and fire the guards at 0x645638 (exe __LINE__ 4067, ours
CScreenMap.cpp 2232) and 0x645666 (4071, ours 2238); 'dup' repeats an id
already in field_7BE (5) and takes the duplicate early return at
0x64574E in the FIRST round.
'round2-break' (list count 2, ids 5 and 9, the control found by 9 pinned to
m_nID 7 = arg0) takes that return in the SECOND round: GetControl 5, ids
differ, GetNext, GetControl 9, ids equal at 0x6456A5, break, nothing added.
'round3-add-other-null' (count 3, ids 5/9/11) makes GetControl(5) answer NULL
so round 1 takes the other-control-NULL arm (je 0x6456AB at 0x64569D), rounds
2 and 3 compare the ids, and AddTail links the new node after n2 (count 3->4).
'list-empty' plants count 0 and takes the head = tail = new arm at 0x645742.
Not tested here: every callee is a stub (the GetPanel vcall, CUIManager::GetPanel
0x4D4000, CUIPanel::GetControl 0x4D2CA0, CPlex::Create 0x7FB7A8, UtilAssert
0x780C00). The free-node arm (jne 0x6456FE at 0x6456BD: no new node block
when the list already has a free node) cannot be reached: the planted free list
is always empty, and ours has no such arm by design -- its CList::AddTail
allocates every node (compat/mfc_list.h:136) instead of reusing MFC free nodes.
Not reached: 0x645651/0x64567f are the dead add-esp tails behind
the noreturn UtilAssert 0x780C00, and 0x6456EA is the free-list rebuild
loop after CPlex::Create 0x7FB7A8 -- it runs on every first insert (the
changed lanes show the linking on both sides) but is entered only by
fall-through mid-translation-bubble and by its own back-edge inside that
same bubble, so the block hook never counts it.
"""
import world

CASE = world.case(0x645610, 325, 'CUIControlButtonMapAreaMap', 'CUIControlButtonMapAreaMap::AddNote')

P = 'chitin.m_pEngineMap+0x30.GetPanel(0x2)'

SETS = {
    'draw-0': {'seed': 0},
    'draw-1': {'seed': 4},
    'draw-2': {'seed': 16},
    'draw-3': {'seed': 17},
    'panel-null': {'seed': 0, 'set': {P: 0}},
    'control-null': {'seed': 0, 'set': {P + '.GetControl(0x7)': 0}},
    'dup': {'seed': 0, 'set': {'arg0': 5, 'this.field_7BE.n0.data': 5}},
    'round2-break': {'seed': 0, 'set': {'arg0': 7, 'this.field_7BE.count': 2, 'this.field_7BE.n0.data': 5,
                                        'this.field_7BE.n1.data': 9, P + '.GetControl(0x9).m_nID': 7}},
    'round3-add-other-null': {'seed': 0, 'set': {'arg0': 7, 'this.field_7BE.count': 3, 'this.field_7BE.n0.data': 5,
                                                 'this.field_7BE.n1.data': 9, 'this.field_7BE.n2.data': 11,
                                                 P + '.GetControl(0x5)': 0}},
    'list-empty': {'seed': 0, 'set': {'this.field_7BE.count': 0}},
}


def build(side, inp, pe, addrs, ctx):
    return world.build(CASE, side, inp, pe, addrs, ctx)
