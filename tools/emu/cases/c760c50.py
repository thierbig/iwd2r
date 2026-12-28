"""0x760C50 CGameSprite::RunAwayFromNoLeaveArea, in a made-up world (tools/emu/world.py).

22 sets, found by the search in that module; they reach 145 of the 162
basic blocks of the original. Missed, all classified:
760d0c/760d54 failed-new arms of the two duration-path messages (the new
stub never returns NULL); 760eea/760f1c/760fde/761057/76113e/7611b9 the six
idiv-by-constant-200 divide-by-zero guard arms (dead: 200 != 0);
760ef6/760f28/761032/761063/761193/7611c5 fallthrough joins after
rand/idiv, entered mid-TB from covered predecessors (TB-start hook
artifact); 761087 the rand()%2 sign-correction arm (dead in BOTH binaries:
rand() >= 0, so and 0x80000001 is never negative); 761318/76134e dead
add-esp tails behind the noreturn UtilAssert 0x780c00 calls.
"""
import world

CASE = world.case(0x760C50, 2076, 'CGameSprite', 'CGameSprite::RunAwayFromNoLeaveArea', real=('CGameObject::GetPos', 'CGameObject::GetAIType'), clean=True, range={'\\.nArea[XY]$': (0, 5, 320, 640, 1200, 5120), '\\.m_nCharacters$': (0, 1, 2, 3, 4, 5, 6), 'CheckLOS#\\d+\\.ret$': (0, 0, 0, 0, 0, 0, 0, 0, 0, 0, 0, 0, 0, 0, 0, 0, 0, 0, 0, 0, 0, 0, 0, 0, 0, 0, 0, 0, 0, 0, 0, 0, 0, 0, 0, 0, 0, 0, 0, 0, 0, 0, 0, 0, 0, 0, 0, 0, 0, 0, 0, 0, 0, 0, 0, 0, 0, 0, 0, 0, 0, 0, 0, 0, 0, 0, 0, 0, 0, 0, 0, 0, 0, 0, 0, 0, 0, 0, 0, 0, 0, 0, 0, 0, 0, 0, 0, 0, 0, 0, 1)})

