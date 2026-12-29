"""0x6380E0 CScreenKeymaps::CScreenKeymaps, in a made-up world (tools/emu/world.py).

5 sets: seeds 0-2 found by the search in that module, the two 'planted' sets
added by reading.  Every set reaches 99 of the 99 basic blocks of the original.

What is compared: the call list (CBaldurEngine::CBaldurEngine, SetVideoMode(0),
the CKeyInfo::CKeyInfo calls -- 92 of the zeroing loop and 92 of the table with
their key / delay / rate arguments) and the cells of *this that differ from the
garbage the seed drew.

Read again (task 260), the whole function against ours (0x6380E0 .. 0x638D42):
the 92 table entries (key, delay, rate pushed at 0x638173 .. 0x638CC9, stored
two dwords each at 0x106 + 8*n, last 0x638CD8 / 0x638CE1), the list at +0x44E
(0x63813D), the 4 stores before SetVideoMode (0x638148 .. 0x638162) and the 11
at the end (0x638CE7 .. 0x638D2C) are ours' line for line; no difference.

CKeyInfo::CKeyInfo runs for real ('real' below): an entry whose delay or rate
argument is 0 takes g_pChitin->m_nKeyboardDelay / m_nKeyboardSpeed (0x7B5611,
0x7B5628), so the table cells hold key, delay and rate, not only the arguments.

Blind spot of seeds 0-2 (the same as in c667ec0): a store of 0 into a cell the
seed drew as 0 is not in the 'changed' list, and neither is a table byte that
was 0 already.  'planted' pins every member the constructor stores to, every
byte non-zero, and both chitin defaults: so the 11 dword stores (0x638148,
0x638CED, 0x638CF3, 0x638CFC, 0x638D02, 0x638D0A, 0x638D10, 0x638D16,
0x638D20, 0x638D26, 0x638D2C), the 4 BYTE stores (0x63814E, 0x638154,
0x638162, 0x638CE7), the list's head / tail / count (0x63813D, drawn as a
list of three nodes by m_lPopupStack.count) and the 184 table dwords are
compared whole: an entry stored to the wrong index stays non-zero on one
side.  'planted-2' is the same over another draw.  The list's block size
(+0x18, 10) is the world's own draw on both sides.
m_pVirtualKeysFlags (+0x3E6, 92 bytes) is not stored by either side.

Not compared here (stubs): CBaldurEngine::CBaldurEngine (0x4277C0) and
CWarp::SetVideoMode.  CKeyInfo::CKeyInfo (0x7B5600) and the CPtrList
constructor 0x7FB239 run for real.
Two stores of the original land on its own stack frame, outside *this, and are
not compared: [esp+0x24] = 0 (0x63810F, the pushed -1 of the SEH record) and
byte [esp+0x28] = 1 (0x63815D, above the return address).  Ours has neither;
they reach no object.
"""
import world

CASE = world.case(0x6380E0, 3171, 'CScreenKeymaps', 'CScreenKeymaps::CScreenKeymaps',
                  real=('CKeyInfo::CKeyInfo',))


def planted():
    """Every member this constructor stores to, drawn with no zero byte."""
    dwords = ('m_bSystemKeyShift', 'm_bSystemKeyCapsLock', 'field_44A', 'm_dwErrorTextId',
              'm_strErrorButtonText[0]', 'm_strErrorButtonText[1]', 'm_strErrorButtonText[2]',
              'm_nNumErrorButtons', 'm_nPage', 'm_nHighlightedKeymapIndex', 'm_nSelectedKeymapIndex')
    out = {'this.' + name: 0x41414141 for name in dwords}
    out['this.m_nConflictKey'] = 0x5A
    out['this.m_nConflictKeyFlag'] = 0x5A
    out['this.m_bFromMainMenu'] = 1
    out['this.m_bSystemKeyCtrl'] = 1
    out['this.m_lPopupStack.count'] = 3    # a list of three nodes: head, tail and count are non-zero
    for i in range(92):                   # both dwords of every key-table entry
        out[f'this.m_pVirtualKeys[{i}].0x0'] = 0x41414141
        out[f'this.m_pVirtualKeys[{i}].0x4'] = 0x41414141
    out['chitin.m_nKeyboardDelay'] = 0x3C
    out['chitin.m_nKeyboardSpeed'] = 0x1E
    return out


SETS = {
    'draw-0': {'seed': 0},
    'draw-1': {'seed': 1},
    'draw-2': {'seed': 2},
    'planted': {'seed': 0, 'set': planted()},
    'planted-2': {'seed': 7, 'set': planted()},
}


def build(side, inp, pe, addrs, ctx):
    return world.build(CASE, side, inp, pe, addrs, ctx)
