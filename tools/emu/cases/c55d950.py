"""0x55D950 CGameAnimationType84EEB8::Render, in a made-up world (tools/emu/world.py).

Nine sets, one per steering point of the render arm: the m_bRender == 0
early return past the two asserts (0x55d97a pInfinity && pVidMode,
0x55d99d m_currentVidCell), the FXPREP_CLEARFILL pick when
m_currentVidCellShadow is NULL and m_visualEffect field_1/2/3 are all
clear against FXPREP_COPYFROMBACK (0x55d9f3..0x55da07), the failed
FXLock (0x55da5e answered 0 - everything after it is skipped), the
SetTintColor pick on m_visualEffect.field_0 (0x55da82), the shadow
FXRender on m_currentVidCellShadow != NULL (0x55daa9), the translucent
FXRender on field_3 against the 0-transparency arm (0x55daee,
m_nTransValue against 0), and both FXUnlock arms (0x55db85, bFadeOut
picks &rFXRect with ptPos + ptReference against NULL with CPoint(0, 0)),
plus both assert guards as EQUAL(assert) sets: pInfinity NULL
(0x55d95f -> UtilAssert 0x106) and m_currentVidCell NULL (0x55d98a ->
0x107).  The only blocks left after those are the add esp,0x10
fall-throughs behind the terminating UtilAssert calls (0x55d97f,
0x55d9a2), which no set can reach while the harness stops the machine
at the assert on both sides.
Rewritten from the pre-world.py self-built format: search() drives both
sides through world.build and never calls the case's own build(), so
the old hand-built stub sets live on here as {'seed', 'set'} pins.
"""
import world

CASE = world.case(0x55D950, 624, 'CGameAnimationType84EEB8', 'CGameAnimationType84EEB8::Render', clean=True)

SETS = {
    # 0x55d9a2: m_bRender == 0 -> return right after the asserts
    'render-off': {'seed': 5, 'set': {'this.m_bRender': 0}},
    # CLEARFILL (shadow NULL, field_1/2/3 clear), SetTintColor on field_0,
    # no shadow render, bFadeOut set -> FXUnlock(dwFlags, &rFXRect, ptPos + ptReference)
    'clearfill-tint-fadeout': {'seed': 11, 'set': {'this.m_bRender': 1, 'this.m_currentVidCellShadow': 0,
                                                   'this.m_visualEffect.field_0': 1,
                                                   'this.m_visualEffect.field_1': 0,
                                                   'this.m_visualEffect.field_2': 0,
                                                   'this.m_visualEffect.field_3': 0,
                                                   'FXLock#0.ret': 1, 'arg10': 1}},
    # COPYFROMBACK via the drawn non-NULL shadow; tint; shadow FXRender;
    # field_3 clear -> main FXRender with 0; bFadeOut clear -> FXUnlock(dwFlags, NULL, CPoint(0, 0))
    'shadow-tint-fade0': {'seed': 12, 'set': {'this.m_bRender': 1,
                                              'this.m_visualEffect.field_0': 1,
                                              'this.m_visualEffect.field_1': 1,
                                              'this.m_visualEffect.field_2': 0,
                                              'this.m_visualEffect.field_3': 0,
                                              'FXLock#0.ret': 1, 'arg10': 0}},
    # COPYFROMBACK through field_1 alone (0x55d9fd), no tint (field_0 clear),
    # no shadow render, no translucent arm, fade arm NULL
    'copyfromback-field1-notint': {'seed': 13, 'set': {'this.m_bRender': 1, 'this.m_currentVidCellShadow': 0,
                                                       'this.m_visualEffect.field_0': 0,
                                                       'this.m_visualEffect.field_1': 1,
                                                       'this.m_visualEffect.field_2': 0,
                                                       'this.m_visualEffect.field_3': 0,
                                                       'FXLock#0.ret': 1, 'arg10': 0}},
    # CLEARFILL, field_3 set -> main FXRender takes m_nTransValue (77), no tint, fade NULL
    'translucent-fade0': {'seed': 14, 'set': {'this.m_bRender': 1, 'this.m_currentVidCellShadow': 0,
                                              'this.m_visualEffect.field_0': 0,
                                              'this.m_visualEffect.field_1': 0,
                                              'this.m_visualEffect.field_2': 0,
                                              'this.m_visualEffect.field_3': 1,
                                              'this.m_visualEffect.m_nTransValue': 77,
                                              'FXLock#0.ret': 1, 'arg10': 0}},
    # 0x55da5e: FXLock answered 0 -> the whole render arm after it is skipped
    'fxlock-fail': {'seed': 15, 'set': {'this.m_bRender': 1, 'this.m_currentVidCellShadow': 0,
                                        'this.m_visualEffect.field_1': 0,
                                        'this.m_visualEffect.field_2': 0,
                                        'this.m_visualEffect.field_3': 0,
                                        'FXLock#0.ret': 0}},
    # CLEARFILL + tint + translucent with the most positive m_nTransValue, fade NULL
    'clearfill-tint-trans-positive': {'seed': 16, 'set': {'this.m_bRender': 1, 'this.m_currentVidCellShadow': 0,
                                                          'this.m_visualEffect.field_0': 1,
                                                          'this.m_visualEffect.field_1': 0,
                                                          'this.m_visualEffect.field_2': 0,
                                                          'this.m_visualEffect.field_3': 1,
                                                          'this.m_visualEffect.m_nTransValue': 2147483647,
                                                          'FXLock#0.ret': 1, 'arg10': 0}},
    # shadow render + both field_2 and field_3 set + SetTintColor(0) + fade NULL
    'shadow-field2-field3-tint0': {'seed': 17, 'set': {'this.m_bRender': 1,
                                                       'this.m_visualEffect.field_0': 1,
                                                       'this.m_visualEffect.field_1': 0,
                                                       'this.m_visualEffect.field_2': 1,
                                                       'this.m_visualEffect.field_3': 1,
                                                       'this.m_visualEffect.m_nTransValue': 77,
                                                       'FXLock#0.ret': 1, 'arg7': 0, 'arg10': 0}},
    # extremes on every scalar the arm forwards: nSurface, dwRenderFlags,
    # rgbTintColor, bDithered clear, bFadeOut set, negative posZ, full
    # transparency byte, all-ones m_dwFlags
    'edges': {'seed': 18, 'set': {'this.m_bRender': 1,
                                  'this.m_visualEffect.field_0': 1,
                                  'this.m_visualEffect.field_1': 1,
                                  'this.m_visualEffect.field_2': 0,
                                  'this.m_visualEffect.field_3': 1,
                                  'this.m_visualEffect.m_nTransValue': 2147483647,
                                  'this.m_visualEffect.m_dwFlags': 4294967295,
                                  'FXLock#0.ret': 1, 'arg2': 2147483647, 'arg6': 4294967295,
                                  'arg7': 4294967295, 'arg9': 0, 'arg10': 1,
                                  'arg11': 4294934528, 'arg12': 255}},
    # 0x55d95f: pInfinity NULL -> the combined assert fires (UtilAssert 0x106)
    'null-infinity': {'seed': 19, 'set': {'arg0': 0}},
    # 0x55d98a: m_currentVidCell NULL -> the second assert fires (0x107)
    'null-vidcell': {'seed': 20, 'set': {'this.m_currentVidCell': 0}},
}


def build(side, inp, pe, addrs, ctx):
    return world.build(CASE, side, inp, pe, addrs, ctx)
