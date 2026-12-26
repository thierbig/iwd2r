"""0x5BF610 CInfGame::AddPartyGold: gold in or out of the party's purse.

From the listing 0x5bf610..0x5bf692.  0 does nothing.  In a session (byte
network+0xe0 exactly 1) the change travels as a CMessagePartyGold (adjust and
feedback flags at +0x10 and +0x11, amount at +0xc).  Otherwise the purse at
+0x4238 changes at once; taking more than there is empties it (unsigned compare
of the amount taken).
"""
import accessor
import engine_rows

CASE = engine_rows.case(
    'CInfGame::AddPartyGold', 0x5BF610, '?AddPartyGold@CInfGame@@QAEXH@Z', chitin=True,
    objects={'this': 'CInfGame'}, args=[('amount', 'val')], callees=['AddMessage'],
    messages={0x848C20: ('CMessagePartyGold', {
        **engine_rows.FROM_TO, 'gold': (0xC, ('m_gold',), 4), 'adjust': (0x10, ('m_bAdjustment',), 1),
        'feedback': (0x11, ('m_bFeedback',), 1)})},
    fields={'gold': ('this', 0x4238, ('m_gameSave', 'm_nPartyGold'), 4),
            'open': ('chitin', 0x1032, ('cNetwork', 'm_bConnectionEstablished'), 1),
            'handler': ('chitin', 0x4980, ('m_cMessageHandler',), 0)})
build = accessor.builder(CASE)
SETS = {'%s%d-of-%d' % ('session-' if s else '', n, g): {'gold': g, 'amount': n, 'open': s}
        for s in (0, 1) for n, g in ((50, 100), (0, 100), (-50, 100), (-100, 100), (-101, 100), (-1, 0),
                                     (-0x80000000, 5), (1, 0xFFFFFFFF), (-5, 0xF0000000))}
