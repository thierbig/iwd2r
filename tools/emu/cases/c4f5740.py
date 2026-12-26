"""0x4F5740 CMessageFadeColor::CMessageFadeColor(BBBBHH) [thiscall ctor].

Vanilla (evidence docs/evidence/4F5740.md): base CMessage(H,H) prologue
inlined -- bFadeTo (stack arg 1) -> BYTE this+0xC, redFade (stack arg
2) -> BYTE this+0xD, greenFade (stack arg 3) -> BYTE this+0xE,
blueFade (stack arg 4) -> BYTE this+0xF, caller (stack arg 5) ->
this+8, target (stack arg 6) -> this+4, derived vtable 0x848CC8 ->
this+0.  Ours (src/CMessage.cpp:23516) `CMessageFadeColor(bFadeTo,
redFade, greenFade, blueFade, caller, target)` stores the same four
BYTE members (ours CMessage.h:1826, native 000C-000F) through the
out-of-line base ctor.  vptr_norm makes the vptr store-order difference
final-state neutral; the BYTE payload stores compare directly.
set3-garbage pushes dead high-word garbage on every sub-dword param:
both sides must mask at the declared BYTE width.  Returns 'ptr'.
sizeof 0x10 both sides (highest store BYTE +0xF).
"""

CASE = {
    'name': 'CMessageFadeColor::CMessageFadeColor',
    'short': 'MsgFadeColor::ctor',
    'exe': 0x4F5740,
    'ours': 'CMessageFadeColor::CMessageFadeColor',
    'convention': 'thiscall',
    'this_class': None,
    'this_size': 0x10,
    'members': (),
    'field_mapped': False,
    'extra': {},
    'returns': 'ptr',
    'vptr_norm': True,
}


def build(side, inp, pe, addrs, ctx):
    import struct
    from machine import BLK_LO, BLK_PTR, Machine, blk_alloc
    BLK_PTR[0] = BLK_LO
    this = blk_alloc(CASE['this_size'])
    lits = {k: blk_alloc(4) for k in ('bFadeTo', 'redFade', 'greenFade',
                                      'blueFade', 'caller', 'target')}
    m = Machine(side, pe, addrs[side], 'thiscall', this, CASE['this_size'],
                [('bFadeTo', lits['bFadeTo'], 4, 'val'),
                 ('redFade', lits['redFade'], 4, 'val'),
                 ('greenFade', lits['greenFade'], 4, 'val'),
                 ('blueFade', lits['blueFade'], 4, 'val'),
                 ('caller', lits['caller'], 4, 'val'),
                 ('target', lits['target'], 4, 'val')])
    for k, v in inp.items():
        if k in lits:
            m.set_arg(k, 0, struct.pack('<I', v & 0xFFFFFFFF))
    return m


SETS = {
    # fade to black
    'set1-basic': dict(bFadeTo=1, redFade=0, greenFade=0, blueFade=0,
                       caller=7, target=42),
    'set2-zeros': dict(),
    # BYTE params with dead high-word garbage: only the low BYTEs may
    # land at +0xC..+0xF
    'set3-garbage': dict(bFadeTo=0xABCD1101, redFade=0xBEEF2255,
                         greenFade=0xCAFE3366, blueFade=0xD00D4477,
                         caller=0xDEAD1111, target=0xBEEF2222),
    # fade to white, extremes
    'set4-sentinel': dict(bFadeTo=0xFF, redFade=0xFF, greenFade=0xFF,
                          blueFade=0xFF, caller=0x11223344,
                          target=0x55667788),
}
