"""0x610DC0 CScreenCreateChar::UpdateCharacterSummary, in a made-up world (tools/emu/world.py).

9 sets. draw-0..3 cover the success path. The class loop (head 0x611323,
counter 1..11 via cmp eax,0xb; jle) direct-calls CGameSprite::GetClassLevel
0x762760 at 0x61132a -- stubbed, and its ret gates the body (test eax,eax;
jle). GetSpecialization 0x728570 (0x611357) and GetClassStringMixed 0x544120
run REAL on both sides inside the body: GetSpecialization's computed rets
(0x7, 0x4, 0x1, 0x3, 0x224, ...) feed GetClassStringMixed's nSpecialist arg
and match; GetClassStringMixed is void, the class name moves through its
CString& out-param, so a .ret pin on it can never produce text (the old
"distinct class strings" pins were dead). draw-2 pins GetClassLevel#0.ret=6
so class 1's body runs; class-23 pins calls #1/#2 (classes 2 and 3) to 6/7,
so rounds 2 and 3 overwrite the CLASS/LEVEL tokens and repeat
FetchString(0x4060) + UpdateText. (An unpinned draw can be <= 0, skipping a
body through the jle gate -- proven by the GetClassLevel#0.ret=0 probe,
which shifts the whole spec sequence by one class.) named takes the first
inlined SetResRef's operator!= first-dword branch, zeroname its second-dword
equal tails with the temporary-key block. badver corrupts the planted
header, so the V2.2 check at 0x611078 takes its jne to the failure arm at
0x6117CE (ReleaseData, DisplayString of FetchString(39695) with the lMarker
the exe reads from .rdata-initialised global 0x84C960 = -1, the second
inlined ~CResHelper copy); badver-tempkey is zeroname plus the same
corruption, so RemoveTemporaryKey runs as well. The ability rows: four
UpdateText("%s: %d  (%+d)") calls; draw-3 pins GetAbilityScoreModifier#2.ret
=10 (ability 0xb's row shows modifier 10, the rest computed real: 12, 1, 0).

Counter-missed-but-executed (fall-through leaders, task-254 doctrine):
parts of the inlined SetResRef tails (0x610e86..0x610fc0) read as
"missed" while the named/zeroname traces show the compares and
CancelRequest/assign arms running. Truly unreached: the assertions at
0x611092, 0x6110B7, 0x611127, 0x611147 (they guard the real GetData /
GetDataSize results; only NULL or a wrong size could fire them, and
the stubbed Demand pins keep the file well-formed), and whatever the
final tally line lists after the 9 sets.

Left out: the order in which the ability modifier and the label are asked for.
"""
import world

CASE = world.case(0x610DC0, 2867, 'CScreenCreateChar', 'CScreenCreateChar::UpdateCharacterSummary', real=('CCreatureFile::CCreatureFile', 'CCreatureFile::SetResRef', 'CCreatureFile::GetData', 'CCreatureFile::GetDataSize', 'CCreatureFile::ReleaseData', 'CCreatureFile::~CCreatureFile', 'CGameAnimationType::GetEllipseRect', 'CCreatureFile::GetResRef', 'CCreatureFile::CCreatureFile', 'CCreatureFile::SetResRef', 'CCreatureFile::GetData', 'CCreatureFile::GetDataSize', 'CCreatureFile::ReleaseData', 'CCreatureFile::~CCreatureFile', 'CGameAnimationType::GetEllipseRect', 'CCreatureFile::GetResRef'), skip=('GetResObject#0.ret+0x100050', 'GetResObject#0.ret+0x100050', 'CRuleTables::GetAbilityScoreModifier'))

