"""0x48C310 CGameEffect::CGameEffect(ITEM_EFFECT*, const CPoint&, LONG,
CPoint, BOOL) -- the ITEM_EFFECT decode constructor.

Evidence (docs/evidence/48C310.md) + listing: SEH frame (push -1 / handler
0x80E88E / fs:[0]); esi = this+4 (the CGameEffectBase body starts one dword
past the vptr), ebx = this; five CResRef constructors 0x78A960 at
esi+0/+0x28/+0x68/+0x70/+0x8C; rep stosd 0x42 dwords zeroing the base body;
CResRef::operator= 0x78AD40 (thiscall with a hidden by-value-return slot
pushed last, callee pops 8) writing "EFF V2.0" (0x8A7FCC) into m_version and
the empty-CResRef global 0x8C5CF8 (verified 8 zero bytes in .data) into
m_res/m_res2/m_res3/m_sourceRes; the base defaults in listing order
(effectID..duration zero, probabilityUpper 0x64 / Lower 0, m_source and
m_target = (-1,-1) pairs, sourceType/sourceFlags/projectileType 0, slotNum
-1, casterLevel/spellPenetrationBonus 0, secondaryType 1, rep stosd 0xF
dwords over m_pad); CSound::CSound 0x7A8BB0 at this+0x124; vtable 0x848848
at this+0.  The decode (esi now = the ITEM_EFFECT* arg): effectID word
[esi+0] -> +0xC, targetType byte +2 -> +0x10, spellLevel byte +3 -> +0x14,
effectAmount dword +4 -> +0x18, dwFlags dword +8 -> +0x1C, durationType
byte +0xD bits 0x1/0x2 OR'ed into m_flags at +0x58, m_durationType =
(word [esi+0xC]) & 0xFFFFFCFF, m_duration dword [esi+0xE] -> +0x24,
probability bytes +0x12/+0x13 -> word +0x28/word +0x2A, m_res =
CResRef::operator= 0x78AC50 from &eff->res (+0x14, the BYTE[8] overload
with the same hidden return slot -- it MakeUppers), the usesDice branch
(cmp [esp+0x48], ebp / jne): usesDice==0 moves diceSize [esi+0x20] ->
m_minLevel +0x50 and numDice [esi+0x1C] -> m_maxLevel +0x54, else numDice
-> m_numDice +0x34 and diceSize -> m_diceSize +0x38; savingThrow/saveMod/
special dwords +0x24/+0x28/+0x2C -> +0x3C/+0x40/+0x44; param_2 dereferenced
for m_source (+0x7C/+0x80), param_3 -> m_sourceID +0x10C, params 4/5 (the
by-value CPoint target, two stack dwords) -> m_target +0x84/+0x88; tail
zeroes m_done/m_compareIdOnly/m_compareIdAndFlagsOnly/m_forceRepass/
field_188, field_118 = m_duration, m_secondaryType = 1; eax = this;
ret 0x18.

Ours is ??0CGameEffect@@QAE@PAUItem_effect_st@@ABVCPoint@@HV2@H@Z
(src/CGameEffect.cpp, port verified line-for-line against that listing:
same decode, same &~0x300 durationType mask, same dice/level swap, same
tail).  Object layout: identical on both sides -- the exe object is the
CGameEffectBase header comments shifted +4 for the vptr and ours' PDB
offsets are that same map (m_version 0x4 ... field_188 0x188, sizeof
0x18C), so 'field_mapped' is False and 'this_size' is 0x18C with no
translation at all; every compared write is at the same offset by name.

Stubs: exactly one, ours-only inline_ok -- the CRT memset import.  The exe
zero-fills inline (rep stosd / plain stores); ours' compiled
CGameEffectBase/CResRef ctors call memset through the VCRUNTIME140 import
thunk 0xBC5FE9 (map `0001:007c4fe9 _memset`), whose IAT slot is unresolved
in the emulator and jumps into padding -- so the slot is stubbed with the
'fill' action (real byte fill, writes recorded; c44be10 memcpy precedent).
Everything else runs natively and identically on both sides (five CResRef
ctors, the operator= overloads 0x78AD40/0x78AC50, CSound's ctor 0x7A8BB0
on the exe; CResRef::CResRef 0x6EE760 / CResRef::operator=(char const*)
0x6EE860 / CSound / security-check on ours via incremental-link thunks)
and un-stubbed native calls are invisible to the calls comparison, so the
verdict is a pure state verdict over 'this'.  'vptr_norm' True is exactly
right: the only image-range values stored are the vtable at +0 (exe
0x848848) and the CSound/CObject vptr at +0x124 on both sides; every other
stored value is game data (-1, 0x64, string bytes, effect fields) --
EXCEPT m_dwFlags, which is plain data the zap must compare by value: the
zap zeroes every 'this' store whose value lands inside the side's own
image span, and ours' rebuild image is bigger (ends 0x109C000 vs the
exe's 0xA21000), so set4's m_dwFlags = 0xABCDEF falls inside ours' span
while missing the exe's, and the heuristic would eat it and fake a DIFF
(this+0x1C reads 0 on ours, 0xABCDEF on orig, in a run where the live
emulator memory holds 0xABCDEF on both sides).  'vptr_keep_members'
exempts the member; the stores still compare by value on both sides
(0x52CCE0 m_strikeRange/m_preCheckRange precedent), and the two real
image pointers stay normalized.

Six sets cover both usesDice arms (0 and 7), each durationType flag bit
alone (0x105 / 0x206), both together (0x303), the operator=(BYTE*)
MakeUpper path (b'abCDEf01' -> 'ABCDEF01'), 32-bit extremes and negatives,
and the all-zero ITEM_EFFECT with (0,0) points overwriting the (-1,-1)
base defaults.
"""

