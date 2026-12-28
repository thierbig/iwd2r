"""0x627C20 CScreenInventory::ResetHistoryPanel, in a made-up world (tools/emu/world.py).

11 sets: draw-0 to draw-5 found by the search in that module, the other
five written by hand next to the original (task 258). Together they
reach 42 of the 44 basic blocks of the original.

The hand-written sets:
- item-null: MapButtonIdToItemInfo writes NULL into pItem: 0x627CF2
  jumps straight to ReleaseDeny (0x627EDD), no identify, no text.
- deny-timeout: GetDeny answers TIMEOUT (1): 0x627CBF jumps to the
  return, ReleaseDeny is not called.
- deny-loop: GetDeny answers SHARED (4), DENIED (5), SUCCESS (0): both
  loop-back edges of the do/while (0x627CAF, 0x627CB7).
- text-null: GetControl(5) answers NULL: UTIL_ASSERT(pText != NULL)
  fires on both sides (0x627E54, line 2428).
- skill-negative: Knowledge Arcana -1, Int modifier 5, lore 0: the
  signed compare at 0x627D79 takes the failure arm and FeedBack gets
  max(-1 - 5, 0) = 0, 5, 0, 39263.

The original was read start to end next to ours: inlined
GetCharacterId (WORD m_nSelectedCharacter +0x28 against [pGame+0x3846],
signed, table +0x382E, else a static at ds:0x851878), the GetDeny loop
with INFINITE, MapButtonIdToItemInfo 0x631130 (+0x48C button id and
five more arguments), m_nINT at +0x976 and the two skill bytes at
+0xA64 (alchemy, item types 9 and 71) and +0xA6C (Knowledge Arcana),
nIntMod = 0 when the skill is 0, strrefs 39264/39263 and 39261/39262,
WORD GetLoreValue (and eax,0xFFFF) compared signed at 0x627D79,
FeedBack 0x7349A0 (FEEDBACK_ROLL, max(nSkill - nIntMod, 0), nIntMod,
lore, strref, 0, 0), m_flags |= 1 at +0x20, UpdateButtons 0x58A340,
operator new(0xE2), CMessageSpriteEquipment 0x50B510 (sprite, id, id),
AddMessage 0x4F7500 (message, FALSE), separator " " at +0xAB0,
GetFrameSize(64, 0, size, FALSE), GetFontHeight(FALSE),
(height + size.cy - 1) / height into +0xAB4, ReleaseDeny: the same, no
source change.

Not reached: 0x627DFB (operator new answers NULL: AddMessage(NULL,
FALSE), the exe's new returns NULL, ours throws) and 0x627E69 (the
dead add esp behind the noreturn assert).
"""
import world

CASE = world.case(0x627C20, 755, 'CScreenInventory', 'CScreenInventory::ResetHistoryPanel')

SETS = {
    'draw-0': {'seed': 1},
    'draw-1': {'seed': 0},
    'draw-2': {'seed': 281},
    'draw-3': {'seed': 267},
    'draw-4': {'seed': 5},
    'draw-5': {'seed': 7},
    'item-null': {'seed': 1, 'set': {
        'MapButtonIdToItemInfo#0.out1': 0,
    }},
    'deny-timeout': {'seed': 1, 'set': {
        'GetDeny#0.ret': 1,
    }},
    'deny-loop': {'seed': 1, 'set': {
        'GetDeny#0.ret': 4,
        'GetDeny#1.ret': 5,
        'GetDeny#2.ret': 0,
    }},
    'text-null': {'seed': 1, 'set': {
        'arg0.GetControl(0x5)': 0,
    }},
    'skill-negative': {'seed': 1, 'set': {
        'GetDeny#0.out2.m_derivedStats.m_nSkills[8]': -1,
        'GetLoreValue#0.ret': 0,
        'GetAbilityScoreModifier#0.ret': 5,
    }},
}


def build(side, inp, pe, addrs, ctx):
    return world.build(CASE, side, inp, pe, addrs, ctx)
