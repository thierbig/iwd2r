"""0x641270 CScreenMap::TimerAsynchronousUpdate, in a made-up world (tools/emu/world.py).

Over the left panel the pointer picks the party member whose portrait holds
it (nPicked = n); over the map panel it picks the member whose shared sprite
is under the pointer (sub_642C90).  The tail then drops the member picked
before (m_nLastPicked): invalidate, SetRenderCharacter(n, 0) unless the left
arm just picked, SetPickedCharacter(-1).

The sets before this one pinned 'm_ptOrigin.x', 'm_size.cx', 'GetPanel(1)',
'GetControl(0)', 'GetNumCharacters#0.ret' and 'sub_4D2CC0#k.ret'.  The world
knows none of these keys (a CPoint / CSize member takes its byte offset, stub
results print their arguments in hex, a stub's answers are '<short
name>#<call>.ret'), so seed values decided the path.  27 sets now name the
path they take:

  popup-0     a popup on the stack: 0x641299 jne 0x6414CB, no panel looked at
  none-0 / 1  over neither panel (both IsOver 0x4D2CC0 FALSE: 0x6412DC je
              0x64150B, 0x641528 je 0x641465); no member / member 1 picked
              before
  left-*      over the left panel; the portraits are 100x100 rects 200 apart
              and closed (>= and <=); the pick is the first rect holding the
              pointer
    hit         first round: the whole pick body 0x64136A..0x641417,
                ReleaseShare 0x641458, break; member 1 picked before
    hit-active  m_bActive: 0x641411 writes field_75A
    hit-same    the member picked before is picked again (0x641473 je)
    corner      bottom-right corner of portrait 0 (0x641341 jg, 0x64134C jle)
    corner-2nd  top-left corner of portrait 1: the first round ends by
                0x641341 jg, the second is inside (0x64132D jl, 0x641338 jl)
    2nd, 3rd    second and third round; 2nd: m_bInactiveRender alone writes
                field_75A (0x64140A), member 0 picked before
    above       above the row: y < y0 (0x641338 jl) and x < x0 (0x64132D jl)
    none, out   over no portrait / one pixel below the row (0x64134C jle not
                taken): three rounds, the loop ends by its guard (0x641362
                jge 0x64145D); member 2 / member 1 picked before
    wrap        x0 + cx overflows int: 0x641341 jg compares signed
    miss        the shared sprite is in another area: 0x6413D9 jne 0x64141F,
                ReleaseShare, break
    retry       GetShare SHARED (0x6413B2 je), DENIED (0x6413BA je), SUCCESS
    fail        GetShare TIMEOUT: 0x6413C2 jne 0x64145D, no ReleaseShare
    empty       party of 0: 0x6412F0 jle 0x641461
  right-*     over the map panel only (IsOver FALSE, then TRUE)
    hit         first member: SetPickedCharacter 0x641632, InvalidateRect,
                SetRenderCharacter 0x641652, ReleaseShare; member 1 picked
                before
    hit-same    the member picked before is picked again
    2nd         member 0's sprite is in another area (0x6415B4 jne 0x6415CF,
                no sub_642C90 call): released 0x641607, member 1 is hit
    2nd-sub     sub_642C90 FALSE for member 0 (0x6415CD jne not taken)
    3rd         third member
    retry       GetShare SHARED, SHARED, DENIED, SUCCESS, then hit
    none        nobody hit: three releases, the loop ends by its guard
                (0x64161F jl not taken)
    fail        BAD_INDEX for the second member: 0x6415A1 jne 0x641465, no
                ReleaseShare
    empty       party of 0: 0x64153C jle 0x641465

NOT TESTED.  Every callee is a stub, the virtual ones too: compared are the
calls, their arguments and their order, not what they do.  GetCharacterId is
inlined on both sides; its ids are drawn from the seed.  Ten starts are
reached by nothing: 0x64137E, 0x641434, 0x64155D, 0x6415E3 and 0x64166B are
its index-out-of-range arm (the id at 0x851878), which the loop guard before
it (n < m_nCharacters) rules out, and 0x641390, 0x641446, 0x64156F, 0x6415F5
and 0x64167A are the joins right after it, which only that arm jumps to.
"""
import world

