"""0x680B40 CUIControlScrollBarStoreGroup::OnScroll, in a made-up world (tools/emu/world.py).

6 sets: the 3 seed draws plus a NULL-store assert fire (680b55, line
11025) and two negative-field_144 probes that exposed the max-inside-
the-multiply clamp-order difference (fixed in src). Together they reach
9 of the 13 basic blocks; the unreached 680b6a/680bb4/680be9 are the
add esp tails behind the noreturn UtilAsserts and 680bd4 is the second
pStore check of the inlined UpdateScrollBar tail (same global, nothing
can NULL it mid-call).
"""
import world

CASE = world.case(0x680B40, 200, 'CUIControlScrollBarStoreGroup', 'CUIControlScrollBarStoreGroup::OnScroll')

SETS = {
    'draw-0': {'seed': 0, 'set': {
        'chitin.m_pEngineStore.m_nTopGroupItem': 30,
        'this.field_144': 3,
        'chitin.m_pEngineStore.m_lGroupItems.count': 20,
        'this.field_142': 10,
    }},
    'draw-1': {'seed': 1, 'set': {
        'chitin.m_pEngineStore.m_nTopGroupItem': 30,
        'this.field_144': 0,
        'chitin.m_pEngineStore.m_lGroupItems.count': 20,
        'this.field_142': 10,
    }},
    'draw-2': {'seed': 2, 'set': {
        'chitin.m_pEngineStore.m_nTopGroupItem': 0,
        'this.field_144': 1,
        'chitin.m_pEngineStore.m_lGroupItems.count': 0,
        'this.field_142': 10,
    }},
    # NULL m_pEngineStore -> the UTIL_ASSERT at 680b55 (line 11025).
    'assert-null-store': {'seed': 0, 'set': {'chitin.m_pEngineStore': 0}},
    # Negative field_144 with n < 6: exe max(n-6,0) sits inside the
    # multiply so the product is 0; ours maxed after the multiply.
    'neg-f144': {'seed': 0, 'set': {
        'this.field_144': -10,
        'chitin.m_pEngineStore.m_nTopGroupItem': 0,
        'chitin.m_pEngineStore.m_lGroupItems.count': 2,
        'this.field_142': 10,
    }},
    # Negative field_144 with n > 6: exe quotient -14 trips the inlined
    # SetTopGroupItem assert (680b9e, line 3360); ours clamped to 0.
    'neg-quotient': {'seed': 0, 'set': {
        'this.field_144': -10,
        'chitin.m_pEngineStore.m_nTopGroupItem': 0,
        'chitin.m_pEngineStore.m_lGroupItems.count': 20,
        'this.field_142': 10,
    }},
}


def build(side, inp, pe, addrs, ctx):
    return world.build(CASE, side, inp, pe, addrs, ctx)
