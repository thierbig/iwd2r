"""0x4C0A30 CGameEffectList::Marshal(this, BYTE** out, BYTE version, BOOL
equippedOnly), __thiscall ret 0Ch -- version 0, the ITEM_EFFECT list.

Each effect becomes 0x30 bytes.  Without dice the two dice fields carry the
level limits: m_maxLevel (0x4C0B42) and m_minLevel (0x4C0B49).

version!=0 (0x4C0BA7..0x4C0DF2): stride version*0x108 = sizeof
CGameEffectBase.  Per element a FLAT rep movs of 0x42 dwords from
effect+4 (0x4c0dd8; vfptr skip -- CGameEffectBase has no vtable,
CGameEffect.h:2244), dest advances 0x108 per copied element (back edge
0x4c0de2 -> 0x4c0db0, past the one-shot [esp+0x10] reload at 0x4c0dac).
The inlined default-ctor template v1 (5 CResRef ctors 0x78a960,
"EFF V2.0" 0x8a7fcc / "" 0x8c5cf8 assignments 0x78ad40, 100 at +0x24,
-1 source/target/slotNum, 1 at +0xC8, zero m_pad) is built but unused --
ours keeps it as the NOTE:Unused local (src/CGameEffectList.cpp:209).
"""
import struct

import effect_fixture as fx

CASE = fx.case(0x4C0A30, 'CGameEffectList', name='Marshal', sig='QAEIPAPAEEH@Z',
               this_size=0x2C, extra={
                   'new_orig': 0x7FC95B, 'new_ours': ('map', '??_U@YAPAXI@Z'),
               })


def build(side, inp, pe, addrs, ctx):
    from machine import BLK_LO, BLK_PTR, STUB_PAGE, Machine, blk_alloc
    BLK_PTR[0] = BLK_LO
    this, out, ver, only = blk_alloc(0x2C), blk_alloc(4), blk_alloc(4), blk_alloc(4)
    m = Machine(side, pe, addrs[side], 'thiscall', this, 0x2C,
                [('out', out, 4, 'ref'), ('version', ver, 4, 'val'), ('only', only, 4, 'val')])
    m.set_arg('only', 0, struct.pack('<I', inp['only']))
    m.set_arg('version', 1, struct.pack('<I', inp.get('ver', 0)))
    nodes, vts = [], {}
    for dice in (0, 1):
        vts[dice] = m._bump(0x40)
        magic = STUB_PAGE + 0x800 + 0x10 * dice
        m.uc.mem_write(vts[dice] + 0x1C, struct.pack('<I', magic))
        m.add_stub(dict(name='UsesDice', kind='code', addr=magic, conv='thiscall',
                        nargs=0, pop=0, default={'ret': dice}))
    for dice, dur in inp['effects']:
        eff = m._bump(0x190)
        m.uc.mem_write(eff, struct.pack('<I', vts[dice])
                       + b''.join(struct.pack('<I', 0x41 + k + len(nodes)) for k in range(0x5F)))
        m.uc.mem_write(eff + 0x20, struct.pack('<I', dur))
        nodes.append((m._bump(0xC), eff))
    for k, (node, value) in enumerate(nodes):
        nxt = nodes[k + 1][0] if k + 1 < len(nodes) else 0
        m.uc.mem_write(node, struct.pack('<III', nxt, nodes[k - 1][0] if k else 0, value))
    if nodes:
        m.set_this(4, struct.pack('<III', nodes[0][0], nodes[-1][0], len(nodes)))
    m.add_stub(dict(name='new', kind='code', addr=addrs['new_' + side], conv='cdecl',
                    nargs=1, pop=0, action='bump_new'))
    return m


SETS = {
    'set1-plain': dict(effects=[(0, 1)], only=0),
    'set2-dice': dict(effects=[(1, 1)], only=0),
    'set3-mixed': dict(effects=[(0, 1), (1, 9), (0, 9)], only=0),
    'set4-only-9': dict(effects=[(0, 1), (1, 9), (0, 9)], only=1),
    'set5-empty': dict(effects=[], only=0),
    'set6-v1-two': dict(effects=[(0, 1), (1, 9)], only=0, ver=1),
    'set7-v1-only': dict(effects=[(0, 1), (1, 9), (0, 2)], only=1, ver=1),
}
