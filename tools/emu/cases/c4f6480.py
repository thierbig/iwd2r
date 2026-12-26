"""0x4F6480 CMessageStopActions::ctor(caller, target, pSprite).

Field-store ctor with a guarded sprite body (exe 0x4F6480, SEH frame):
vtable 0x847B9C, caller -> +8, target -> +4, then if pSprite != 0:
CGameSprite::DropPath 0x6FF2F0, CGameSprite::DropSearchRequest 0x6FF320,
two virtual calls through the sprite's vtable (slot +0x6C with 0, slot
+0x90 with &DAT_008c6118), CGameSprite::SetIdleSequence 0x707170, and
-1/-1 stores into sprite+0x5694/+0x5698 (m_targetPoint.x/y,
src/CGameSprite.h:1137).  Ours (src/CMessage.cpp:21764) is the same
body: DropPath(), DropSearchRequest(), ClearActions(FALSE),
SetCurrAction(CAIAction::NULL_ACTION), SetIdleSequence(),
m_targetPoint.x/y = -1.  The class adds no members beyond the CMessage
base (src/CMessage.h:1666), so the object is 0xC bytes.

The two vtable slots are identity-mapped on both sides -- slot +0x6C is
CGameAIBase::ClearActions(BOOL) (src/CGameAIBase.h:62) and slot +0x90 is
CGameSprite::SetCurrAction(const CAIAction&) (src/CGameSprite.h:528) --
so the case stubs both sides' targets under the same names and plants
each side's fixture vtable with its own resolved addresses.  The exe
side's slot targets are squat addresses INSIDE the already-stubbed
DropPath (0x6FF2F8) and DropSearchRequest (0x6FF328) bodies: EIP never
reaches them naturally because the function entries are stubbed, and
the stub stream is compared by name, so the squat placeholders match
ours' real ClearActions/SetCurrAction stubs.  The three direct callees
(DropPath / DropSearchRequest / SetIdleSequence) are stubbed at both
sides' real addresses.

Fixtures: the sprite block is a registered 0x56A8-byte 'ref' arg so the
-1/-1 m_targetPoint writes are replayed into final_state and compared;
its vptr at +0 is planted with the fixture vtable address (identical
fixture address both sides).  The vtable block itself is NOT a
registered arg -- its per-side slot values stay out of the comparison
regions (machine.final_state replays only this/arg:/heap), while the
emulated vtable dispatch reads it fine.  SetCurrAction's CAIAction&
argument is masked to 0 in arg_masks: exe pushes &DAT_008c6118 (its
NULL_ACTION static) and ours pushes its own -- representation-only
addresses for the same semantic object, so only the call itself is
compared.  ClearActions' BOOL is compared at full width (both sides
push 0).

For the NULL-sprite set the 'ref' arg is swapped for a 4-byte 'val'
cell set_arg'd to 0 (the c4f63b0 NULL-override precedent): the guarded
body is skipped and only the base stores run.

Returns 'ptr' (both hand back `this`), vptr_norm on.  Arg order is the
declaration order (src/CMessage.h:1668): (caller, target, pSprite).
"""

import struct

CASE = {
    'name': 'CMessageStopActions::CMessageStopActions',
    'short': 'CMsgStopActions::ctor',
    'exe': 0x4F6480,
    'ours': 'CMessageStopActions::CMessageStopActions',
    'convention': 'thiscall',
    'this_class': 'CMessageStopActions',
    'this_size': 0xC,
    'members': ('m_targetId', 'm_sourceId'),
    'field_mapped': True,
    'vptr_norm': True,
    'returns': 'ptr',
    'extra': {
        'dp': 0x6FF2F0,    # exe CGameSprite::DropPath (direct call)
        'dp_ours': ('map', '?DropPath@CGameSprite@@QAEXXZ'),
        'dsr': 0x6FF320,   # exe CGameSprite::DropSearchRequest (direct)
        'dsr_ours': ('map', '?DropSearchRequest@CGameSprite@@QAEXXZ'),
        'sis': 0x707170,   # exe CGameSprite::SetIdleSequence (direct)
        'sis_ours': ('map', '?SetIdleSequence@CGameSprite@@QAEXXZ'),
        'ca': 0x6FF2F8,    # squat inside stubbed DropPath: exe's vt+0x6C
        'ca_ours': ('map', '?ClearActions@CGameAIBase@@UAEXH@Z'),
        'sca': 0x6FF328,   # squat inside stubbed DropSearchRequest: vt+0x90
        'sca_ours': ('map', '?SetCurrAction@CGameSprite@@UAEXABVCAIAction@@@Z'),
    },
}


