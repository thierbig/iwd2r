"""0x4BC630 CGameEffectCastSpell::ApplyEffect(this, CGameSprite*).

Orders the creature to cast the spell in m_res: one action message with the
amount as specific ID (0x4BC787), then done.  The message is
compared by content: action, IDs, point and spell name.

Both blocks (effect, sprite) have the exe's layout in ours, so every byte the
handler stores is compared (effect_fixture.py).
"""
import effect_fixture as fx
import lib_model

CASE = fx.case(0x4BC630, 'CGameEffectCastSpell', ('assert', 'chitin'), vptr_norm=True,
               extra={**lib_model.extra('cstring', 'mem'), 'AddMessage_orig': 0x4F7500,
                      'AddMessage_ours': ('map', fx.ADD_MESSAGE),
                      # The shared m_new stub binds ours to operator new[]
                      # (??_U@); ours' message path calls SCALAR ??2@, whose
                      # real body bottoms out in _malloc -- a ucrt import the
                      # harness maps unbound (thunk jmp lands on garbage).
                      # Point m_new at the scalar new instead (c423210/
                      # c4e6da0 precedent: identical call order and sizes give
                      # identical bump addresses); the malloc iat stub below
                      # is a loud safety net, not a comparison participant.
                      'm_new_ours': ('map', '??2@YAPAXI@Z'),
                      'mallociat_ours': ('import', 'malloc')})


def build(side, inp, pe, addrs, ctx):
    m = fx.build(CASE, side, inp, pe, addrs,
                 vt_sprite={0x10: fx.get_ai_type()})
    if side == 'ours':
        m.add_stub({'name': 'malloc', 'kind': 'iat',
                    'addr': addrs['mallociat_ours'], 'conv': 'cdecl',
                    'nargs': 1, 'pop': 0, 'action': 'bump_new'})
    fx.cast_message(m, addrs, side, pe, inp['res'])
    return m


SETS = {
    'set1': dict(res=b'SPWI304', eff=dict(m_effectAmount=10, m_sourceID=0x21,
                                          m_target_x=300, m_target_y=-7)),
    'set2-zero': dict(res=b'ABCDEFGH', eff=dict(m_effectAmount=0, m_sourceID=0x77)),
}