SETS = {
    'draw-0': {'seed': 930, 'set': {
        'arg0.m_pArea': '&this.m_pArea:CGameArea',
        'this.m_pPath': 0,
        'this.m_currentSearchRequest': 0,
        'this.m_pos.0': 4294967139,
        'arg0.m_pos.0': 4294967139,
        'this.m_pos.4': 4294967288,
    }, 'fix': {}},
    'draw-1': {'seed': 0, 'set': {'arg0.m_pArea': '&this.m_pArea:CGameArea'}, 'fix': {}},
    'draw-2': {'seed': 1, 'set': {'arg0.m_pArea': '&this.m_pArea:CGameArea'}, 'fix': {}},
    'draw-3': {'seed': 675, 'set': {
        'arg0.m_pArea': '&this.m_pArea:CGameArea',
        'this.m_pPath': 0,
        'this.m_currentSearchRequest': 0,
        'this.m_pos.0': 5103,
    }, 'fix': {}},
    'draw-4': {'seed': 741, 'set': {
        'arg0.m_pArea': '&this.m_pArea:CGameArea',
        'this.m_pPath': 0,
        'this.m_currentSearchRequest': 0,
        'this.m_pos.0': 0,
        'arg0.m_pos.0': 4294967139,
        'this.m_curAction.m_specificID': 0,
    }, 'fix': {}},
    'draw-5': {'seed': 14, 'set': {
        'arg0.m_pArea': '&this.m_pArea:CGameArea',
        'GetAbility#0.ret.0x24': 3,
        'GetUsageCount#0.ret': 0,
    }, 'fix': {}},
    'draw-6': {'seed': 930, 'set': {
        'arg0.m_pArea': '&this.m_pArea:CGameArea',
        'this.m_pPath': 0,
        'this.m_currentSearchRequest': 0,
        'this.m_pos.0': 4294967139,
    }, 'fix': {}},
    'draw-7': {'seed': 8, 'set': {'arg0.m_pArea': '&this.m_pArea:CGameArea'}, 'fix': {}},
    'draw-8': {'seed': 45, 'set': {'this.m_pArea': 0, 'arg0.m_pArea': '&this.m_pArea:CGameArea'}, 'fix': {}},
    'draw-9': {'seed': 20, 'set': {
        'arg0.m_pArea': '&this.m_pArea:CGameArea',
        'this.m_pPath': 0,
        'this.m_currentSearchRequest': 0,
        'this.m_pos.0': 320,
        'this.m_pos.4': 5108,
    }, 'fix': {}},
    'draw-10': {'seed': 17, 'set': {'arg0.m_pArea': '&this.m_pArea:CGameArea'}, 'fix': {}},
    'draw-11': {'seed': 0, 'set': {
        'arg0.m_pArea': '&this.m_pArea:CGameArea',
        'this.m_attackFrame': 4294967294,
    }, 'fix': {}},
    'draw-12': {'seed': 24, 'set': {
        'arg0.m_pArea': '&this.m_pArea:CGameArea',
        'this.m_animation.m_animation': 0,
    }, 'fix': {}},
    'draw-13': {'seed': 24, 'set': {
        'arg0.m_pArea': '&this.m_pArea:CGameArea',
        'arg0.m_animation.m_animation': 0,
    }, 'fix': {}},
    'draw-14': {'seed': 0, 'set': {
        'arg0.m_pArea': '&this.m_pArea:CGameArea',
        'GetAbility#0.ret.0x0': 4294967044,
    }, 'fix': {}},
    'draw-15': {'seed': 675, 'set': {
        'arg0.m_pArea': '&this.m_pArea:CGameArea',
        'this.m_pPath': 0,
        'this.m_currentSearchRequest': 0,
        'this.m_pos.0': 0,
        'this.m_pos.4': 626,
        'arg0.m_pos.4': 5108,
    }, 'fix': {}},
    'draw-16': {'seed': 930, 'set': {
        'arg0.m_pArea': '&this.m_pArea:CGameArea',
        'this.m_pPath': 0,
        'this.m_currentSearchRequest': 0,
        'this.m_pos.0': 4294967139,
        'arg0.m_pos.0': 4294967139,
        'this.m_equipment.m_items[0]': 0,
    }, 'fix': {}},
    'draw-17': {'seed': 930, 'set': {
        'arg0.m_pArea': '&this.m_pArea:CGameArea',
        'this.m_pPath': 0,
        'this.m_currentSearchRequest': 0,
        'this.m_pos.0': 4294967139,
        'arg0.m_pos.0': 4294967139,
        'this.m_pos.4': 4294967100,
    }, 'fix': {}},
    'draw-18': {'seed': 930, 'set': {
        'arg0.m_pArea': '&this.m_pArea:CGameArea',
        'this.m_pPath': 0,
        'this.m_currentSearchRequest': 0,
        'this.m_pos.0': 4294967139,
        'arg0.m_pos.0': 4294967139,
        'this.m_pos.4': 4096,
    }, 'fix': {}},
    'draw-19': {'seed': 930, 'set': {
        'arg0.m_pArea': '&this.m_pArea:CGameArea',
        'this.m_pPath': 0,
        'this.m_currentSearchRequest': 0,
        'this.m_pos.0': 4294967139,
        'arg0.m_pos.0': 4294967139,
    }, 'fix': {'chitin.m_pObjectGame': 'CInfGame*'}},
    'draw-20': {'seed': 675, 'set': {
        'arg0.m_pArea': '&this.m_pArea:CGameArea',
        'this.m_pPath': 0,
        'this.m_currentSearchRequest': 0,
        'this.m_pos.0': 5103,
        'this.m_pos.4': 1,
    }, 'fix': {'chitin.m_pObjectGame': 'CInfGame*'}},
    # Too-close %15==0 arm with m_curDest.y >= nAreaY: drives the exe
    # y-clamp body 760e65 (counter stored 15, 2*32767-32767=32767 >= any
    # nAreaY value lane; specificID 20 keeps the old-counter 14 <= 20 check
    # out of the duration branch).
    'draw-21': {'seed': 675, 'set': {
        'arg0.m_pArea': '&this.m_pArea:CGameArea',
        'this.m_curAction.m_specificID': 20,
        'this.field_5614': 14,
        'this.m_pos.0': 4294967139,
        'arg0.m_pos.0': 4294967139,
        'this.m_pos.4': 32767,
        'arg0.m_pos.4': 32767,
    }, 'fix': {}},
}


def build(side, inp, pe, addrs, ctx):
    return world.build(CASE, side, inp, pe, addrs, ctx)