def _draw(**extra):
    """The planted creature file all sets share (the real GetData's data)."""
    s = {
        'GetResObject#0.ret.m_nResSizeActual': 1828,
        'new#0:type': 'CGameSprite',
    }
    for i in range(6):
        s[f'Demand#{i}.ret.0x0'] = 542263363
        s[f'Demand#{i}.ret.0x4'] = 841888342
        s[f'Demand#{i}.ret.0x28'] = 548
        s[f'Demand#{i}.ret.0x2c'] = 1280
    s.update(extra)
    return s


SETS = {
    'draw-0': {'seed': 0, 'set': {
        'GetResObject#0.ret.m_nResSizeActual': 1828,
        'new#0:type': 'CGameSprite',
        'Demand#0.ret.0x0': 542263363,
        'Demand#0.ret.0x4': 841888342,
        'Demand#0.ret.0x28': 548,
        'Demand#0.ret.0x2c': 1280,
        'Demand#1.ret.0x0': 542263363,
        'Demand#1.ret.0x4': 841888342,
        'Demand#1.ret.0x28': 548,
        'Demand#1.ret.0x2c': 1280,
        'Demand#2.ret.0x0': 542263363,
        'Demand#2.ret.0x4': 841888342,
        'Demand#2.ret.0x28': 548,
        'Demand#2.ret.0x2c': 1280,
        'Demand#3.ret.0x0': 542263363,
        'Demand#3.ret.0x4': 841888342,
        'Demand#3.ret.0x28': 548,
        'Demand#3.ret.0x2c': 1280,
        'Demand#4.ret.0x0': 542263363,
        'Demand#4.ret.0x4': 841888342,
        'Demand#4.ret.0x28': 548,
        'Demand#4.ret.0x2c': 1280,
        'Demand#5.ret.0x0': 542263363,
        'Demand#5.ret.0x4': 841888342,
        'Demand#5.ret.0x28': 548,
        'Demand#5.ret.0x2c': 1280,
    }},
    'draw-1': {'seed': 1, 'set': {
        'GetResObject#0.ret.m_nResSizeActual': 1828,
        'new#0:type': 'CGameSprite',
        'Demand#0.ret.0x0': 542263363,
        'Demand#0.ret.0x4': 841888342,
        'Demand#0.ret.0x28': 548,
        'Demand#0.ret.0x2c': 1280,
        'Demand#1.ret.0x0': 542263363,
        'Demand#1.ret.0x4': 841888342,
        'Demand#1.ret.0x28': 548,
        'Demand#1.ret.0x2c': 1280,
        'Demand#2.ret.0x0': 542263363,
        'Demand#2.ret.0x4': 841888342,
        'Demand#2.ret.0x28': 548,
        'Demand#2.ret.0x2c': 1280,
        'Demand#3.ret.0x0': 542263363,
        'Demand#3.ret.0x4': 841888342,
        'Demand#3.ret.0x28': 548,
        'Demand#3.ret.0x2c': 1280,
        'Demand#4.ret.0x0': 542263363,
        'Demand#4.ret.0x4': 841888342,
        'Demand#4.ret.0x28': 548,
        'Demand#4.ret.0x2c': 1280,
        'Demand#5.ret.0x0': 542263363,
        'Demand#5.ret.0x4': 841888342,
        'Demand#5.ret.0x28': 548,
        'Demand#5.ret.0x2c': 1280,
    }},
    # draw-2: GetClassLevel call #1 (class 1) pinned to 6 so the first class
    # body runs with a level the unpinned draw does not pick; the
    # GetSpecialization 0x728570 / GetClassStringMixed 0x544120 calls inside
    # the body run REAL on both sides (their computed spec values 0x7, 0x4,
    # ... feed GetClassStringMixed's nSpecialist arg -- visible in the call
    # trace), so only GetClassLevel itself is pinned.
    'draw-2': {'seed': 0, 'set': {
        'GetResObject#0.ret.m_nResSizeActual': 1828,
        'new#0:type': 'CGameSprite',
        'Demand#0.ret.0x0': 542263363,
        'Demand#0.ret.0x4': 841888342,
        'Demand#0.ret.0x28': 548,
        'Demand#0.ret.0x2c': 1280,
        'Demand#1.ret.0x0': 542263363,
        'Demand#1.ret.0x4': 841888342,
        'Demand#1.ret.0x28': 548,
        'Demand#1.ret.0x2c': 1280,
        'Demand#2.ret.0x0': 542263363,
        'Demand#2.ret.0x4': 841888342,
        'Demand#2.ret.0x28': 548,
        'Demand#2.ret.0x2c': 1280,
        'Demand#3.ret.0x0': 542263363,
        'Demand#3.ret.0x4': 841888342,
        'Demand#3.ret.0x28': 548,
        'Demand#3.ret.0x2c': 1280,
        'Demand#4.ret.0x0': 542263363,
        'Demand#4.ret.0x4': 841888342,
        'Demand#4.ret.0x28': 548,
        'Demand#4.ret.0x2c': 1280,
        'Demand#5.ret.0x0': 542263363,
        'Demand#5.ret.0x4': 841888342,
        'Demand#5.ret.0x28': 548,
        'Demand#5.ret.0x2c': 1280,
        'UpdateText#10.ret': 1,
        'GetClassLevel#0.ret': 6,
    }},
    'draw-3': {'seed': 0, 'set': {
        'GetResObject#0.ret.m_nResSizeActual': 1828,
        'new#0:type': 'CGameSprite',
        'Demand#0.ret.0x0': 542263363,
        'Demand#0.ret.0x4': 841888342,
        'Demand#0.ret.0x28': 548,
        'Demand#0.ret.0x2c': 1280,
        'Demand#1.ret.0x0': 542263363,
        'Demand#1.ret.0x4': 841888342,
        'Demand#1.ret.0x28': 548,
        'Demand#1.ret.0x2c': 1280,
        'Demand#2.ret.0x0': 542263363,
        'Demand#2.ret.0x4': 841888342,
        'Demand#2.ret.0x28': 548,
        'Demand#2.ret.0x2c': 1280,
        'Demand#3.ret.0x0': 542263363,
        'Demand#3.ret.0x4': 841888342,
        'Demand#3.ret.0x28': 548,
        'Demand#3.ret.0x2c': 1280,
        'Demand#4.ret.0x0': 542263363,
        'Demand#4.ret.0x4': 841888342,
        'Demand#4.ret.0x28': 548,
        'Demand#4.ret.0x2c': 1280,
        'Demand#5.ret.0x0': 542263363,
        'Demand#5.ret.0x4': 841888342,
        'Demand#5.ret.0x28': 548,
        'Demand#5.ret.0x2c': 1280,
        'GetAbilityScoreModifier#2.ret': 10,
        'FetchString#2.ret': 10,
        'UpdateText#3.ret': 2,
    }},

    # a named character: the first inlined SetResRef takes its operator!=
    # branch (0x610f99 compare tail, CRes::CancelRequest 0x77e370, assign),
    # which the empty name never reaches.
    'named': {'seed': 0, 'set': {
        'arg0': b'CHARACTER',
        'GetResObject#0.ret.m_nResSizeActual': 1828,
        'new#0:type': 'CGameSprite',
        'Demand#0.ret.0x0': 542263363,
        'Demand#0.ret.0x4': 841888342,
        'Demand#0.ret.0x28': 548,
        'Demand#0.ret.0x2c': 1280,
        'Demand#1.ret.0x0': 542263363,
        'Demand#1.ret.0x4': 841888342,
        'Demand#1.ret.0x28': 548,
        'Demand#1.ret.0x2c': 1280,
        'Demand#2.ret.0x0': 542263363,
        'Demand#2.ret.0x4': 841888342,
        'Demand#2.ret.0x28': 548,
        'Demand#2.ret.0x2c': 1280,
        'Demand#3.ret.0x0': 542263363,
        'Demand#3.ret.0x4': 841888342,
        'Demand#3.ret.0x28': 548,
        'Demand#3.ret.0x2c': 1280,
        'Demand#4.ret.0x0': 542263363,
        'Demand#4.ret.0x4': 841888342,
        'Demand#4.ret.0x28': 548,
        'Demand#4.ret.0x2c': 1280,
        'Demand#5.ret.0x0': 542263363,
        'Demand#5.ret.0x4': 841888342,
        'Demand#5.ret.0x28': 548,
        'Demand#5.ret.0x2c': 1280,
    }},
    # the first dword of the name matches the file's empty resref: the
    # two inlined SetResRef compares take their second-dword tails
    # (0x610e72, 0x610f81, 0x610f8b), which equal first dwords skip.
    'zeroname': {'seed': 0, 'set': {
        'arg0': b'\x00\x00\x00\x00ABCD',
        'this.cCharacterFile.cResRef.0x0': 0,
        'this.cCharacterFile.cResRef.0x4': 0,
        'GetResObject#0.ret.m_nResSizeActual': 1828,
        'new#0:type': 'CGameSprite',
        'Demand#0.ret.0x0': 542263363,
        'Demand#0.ret.0x4': 841888342,
        'Demand#0.ret.0x28': 548,
        'Demand#0.ret.0x2c': 1280,
        'Demand#1.ret.0x0': 542263363,
        'Demand#1.ret.0x4': 841888342,
        'Demand#1.ret.0x28': 548,
        'Demand#1.ret.0x2c': 1280,
        'Demand#2.ret.0x0': 542263363,
        'Demand#2.ret.0x4': 841888342,
        'Demand#2.ret.0x28': 548,
        'Demand#2.ret.0x2c': 1280,
        'Demand#3.ret.0x0': 542263363,
        'Demand#3.ret.0x4': 841888342,
        'Demand#3.ret.0x28': 548,
        'Demand#3.ret.0x2c': 1280,
        'Demand#4.ret.0x0': 542263363,
        'Demand#4.ret.0x4': 841888342,
        'Demand#4.ret.0x28': 548,
        'Demand#4.ret.0x2c': 1280,
        'Demand#5.ret.0x0': 542263363,
        'Demand#5.ret.0x4': 841888342,
        'Demand#5.ret.0x28': 548,
        'Demand#5.ret.0x2c': 1280,
    }},

    # a three-class character: the class loop runs rounds 2 and 3, so sText
    # is reused, SetToken CLASS/LEVEL overwrite, and the class line repeats.
    'class-23': {'seed': 0, 'set': _draw(**{
        'GetClassLevel#1.ret': 6,
        'GetClassLevel#2.ret': 7,
    })},
    # a header that is not V2.2: 0x611078 takes its jne to the failure arm
    # 0x6117CE -- ReleaseData, the DisplayString of FetchString(39695) with
    # lMarker -1 (exe global 0x84C960, -1 in .rdata), and the second inlined
    # ~CResHelper copy. bTemporaryKey is false here (no temporary key was
    # added), so RemoveTemporaryKey does not run.
    'badver': {'seed': 0, 'set': _draw(**{
        'Demand#0.ret.0x0': 0x12345678,
        'Demand#0.ret.0x4': 0x55667788,
    })},
    # the same corrupt header with an empty cResRef, so the temporary-key
    # block ran at the top and the failure arm calls RemoveTemporaryKey too.
    'badver-tempkey': {'seed': 0, 'set': {
        'arg0': b'\x00\x00\x00\x00ABCD',
        'this.cCharacterFile.cResRef.0x0': 0,
        'this.cCharacterFile.cResRef.0x4': 0,
        **_draw(**{
            'Demand#0.ret.0x0': 0x12345678,
            'Demand#0.ret.0x4': 0x55667788,
        }),
    }},
}


def build(side, inp, pe, addrs, ctx):
    return world.build(CASE, side, inp, pe, addrs, ctx)
