"""0x667EC0 CScreenSpellbook::CScreenSpellbook, in a made-up world (tools/emu/world.py).

7 sets: seeds 0-2 found by the search in that module, seeds 3 and 14 and the
two 'planted' sets added by reading.  Every set reaches 114 of the 114 basic
blocks of the original.

What is compared: the call list (CBaldurEngine::CBaldurEngine, 92 member-init
and 92 table CKeyInfo::CKeyInfo calls with their key / delay / rate arguments,
CVidCell::CVidCell, three CVidFont::CVidFont, CWarp::SetVideoMode(0)) and the
cells of *this that differ from the garbage the seed drew.

Read again (task 260): a store of 0 into a cell the seed drew as 0 is not in
the 'changed' list.  Seeds 0-2 never saw 5 scalar stores, 5 loop stores and
6 key-table cells; seeds 3 and 14 draw all of those non-zero.  The upper three
bytes of m_nNumKnownSpells, m_nTopKnownSpell, m_bFlash, m_bFlashMemorize,
m_bFlashUnmemorize and m_bMultiPlayerViewable no seed 0-32 draws non-zero,
and most of the 24 CResRef rounds and 410 of the 736 key-table bytes stay 0.
'planted' pins every member the constructor stores to, every byte non-zero,
so all 14 dword stores (0x668B48
.. 0x668BA3), the 2 BYTE stores (0x668B4E, 0x668B91), the 72 loop stores
(0x668BCE, 0x668BD7, 0x668BDA) and the 7 + 1 at the end (0x668BE9, 0x668BFC)
are compared whole, and so are the 92 + 92 key-table entries (0x667F02 in the
member-init loop, the two dword copies after every table call, last at
0x668B39 / 0x668B42): with every byte drawn non-zero, an entry stored to the
wrong index would stay non-zero on one side.  'planted-2' is the same over
another draw.

Not compared here (stubs): the bodies of CKeyInfo::CKeyInfo -- the 92 table
entries end as 0 on both sides, only their arguments are --, the base
constructor, SetVideoMode, CVidCell and CVidFont.  The CResRef constructors and
operator= of the 24 rounds (0x668BC1, 0x668BCE) and the CPtrList constructor
0x7FB239 at +0x542 run for real.
"""
import world

CASE = world.case(0x667EC0, 3411, 'CScreenSpellbook', 'CScreenSpellbook::CScreenSpellbook')


def planted():
    """Every member this constructor stores to, drawn with no zero byte."""
    dwords = ('m_pFlashCurrentSpell', 'm_pFlashMemorizeSourceSpell', 'm_pFlashMemorizeDestSpell',
              'm_nSpellLevel', 'm_nNumKnownSpells', 'm_nTopKnownSpell', 'm_bFlash', 'm_bFlashMemorize',
              'm_bFlashUnmemorize', 'm_nErrorState', 'm_nNumErrorButtons', 'm_bMultiPlayerViewable',
              'field_582', 'field_1488', 'field_1670')
    out = {'this.' + name: 0x41414141 for name in dwords}
    out['this.m_nClassIndex'] = 0x5A
    out['this.m_bCtrlKeyDown'] = 1
    for i in range(24):
        out[f'this.field_148C[{i}]'] = b'SPL%05d' % i
        out[f'this.field_154C[{i}]'] = 0x41414141
        out[f'this.field_15AC[{i}]'] = 0x41414141
    for i in range(7):
        out[f'this.field_1654[{i}]'] = 0x41414141
    for i in range(92):                  # both dwords of every key-table entry
        out[f'this.m_pVirtualKeys[{i}].0x0'] = 0x41414141
        out[f'this.m_pVirtualKeys[{i}].0x4'] = 0x41414141
    return out


SETS = {
    'draw-0': {'seed': 0},
    'draw-1': {'seed': 1},
    'draw-2': {'seed': 2},
    'draw-3': {'seed': 3},
    'draw-14': {'seed': 14},
    'planted': {'seed': 0, 'set': planted()},
    'planted-2': {'seed': 14, 'set': planted()},
}


def build(side, inp, pe, addrs, ctx):
    return world.build(CASE, side, inp, pe, addrs, ctx)