CASE = world.case(0x641270, 1062, 'CScreenMap', 'CScreenMap::TimerAsynchronousUpdate')

# CGameObjectArray return codes (src/CGameObjectArray.cpp).
SUCCESS, TIMEOUT, BAD_INDEX, SHARED, DENIED = 0, 1, 3, 4, 5
AREA = '&ar:CGameArea*'
LEFT = 'this+0x30.GetPanel(0x1).'
MAP = 'this+0x30.GetPanel(0x2).GetControl(0x2).'


def _base(**over):
    """No popup on the stack, no member picked before."""
    s = {
        'this.m_lPopupStack.count': 0,
        'this.m_nLastPicked': -1,
    }
    s.update(over)
    return s


def _left(pointer, answers=(SUCCESS,), miss=False, hit=None, **over):
    """Left arm: the pointer is over the left panel (CUIPanel::IsOver
    0x4D2CC0 TRUE).  The portraits are 100x100 rects at x = 0, 200, 400, y 0.
    The rects of the portraits up to 'hit' are named (all of them when the
    pointer is over none; 'hit' left out is the first rect holding the
    pointer).  'answers' are the GetShare return codes of the rounds run for
    that portrait; the sprite of its last round is in the map control's area
    unless 'miss'."""
    x, y = pointer
    count = over.pop('count', 3)
    s = _base(**{
        'chitin.m_pObjectGame.m_nCharacters': count,
        'chitin.m_ptPointer.0': x,
        'chitin.m_ptPointer.4': y,
        'IsOver#0.ret': 1,
    })
    for n in range(count):
        c = LEFT + 'GetControl(0x%x).' % n
        s[c + 'm_ptOrigin.0'] = 200 * n
        s[c + 'm_ptOrigin.4'] = 0
        s[c + 'm_size.0'] = 100
        s[c + 'm_size.4'] = 100
        if hit is None and 200 * n <= x <= 200 * n + 100 and 0 <= y <= 100:
            hit = n
        if n == hit:
            break
    if hit is None:
        s.update(over)
        return s
    s[LEFT + 'm_ptOrigin.0'] = 0
    s[LEFT + 'm_ptOrigin.4'] = 0
    for k, a in enumerate(answers):
        s['GetShare#%d.ret' % k] = a
    if answers[-1] == SUCCESS:
        s[MAP + 'm_pArea'] = AREA
        s[MAP + 'm_bActive'] = 0
        s[MAP + 'm_bInactiveRender'] = 0
        s['GetShare#%d.out2.m_pArea' % (len(answers) - 1)] = 0 if miss else AREA
    s.update(over)
    return s


def _right(*rounds, **over):
    """Right arm: the pointer is over the map panel and not over the left
    one (IsOver 0x4D2CC0 FALSE, then TRUE).  One 'rounds' entry per party
    member the loop tries, in order: (answers, outcome) -- the GetShare
    return codes of the member's rounds and what becomes of its shared
    sprite: 'area' (another area, 0x6415B4 jne 0x6415CF), 'sub' (sub_642C90
    FALSE, 0x6415CD jne 0x64162A not taken), 'hit' (0x64162A) or 'break' (the
    last answer is none of SHARED / DENIED / SUCCESS: 0x6415A1 jne 0x641465,
    no ReleaseShare).  A member that is neither hit nor 'break' is released
    (0x641607) and the loop goes on."""
    count = over.pop('count', 3)
    s = _base(**{
        'chitin.m_pObjectGame.m_nCharacters': count,
        'IsOver#0.ret': 0,
        'IsOver#1.ret': 1,
    })
    if count:
        s[MAP + 'm_pArea'] = AREA
    k = j = 0
    for answers, outcome in rounds:
        for a in answers:
            s['GetShare#%d.ret' % k] = a
            k += 1
        if outcome == 'break':
            continue
        s['GetShare#%d.out2.m_pArea' % (k - 1)] = 0 if outcome == 'area' else AREA
        if outcome in ('sub', 'hit'):
            s['sub_642C90#%d.ret' % j] = int(outcome == 'hit')
            j += 1
    s.update(over)
    return s