import struct


def item_effect(*, effectID=0, targetType=0, spellLevel=0, effectAmount=0,
                dwFlags=0, durationType=0, duration=0, probUpper=0,
                probLower=0, res=b'\0' * 8, numDice=0, diceSize=0,
                savingThrow=0, saveMod=0, special=0):
    b = bytearray(0x30)
    struct.pack_into('<H', b, 0x00, effectID)
    b[0x02] = targetType
    b[0x03] = spellLevel
    struct.pack_into('<i', b, 0x04, effectAmount)
    struct.pack_into('<I', b, 0x08, dwFlags)
    struct.pack_into('<H', b, 0x0C, durationType)
    struct.pack_into('<I', b, 0x0E, duration)
    b[0x12] = probUpper
    b[0x13] = probLower
    b[0x14:0x1C] = res.ljust(8, b'\0')[:8]
    struct.pack_into('<I', b, 0x1C, numDice)
    struct.pack_into('<I', b, 0x20, diceSize)
    struct.pack_into('<I', b, 0x24, savingThrow)
    struct.pack_into('<i', b, 0x28, saveMod)
    struct.pack_into('<I', b, 0x2C, special)
    return bytes(b)


CASE = {
    'name': 'CGameEffect::CGameEffect',
    'short': 'CGameEffect::ctor',
    'exe': 0x48C310,
    'ours': '??0CGameEffect@@QAE@PAUItem_effect_st@@ABVCPoint@@HV2@H@Z',
    'convention': 'thiscall',
    'this_class': 'CGameEffect',
    'this_size': 0x18C,          # identical layout both sides (vptr +0)
    'members': (),
    'field_mapped': False,
    'vptr_norm': True,           # vtable +0 and CSound CObject vptr +0x124
    'vptr_keep_members': ['m_dwFlags'],
    'extra': {'memset_ours': ('import', 'memset')},
    'returns': 'ptr',
}


