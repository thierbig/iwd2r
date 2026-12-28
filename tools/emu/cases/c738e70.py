"""0x738E70 CGameSprite::AttackReevaluate, in a made-up world (tools/emu/world.py).

22 sets, found by the search in that module; they reach 196 of the 208
basic blocks of the original (draw-21 drives the m_attackFrame -2 -> -1
reset at 0x739A29; the 12 still-missed blocks are benign: 5 failed-new
arms (0x7391E7/739352/7394A2/739617/739A09), 1 dead add esp,0x10 behind
noreturn UtilAssert 0x780C00 at 0x738F65 + 2 more behind the personalSpace
asserts (0x73990C/73993E) + 1 behind the song-fetch assert (0x739862),
2 provably-dead defensive re-checks of fields the 0x826 entry assert
already proved non-NULL (0x73984C id 0x820, 0x739928 id 0x82D), and the
battle-music match arm 0x7398D2 (bMusic=FALSE) - verified equal by read:
the exe compares the animation resref against "MGEN"/"MKG1"/"MKG2"/"MKG3"
(bytes at 0x8AA828/20/18/10, byte-checked == ours' strcmp literals);
steering it needs a real animation type with one of those resrefs).
"""
import world

CASE = world.case(0x738E70, 3309, 'CGameSprite', 'CGameSprite::AttackReevaluate', clean=True)

SETS = {
    'draw-0': {'seed': 2, 'set': {
        'GetTargetShareAIType#0.ret.m_animation.m_animation': None,
        'this.m_actionCount': 0,
        'GetCharacterPortraitNum#0.ret': 4294967295,
    }},
    'draw-1': {'seed': 10, 'set': {'GetTargetShareAIType#0.ret.m_derivedStats.m_generalState': 18817}},
    'draw-2': {'seed': 35, 'set': {
        'GetAbility#0.ret.0x24': 3,
        'GetUsageCount#0.ret': 0,
        'GetAbility#0.ret.0x20': 65536,
    }},
    'draw-3': {'seed': 35, 'set': {'GetAbility#0.ret': 0}},
    'draw-4': {'seed': 35, 'set': {'GetAbility#0.ret.0x0': 4}},
    'draw-5': {'seed': 35, 'set': {'GetAbility#0.ret.0x24': 3, 'this.m_attackFrame': 0}},
    'draw-6': {'seed': 2, 'set': {'PlaySong#0.ret': 1, 'GetAbility#0.ret.0x0': 2}},
    'draw-7': {'seed': 18},
    'draw-8': {'seed': 9, 'set': {'GetTargetShareAIType#1.ret': 0}},
    'draw-9': {'seed': 2, 'set': {'CheckLOS#0.ret': 1, 'this.m_equipment.m_items[1]': 0}},
    'draw-10': {'seed': 2, 'set': {'GetAbility#0.ret.0x0': 2, 'GetLauncher#0.ret': 0}},
    'draw-11': {'seed': 2, 'set': {
        'GetTargetShareAIType#0.ret.m_animation.m_animation': None,
        'this.m_actionCount': 0,
    }},
    'draw-12': {'seed': 19},
    'draw-13': {'seed': 3},
    'draw-14': {'seed': 10},
    'draw-15': {'seed': 1, 'set': {'GetTargetShareAIType#0.ret.m_animation.m_animation': 0}},
    'draw-16': {'seed': 2, 'set': {'MoveToObject#0.ret': 4294967295}},
    'draw-17': {'seed': 35, 'set': {'CGameSprite->GetPos#2.ret': 2, 'this.m_animation.m_animation': 0}},
    'draw-18': {'seed': 35, 'set': {
        'GetAbility#0.ret.0x24': 3,
        'this.m_attackFrame': 0,
        'this.m_curAction.m_actionID': 105,
    }},
    'draw-19': {'seed': 35},
    'draw-20': {'seed': 35, 'set': {'CGameSprite->GetPos#2.ret': 1}},
    'draw-21': {'seed': 35, 'set': {
        'GetAbility#0.ret.0x24': 3,
        'this.m_attackFrame': 65534,
        'this.m_curAction.m_actionID': 105,
    }},
}


def build(side, inp, pe, addrs, ctx):
    return world.build(CASE, side, inp, pe, addrs, ctx)