SETS = {
    # A popup on the stack: GetTopPopup() != NULL jumps straight to the
    # AsynchronousUpdate tail (0x641299 jne 0x6414CB).
    'popup-0': {'seed': 21, 'set': {
        'this.m_lPopupStack.count': 1,
        'this.m_lPopupStack.n0.data': 8,
    }},

    # Neither panel under the pointer: both character loops are skipped
    # (0x6412DC je 0x64150B, 0x641528 je 0x641465); nothing was picked
    # before, the tail only makes its calls.
    'none-0': {'seed': 21, 'set': _base(**{'IsOver#0.ret': 0, 'IsOver#1.ret': 0})},
    # The same with member 1 picked before: nPicked stays -1, so it is
    # invalidated and un-rendered (v1 is still TRUE: 0x641493 je 0x6414A8 not
    # taken) and SetPickedCharacter(-1) follows (0x6414AC jne 0x6414BA
    # not taken).
    'none-1': {'seed': 21, 'set': _base(**{
        'IsOver#0.ret': 0,
        'IsOver#1.ret': 0,
        'this.m_nLastPicked': 1,
    })},

    # Left arm, first round: portrait 0 is under the pointer, GetShare
    # SUCCESS with the sprite in the map control's area: the whole pick
    # body (SetPickedCharacter, InvalidateRect, v1 = FALSE), ReleaseShare,
    # break.  Member 1 was picked before: it is invalidated in the tail,
    # and v1 FALSE skips SetRenderCharacter (0x641493 je 0x6414A8).
    'left-hit': {'seed': 21, 'set': _left((20, 20), **{'this.m_nLastPicked': 1})},
    # The same with m_bActive set on the map control: 0x641411 writes
    # field_75A.
    'left-hit-active': {'seed': 21, 'set': _left((20, 20), **{MAP + 'm_bActive': 1})},
    # The same portrait picked again (m_nLastPicked == nPicked): the whole
    # pick part of the tail is skipped (0x641473 je 0x6414C1).
    'left-hit-same': {'seed': 21, 'set': _left((20, 20), **{'this.m_nLastPicked': 0})},
    # The bottom-right corner of portrait 0 is inside (x > x0+cx and
    # y > y0+cy are the outside tests: 0x641341 jg, 0x64134C jle).
    'left-corner': {'seed': 21, 'set': _left((100, 100))},
    # The top-left corner of portrait 1 is inside (x < x0, y < y0 are the
    # outside tests: 0x64132D jl, 0x641338 jl): the first round ends by
    # 0x641341 jg (x > 100), n++ (0x64135A), the pick body runs with n = 1.
    'left-corner-2nd': {'seed': 21, 'set': _left((200, 0))},
    # Second round (portrait 1); member 0 was picked before: invalidated in
    # the tail, v1 FALSE; m_bInactiveRender alone writes field_75A
    # (0x64140A je 0x641417 not taken).
    'left-2nd': {'seed': 21, 'set': _left((220, 20), **{
        'this.m_nLastPicked': 0,
        MAP + 'm_bInactiveRender': 1,
    })},
    # Third round (portrait 2).
    'left-3rd': {'seed': 21, 'set': _left((450, 90))},
    # Above the row of portraits: the first round ends by y < y0 (0x641338
    # jl), the others by x < x0 (0x64132D jl); nobody picked.
    'left-above': {'seed': 21, 'set': _left((20, -8))},
    # Over no portrait (in the gap between 0 and 1): three rounds end by
    # 0x641341 jg, the loop by its guard (0x641362 jge 0x64145D), nPicked
    # stays -1; the old pick 2 is invalidated and un-rendered,
    # SetPickedCharacter(-1).
    'left-none': {'seed': 21, 'set': _left((150, 20), **{'this.m_nLastPicked': 2})},
    # One pixel below the row: outside (0x64134C jle not taken), three
    # rounds, nobody picked.
    'left-out': {'seed': 21, 'set': _left((200, 101), **{'this.m_nLastPicked': 1})},
    # Portrait 0 starts at INT_MAX: x0 + cx wraps to a negative int, so
    # x > x0+cx (0x641341 jg) sends the first round on -- an unsigned
    # compare would find the pointer inside and call GetShare.
    'left-wrap': {'seed': 21, 'set': _left((0x7FFFFFFF, 50), **{
        LEFT + 'GetControl(0x0).m_ptOrigin.0': 0x7FFFFFFF,
    })},
    # The shared sprite is in another area (0x6413D9 jne 0x64141F): no
    # pick, ReleaseShare, break.
    'left-miss': {'seed': 21, 'set': _left((220, 20), miss=True, **{'this.m_nLastPicked': 1})},
    # GetShare rounds for one portrait: SHARED (0x6413B2 je 0x64136A),
    # DENIED (0x6413BA je 0x64136A), then SUCCESS.
    'left-retry': {'seed': 21, 'set': _left((20, 20), answers=(SHARED, DENIED, SUCCESS), **{
        'this.m_nLastPicked': 2,
    })},
    # GetShare answers TIMEOUT: the loop ends without ReleaseShare
    # (0x6413C2 jne 0x64145D), the old pick 2 is un-rendered in the tail.
    'left-fail': {'seed': 21, 'set': _left((220, 20), answers=(TIMEOUT,), **{
        'this.m_nLastPicked': 2,
    })},
    # Party of 0: the loop guard (0x6412F0 jle 0x641461) ends it before any
    # round.
    'left-empty': {'seed': 21, 'set': _left((20, 20), count=0)},

    # Right arm, first round: member 0 is hit (area equal, sub_642C90
    # TRUE): SetPickedCharacter, InvalidateRect, SetRenderCharacter(0, 0)
    # (0x641652), ReleaseShare, break.  Member 1 was picked before: it is
    # invalidated and un-rendered in the tail.
    'right-hit': {'seed': 21, 'set': _right(((SUCCESS,), 'hit'), **{'this.m_nLastPicked': 1})},
    # The same member picked again: the pick part of the tail is skipped.
    'right-hit-same': {'seed': 21, 'set': _right(((SUCCESS,), 'hit'), **{'this.m_nLastPicked': 0})},
    # Second member: member 0's sprite is in another area (0x6415B4 jne
    # 0x6415CF, no sub_642C90 call), it is released, member 1 is hit.
    'right-2nd': {'seed': 21, 'set': _right(((SUCCESS,), 'area'), ((SUCCESS,), 'hit'), **{
        'this.m_nLastPicked': 0,
    })},
    # Second member: sub_642C90 FALSE for member 0 (0x6415CD jne 0x64162A not
    # taken), it is released, member 1 is hit.
    'right-2nd-sub': {'seed': 21, 'set': _right(((SUCCESS,), 'sub'), ((SUCCESS,), 'hit'))},
    # Third member.
    'right-3rd': {'seed': 21, 'set': _right(
        ((SUCCESS,), 'sub'), ((SUCCESS,), 'sub'), ((SUCCESS,), 'hit'))},
    # GetShare rounds for member 0: SHARED, SHARED, DENIED, SUCCESS
    # (0x64158B..0x6415A1), then it is hit.
    'right-retry': {'seed': 21, 'set': _right(((SHARED, SHARED, DENIED, SUCCESS), 'hit'), **{
        'this.m_nLastPicked': 1,
    })},
    # Nobody hit: three members released, the loop ends by its guard
    # (0x64161F jl 0x641549 not taken).
    'right-none': {'seed': 21, 'set': _right(
        ((SUCCESS,), 'sub'), ((SUCCESS,), 'sub'), ((SUCCESS,), 'sub'), **{'this.m_nLastPicked': 0})},
    # GetShare answers BAD_INDEX for the second member: the loop ends
    # without ReleaseShare (0x6415A1 jne 0x641465) after member 0 was
    # released.
    'right-fail': {'seed': 21, 'set': _right(
        ((SUCCESS,), 'sub'), ((BAD_INDEX,), 'break'), **{'this.m_nLastPicked': 2})},
    # Party of 0: the loop guard (0x64153C jle 0x641465) ends it before any
    # round.
    'right-empty': {'seed': 21, 'set': _right(count=0)},
}


def build(side, inp, pe, addrs, ctx):
    return world.build(CASE, side, inp, pe, addrs, ctx)
