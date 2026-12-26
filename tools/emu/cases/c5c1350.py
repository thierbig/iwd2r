"""0x5C1350 CInfGame::RestPartyPrivate: how long the party sleeps, how much it
heals, and what every character is told (heal, the Rest action, the rest
trigger), then the fade and the way back to the world screen.

A character is (state, hit points, most hit points, cleric and druid levels,
paladin and ranger levels), or the number GetShare answers.  The clock, the
feedback line, the message queue and the encounter roll are stand-ins that
record what they get.  The message to the other players of a network game is a
stand-in in the original only: ours does not send it (ADR 0002).
"""
import sequence

FN = sequence.functions(
    ('cstring',),
    Rest=(0x5C1350, '?RestPartyPrivate@CInfGame@@QAEEHE@Z'), Before=(0x5CADF0, '?sub_5CADF0@CInfGame@@QAEXXZ'),
    Encounter=(0x46FEA0, '?CheckRestEncounter@CGameArea@@QAEHXZ'),
    GetShare=(0x599A50, '?GetShare@CGameObjectArray@@QAEEHEPAPAVCGameObject@@I@Z'),
    ReleaseShare=(0x599E70, '?ReleaseShare@CGameObjectArray@@QAEEHEI@Z'),
    Level=(0x447950, '?GetClassMaskLevel@CDerivedStats@@QAEII@Z'),
    AddTime=(0x54EEA0, '?AddCurrentTime@CTimerWorld@@QAEXI@Z'), FeedBack=(0x5C2630, '?FeedBack@CInfGame@@QAEXFHE@Z'),
    AddMessage=(0x4F7500, '?AddMessage@CMessageHandler@@QAEFPAVCMessage@@H@Z'),
    GroupAction=(0x404D00, '?GroupAction@CAIGroup@@QAEXVCAIAction@@HPAV2@@Z'),
    ResetState=(0x588FF0, '?ResetState@CInfButtonArray@@QAEHXZ'),
    chitin=(0x8CF6DC, '?g_pBaldurChitin@@3PAVCBaldurChitin@@A'), gchitin=(0x8CF6D8, '?g_pChitin@@3PAVCChitin@@A'),
    chapter=(0x8E74F4, '?CHAPTER_GLOBAL@CInfGame@@2VCString@@B'),
    heals=(0x8E7524, '?m_bHealPartyOnRest@CInfGame@@2HA'), resting=(0x8DF018, '?TIME_RESTING@CRuleTables@@2IB'),
    switching=(0x8D0BA8, '?dword_8D0BA8@CCacheStatus@@2HA'),
)
FN['Announce_orig'] = 0x436500
CASE = {'name': 'CInfGame::RestPartyPrivate', 'short': 'RestPartyPrivate', 'exe': 0x5C1350, 'ours': FN['Rest_ours'],
        'convention': 'thiscall', 'this_class': None, 'this_size': 16, 'members': (), 'field_mapped': False,
        'returns': 'void', 'extra': FN}