def build(side, inp, pe, addrs, ctx):
    from machine import BLK_LO, BLK_PTR, Machine, blk_alloc
    a = lambda n: addrs[n if side == 'orig' else n + '_ours']
    BLK_PTR[0] = BLK_LO
    this = blk_alloc(0xC)
    caller = blk_alloc(4)
    target = blk_alloc(4)
    sprite = blk_alloc(0x56A8)     # reaches m_targetPoint at +0x5694
    vt = blk_alloc(0x100)
    if inp['sprite']:
        args = [('pSprite', sprite, 0x56A8, 'ref')]
        # 'ref' pushes the block address itself; no set_arg needed
    else:
        cell = blk_alloc(4)
        args = [('pSprite', cell, 4, 'val')]
    args = [('caller', caller, 4, 'val'), ('target', target, 4, 'val')] + args
    m = Machine(side, pe, addrs[side], 'thiscall', this, 0xC, args)
    m.set_arg('caller', 0, struct.pack('<i', inp['caller']))
    m.set_arg('target', 0, struct.pack('<i', inp['target']))
    if not inp['sprite']:
        m.set_arg('pSprite', 0, struct.pack('<I', 0))

    # the sprite's vptr -> fixture vtable; slot values are per-side
    m.uc.mem_write(sprite, struct.pack('<I', vt))
    m.uc.mem_write(vt + 0x6C, struct.pack('<I', a('ca')))
    m.uc.mem_write(vt + 0x90, struct.pack('<I', a('sca')))

    m.add_stub({'name': 'CGameSprite::DropPath()', 'kind': 'code',
                'addr': a('dp'), 'conv': 'thiscall', 'nargs': 0, 'pop': 0,
                'arg_masks': [0], 'default': {'ret': 0}})
    m.add_stub({'name': 'CGameSprite::DropSearchRequest()', 'kind': 'code',
                'addr': a('dsr'), 'conv': 'thiscall', 'nargs': 0, 'pop': 0,
                'arg_masks': [0], 'default': {'ret': 0}})
    m.add_stub({'name': 'CGameSprite::SetIdleSequence()', 'kind': 'code',
                'addr': a('sis'), 'conv': 'thiscall', 'nargs': 0, 'pop': 0,
                'arg_masks': [0], 'default': {'ret': 0}})
    m.add_stub({'name': 'CGameSprite::ClearActions(BOOL)', 'kind': 'code',
                'addr': a('ca'), 'conv': 'thiscall', 'nargs': 1, 'pop': 4,
                'arg_masks': [0, 0xFFFFFFFF], 'default': {'ret': 0}})
    m.add_stub({'name': 'CGameSprite::SetCurrAction(const CAIAction&)',
                'kind': 'code', 'addr': a('sca'), 'conv': 'thiscall',
                'nargs': 1, 'pop': 4, 'arg_masks': [0, 0],
                'default': {'ret': 0}})
    return m


SETS = {
    # sprite present: full body (two direct calls, two virtual calls,
    # SetIdleSequence, m_targetPoint -1/-1)
    'set1-sprite': dict(caller=0x222, target=0x333, sprite=1),
    # NULL sprite: guarded body skipped, base stores only
    'set2-null-sprite': dict(caller=0x444, target=0x555, sprite=0),
    # extremes with sprite present
    'set3-extremes': dict(caller=-2147483648, target=2147483647, sprite=1),
}