def build(side, inp, pe, addrs, ctx):
    from machine import BLK_LO, BLK_PTR, Machine, blk_alloc
    BLK_PTR[0] = BLK_LO
    this = blk_alloc(CASE['this_size'])
    eff = blk_alloc(0x30)        # ITEM_EFFECT (Item_effect_st)
    src = blk_alloc(8)           # const CPoint& source
    sid = blk_alloc(4)           # LONG sourceID (val)
    tx = blk_alloc(4)            # CPoint target .x (val)
    ty = blk_alloc(4)            # CPoint target .y (val)
    dice = blk_alloc(4)          # BOOL usesDice (val)
    m = Machine(side, pe, addrs[side], 'thiscall', this, CASE['this_size'], [
        ('eff', eff, 0x30, 'ref'),
        ('src', src, 8, 'ref'),
        ('sourceID', sid, 4, 'val'),
        ('targetX', tx, 4, 'val'),
        ('targetY', ty, 4, 'val'),
        ('usesDice', dice, 4, 'val')])
    m.set_arg('eff', 0, inp['eff'])
    m.set_arg('src', 0, struct.pack('<ii', inp['sourceX'], inp['sourceY']))
    m.set_arg('sourceID', 0, struct.pack('<i', inp['sourceID']))
    m.set_arg('targetX', 0, struct.pack('<i', inp['targetX']))
    m.set_arg('targetY', 0, struct.pack('<i', inp['targetY']))
    m.set_arg('usesDice', 0, struct.pack('<i', inp['usesDice']))
    # ours-only: the compiled CGameEffectBase/CResRef ctors zero-fill via
    # the CRT memset import (thunk 0xBC5FE9 -> jmp *[IAT]); the vanilla exe
    # inlines the same zero-fills as rep stosd / plain stores, so the stub
    # is inline_ok one-sided.  The 'fill' action performs the real byte
    # fill and records it -- no state is hidden.
    if side == 'ours':
        m.add_stub({'name': 'memset', 'kind': 'iat',
                    'addr': addrs['memset_ours'], 'conv': 'cdecl',
                    'nargs': 3, 'pop': 0, 'action': 'fill',
                    'inline_ok': True})
    return m


SETS = {
    'set1-plain-usesdice0': {
        'eff': item_effect(effectID=13, targetType=1, spellLevel=5,
                           effectAmount=100, dwFlags=0x4100, durationType=5,
                           duration=1200, probUpper=50, probLower=25,
                           res=b'AR1000', numDice=2, diceSize=6,
                           savingThrow=0x21, saveMod=2, special=7),
        'sourceX': 567, 'sourceY': 890, 'sourceID': 1234,
        'targetX': -3, 'targetY': -4, 'usesDice': 0,
    },
    'set2-usesdice-both-flagbits': {
        'eff': item_effect(effectID=0x99, targetType=9, spellLevel=17,
                           effectAmount=-25, dwFlags=0x20, durationType=0x303,
                           duration=600, probUpper=40, probLower=10,
                           res=b'abCDEf01', numDice=2, diceSize=6,
                           savingThrow=0x4A, saveMod=-1, special=0x8000),
        'sourceX': 100, 'sourceY': 200, 'sourceID': -5,
        'targetX': 7, 'targetY': -9, 'usesDice': 7,
    },
    'set3-flagbit1': {
        'eff': item_effect(effectID=146, targetType=2, spellLevel=1,
                           effectAmount=1, dwFlags=1, durationType=0x105,
                           duration=0, probUpper=100, probLower=0,
                           res=b'MISC07', numDice=1, diceSize=8,
                           savingThrow=0x10, saveMod=5, special=1),
        'sourceX': -1, 'sourceY': -2, 'sourceID': 0x7FFFFFFF,
        'targetX': 0, 'targetY': 1, 'usesDice': 1,
    },
    'set4-flagbit2-swapped-dice': {
        'eff': item_effect(effectID=202, targetType=4, spellLevel=20,
                           effectAmount=0x7FFFFFFF, dwFlags=0xABCDEF,
                           durationType=0x206, duration=34567,
                           probUpper=1, probLower=254,
                           res=b'SPWI105', numDice=3, diceSize=4,
                           savingThrow=0x81, saveMod=-100, special=0xFFFF0000),
        'sourceX': 4096, 'sourceY': -4096, 'sourceID': -2147483648,
        'targetX': 65535, 'targetY': 4095, 'usesDice': 0,
    },
    'set5-extremes': {
        'eff': item_effect(effectID=0xFFFF, targetType=0xFF, spellLevel=0xFF,
                           effectAmount=-2147483648, dwFlags=0xFFFFFFFF,
                           durationType=0x0000, duration=0x7FFFFFFF,
                           probUpper=0xFF, probLower=0xFF,
                           res=b'\xFF' * 8, numDice=0xFFFFFFFF,
                           diceSize=0xFFFFFFFF, savingThrow=0xFFFFFFFF,
                           saveMod=-128, special=0xFFFFFFFF),
        'sourceX': 0x7FFFFFFF, 'sourceY': -2147483648, 'sourceID': -1,
        'targetX': 0x7FFFFFFF, 'targetY': -2147483648, 'usesDice': 1,
    },
    'set6-all-zero': {
        'eff': item_effect(),
        'sourceX': 0, 'sourceY': 0, 'sourceID': 0,
        'targetX': 0, 'targetY': 0, 'usesDice': 0,
    },
}
