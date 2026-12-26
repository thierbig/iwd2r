"""0x5C1E30 CInfGame::CanRestParty: may the party rest here and now.

From the listing 0x5c1e30..0x5c20d6.  Each member is taken in turn until the
party proves scattered: one that cannot be taken, one alive (0x800 of +0x5bc
clear) in another area than the first that is up, or one further off than
dy * dy * 16 / 9 + dx * dx = 0x40000 (the word at 0x85512c; the dead count here
too).  An area with bit 2 of its flags (+0xc) forbids resting outright (0x2845)
unless the 2nd or 4th argument is set.  With the 3rd argument 1 a party that is
together may rest at once.  Otherwise, when somebody is up: CanSaveGame's 0x4075
becomes 0x4074 and anything else 0x2845; scattered 0x4049; no leader permission
(+0x1bb0) 0x432e; else 0x3bfe and true.  AnySpriteIsDiseased answering 0 turns
all that into 0x2845.

Not run: a member that is up but in no area (null pointer read in the exe,
0x5c1f53; scattered in ours).
"""
import accessor
import engine_rows
from engine_rows import take

CASE = engine_rows.case(
    'CInfGame::CanRestParty', 0x5C1E30, '?CanRestParty@CInfGame@@QAEHAAIEEE@Z', ret='u32', chitin=True,
    objects={'this': 'CInfGame', 'a': 'CGameSprite', 'b': 'CGameSprite', 'camp': 'CGameArea', 'wood': 'CGameArea'},
    fields={**engine_rows.PARTY,
            'leader': ('this', 0x1BB0, ('m_singlePlayerPermissions', 'm_bPermissions', 6), 1),
            **{'%s-%s' % (o, n): (o, at, path, w) for o in 'ab' for n, at, path, w in (
                ('area', 0x12, ('m_pArea',), 4), ('x', 6, ('m_pos',), 4), ('y', 10, ('m_pos', 4), 4),
                ('state', 0x5BC, ('m_baseStats', 'm_generalState'), 4))},
            **{'%s-%s' % (o, n): (o, at, path, w) for o in ('camp', 'wood') for n, at, path, w in (
                ('name', 0x1F0, ('m_resRef',), 8), ('flags', 0xC, ('m_header', 'm_flags'), 4),
                ('type', 0x40, ('m_header', 'm_areaType'), 2))}},
    vtables={'a': 'vt', 'b': 'vt'},
    args=[('error', 'dword'), ('in-store', 'val'), ('at-once', 'val'), ('anywhere', 'val')],
    callees=['GetDeny', 'ReleaseDeny', ('Animate', 'up', 'thiscall', []),
             ('CanSaveGame', 'can', 'thiscall', ['out', 'u8', 'u8']),
             ('AnySpriteIsDiseased', 'sick', 'thiscall', [])],
    extra={'vt': 0x85BDD4, 'vt_ours': ('map', '??_7CGameSprite@@6B@'),
           'up': 0x728560, 'up_ours': ('map', '?Animate@CGameSprite@@QAEHXZ'),
           'can': 0x5AC110, 'can_ours': ('map', '?CanSaveGame@CInfGame@@QAEEAAIEE@Z'),
           'sick': 0x5C9300, 'sick_ours': ('map', '?AnySpriteIsDiseased@CGameObjectArray@@QAEEXZ')})
build = accessor.builder(CASE)
ref = lambda s: int.from_bytes(s.encode().ljust(8, b'\0'), 'little')


def ask(who=(1, 2), got=('&a', '&b'), a=(0, 0), b=(0, 0), aa='&camp', ba='&camp', sa=0, sb=0, flags=0, up=1,
        can=1, error=0x4075, deny=0, well=1, store=0, once=0, anywhere=0, leader=1):
    return {**take(who, *got, call='GetDeny', answers=deny,
                   ret={'Animate': up, 'CanSaveGame': can, 'AnySpriteIsDiseased': well}, out={'CanSaveGame': error}),
            'leader': leader, 'a-x': 1000 + a[0], 'a-y': 2000 + a[1], 'b-x': 1000 + b[0], 'b-y': 2000 + b[1],
            'a-area': aa, 'b-area': ba, 'a-state': sa, 'b-state': sb, 'camp-name': ref('AR5000'),
            'wood-name': ref('AR5001'), 'camp-flags': flags, 'wood-flags': flags, 'camp-type': 1, 'wood-type': 0x20,
            'error': 7, 'in-store': store, 'at-once': once, 'anywhere': anywhere}


SETS = {
    'may': ask(), 'dx-512': ask(b=(512, 0)), 'dx-513': ask(b=(513, 0)), 'dy-384': ask(b=(0, -384)),
    'dy-385': ask(b=(0, -385)), 'dy-383-dx': ask(b=(30, 383)), 'dy-383-dx-more': ask(b=(60, 383)),
    'far-and-dead': ask(b=(600, 0), sb=0x800), 'other-area': ask(ba='&wood'), 'other-area-dead': ask(ba='&wood', sb=0x800),
    'first-dead': ask(ba='&wood', sa=0x800), 'other-is-down': ask(ba='&wood', up=[1, 0]), 'all-down': ask(up=0),
    'nobody': ask((), ()), 'forbidden': ask(flags=2), 'other-flags': ask(flags=~2), 'forbidden-inn': ask(flags=2, store=1),
    'forbidden-anywhere': ask(flags=2, anywhere=1), 'forbidden-down': ask(flags=2, up=0),
    'at-once': ask(once=1), 'at-once-is-two': ask(once=2, can=0), 'at-once-scattered': ask(once=1, ba='&wood'),
    'at-once-forbidden': ask(once=1, flags=2), 'monsters': ask(can=0), 'dialog': ask(can=0, error=0x4076),
    'monsters-scattered': ask(can=0, ba='&wood'), 'no-leader': ask(leader=0), 'no-leader-scattered': ask(leader=0, ba='&wood'),
    'sick': ask(well=0), 'sick-scattered': ask(well=0, ba='&wood'), 'sick-at-once': ask(well=0, once=1),
    'gone': ask(deny=[1, 0]), 'held': ask(got=(0, 0, '&a', '&b'), deny=[4, 5, 0, 0]),
    'stops-at-the-first': ask((1, 2, 3), ('&a', '&b', '&a'), ba='&wood'),
}