def build(side, inp, pe, addrs, ctx):
    q = sequence.Seq(side, pe, addrs, ctx)
    orig = side == 'orig'
    q.iat('InterlockedDecrement', 0x847208, 1, lambda a: 1)
    chitin, game, area = q.block(0x8000), q.block(0x8000), q.block(0x100)
    q.poke(addrs['chitin_' + side], chitin)
    q.poke(addrs['gchitin_' + side], chitin)
    chapter = q.block(4)
    q.lib.put(chapter, b'CHAPTER')
    q.poke(addrs['chapter_' + side], q.u32(chapter))
    q.poke(addrs['heals_' + side], inp.get('heals', 1))
    q.poke(addrs['resting_' + side], 2400)
    q.poke(addrs['switching_' + side], 0)
    q.poke(chitin + q.at(0x1C54, 'CBaldurChitin', 'm_pObjectGame'), game)

    def g(off, name):
        return game + q.at(off, 'CInfGame', name)
    chars = inp.get('party', ())
    q.m.uc.mem_write(g(0x37E0, 'm_visibleArea'), b'\x03')
    q.poke(g(0x37E2, 'm_gameAreas') + 12, area)
    q.half(g(0x3846, 'm_nCharacters'), len(chars))
    q.poke(g(0x382E, 'm_characterPortraits'), *([0x100 + i for i in range(len(chars))] or [0]))
    world, store = q.block(0x100), q.block(0x100)
    screen = {world: 'world', store: 'store'}
    q.poke(chitin + q.at(0x1C88, 'CBaldurChitin', 'm_pEngineWorld'), world)
    active = chitin + q.at(0x3C4, 'CChitin', 'pActiveEngine')
    q.poke(active, store if inp.get('store') else world)
    for s in screen:
        q.vtable(s, {0x2C: ('SelectEngine', 'thiscall', 1, lambda a: (q.poke(active, a[1]), (0, [screen[a[0]], screen[a[1]]]))[1])})

    sprites = []
    for c in chars:
        s = q.block(0x6000)
        sprites.append(s)
        if isinstance(c, int):
            continue
        base = s + q.at(0x5A4, 'CGameSprite', 'm_baseStats')
        for exe, name, v, half in ((0x5BC, 'm_generalState', c[0], 0), (0x5C0, 'm_hitPoints', c[1], 1), (0x5C2, 'm_maxHitPointsBase', c[2], 1)):
            (q.half if half else q.poke)(s + exe if orig else base + q.at(0, 'CCreatureFileHeader', name), v)
    stats = {s + q.at(0x920, 'CGameSprite', 'm_derivedStats'): c for s, c in zip(sprites, chars)}
    tries = {}

    def share(a):
        i = a[1] - 0x100
        tries[i] = tries.get(i, 0) + 1
        c = chars[i]
        q.poke(a[3], sprites[i])
        rc = c if isinstance(c, int) else 0
        if rc in (4, 5) and tries[i] > 2:
            rc = 1
        return rc, [a[0] == g(0x372C, 'm_cObjectArray'), a[1], a[2] & 0xFF, a[4]]
    q.stub('GetShare', 'thiscall', 4, share)
    q.stub('ReleaseShare', 'thiscall', 3, lambda a: (0, [a[0] == g(0x372C, 'm_cObjectArray'), a[1], a[2] & 0xFF, a[3]]))
    q.stub('Level', 'thiscall', 1, lambda a: ({0xC: stats[a[0]][3], 0xC0: stats[a[0]][4]}[a[1]], [a[1]]))
    q.stub('Before', 'thiscall', 0, lambda a: (0, [a[0] == game]))
    q.stub('Encounter', 'thiscall', 0, lambda a: (inp.get('ambush', 0), [a[0] == area]))
    q.stub('AddTime', 'thiscall', 1, lambda a: (0, [a[0] == g(0x1B78, 'm_worldTime'), a[1]]))
    q.stub('FeedBack', 'thiscall', 3, lambda a: (0, [a[0] == game, a[1] & 0xFFFF, a[2], a[3] & 0xFF]))
    q.stub('ResetState', 'thiscall', 0, lambda a: (0, []))
    half = lambda a: q.u32(a) & 0xFFFF
    told = []

    def message(a):
        m, i = a[1], len(told) % 3
        seen = [q.u32(m + 4), q.u32(m + 8), a[2]]
        if i == 0:
            e = q.u32(m + q.at(0xC, 'CMessageAddEffect', 'm_effect'))
            seen += ['heal', q.u32(e + q.at(0xC, 'CGameEffect', 'm_effectID')) & 0xFFFF, q.i32(e + q.at(0x18, 'CGameEffect', 'm_effectAmount'))]
        elif i == 1:
            seen += ['action', half(m + q.at(0xC, 'CMessageAddAction', 'm_action'))]
        else:
            t = m + q.at(0xC, 'CMessageSetTrigger', 'm_trigger')
            seen += ['trigger', half(t), q.i32(t + q.at(2, 'CAITrigger', 'm_specificID'))]
        told.append(m)
        return 0, seen
    q.stub('AddMessage', 'thiscall', 2, message)
    size = (q.size(0xD6, 'CAIAction') + 3) // 4

    def act(at):
        d = at + q.at(0xCA, 'CAIAction', 'm_dest')
        return [half(at), q.i32(d), q.i32(d + 4), q.i32(at + q.at(0xB6, 'CAIAction', 'm_specificID'))]

    def group(a):
        fade, now = a[size + 2], q.block(0x100)
        q.poke(now, *a[1:size + 1])
        return 0, act(now) + [a[size + 1]] + act(fade)
    q.stub('GroupAction', 'thiscall', size + 2, group)
    # the chapter variable is looked up and not used
    find = ('FindKey', 'thiscall', 1, lambda a: (0, None))
    q.vtable(g(0x47FC, 'm_variables'), {4: find, 8: find})
    if orig:
        q.stub('Announce', 'thiscall', 3, lambda a: (0, None))
    q.call('Rest', game, inp['hp'], inp.get('renting', 0), ret=lambda v: v & 0xFF)
    q.see('screen', lambda: [screen[q.u32(active)], q.u32(addrs['switching_' + side])])
    return q.done()


SETS = {
    'nobody-hurt': {'hp': 8, 'party': ((0, 40, 40, 0, 0), (0, 7, 8, 0, 0))},
    'little-hurt': {'hp': 8, 'party': ((0, 35, 40, 0, 0), (0, 8, 8, 0, 0))},
    'long-sleep': {'hp': 8, 'party': ((0, 1, 150, 0, 0), (0, 20, 98, 0, 0), (0, 5, 60, 0, 0))},
    'healers': {'hp': 8, 'party': ((0, 1, 150, 5, 0), (0, 20, 98, 0, 9), (0, 5, 60, 0, 10), (0, 5, 60, 1, 14))},
    'one-dead': {'hp': 8, 'party': ((0x800, -5, 150, 20, 20), (0, 20, 98, 0, 0))},
    'other-states': {'hp': 8, 'party': ((0x7C0, 1, 90, 0, 0), (0xFFFFF7FF & 0x7FFFFFFF, 20, 98, 0, 0))},
    'more-than-most': {'hp': 8, 'party': ((0, 200, 100, 0, 0), (0, 40, 30, 0, 0))},
    'one-gone': {'hp': 8, 'party': (1, (0, 20, 98, 0, 0), 4, 5, 2)},
    'heals-off': {'hp': 24, 'heals': 0, 'party': ((0, 1, 50, 0, 0), (0, 5, 50, 0, 0))},
    'heals-off-none': {'hp': 0, 'heals': 0, 'party': ((0, 1, 50, 0, 0),)},
    'ambush': {'hp': 8, 'ambush': 1, 'party': ((0, 1, 50, 0, 0),)},
    'ambush-in-store-screen': {'hp': 8, 'ambush': 1, 'store': 1, 'party': ((0, 1, 50, 0, 0),)},
    'inn': {'hp': 8, 'renting': 1, 'ambush': 1, 'store': 1, 'party': ((0, 1, 50, 0, 0),)},
    'inn-from-world': {'hp': 40, 'renting': 1, 'party': ((0, 1, 50, 0, 0), (0, 9, 90, 3, 11))},
    'nobody': {'hp': 8},
}
