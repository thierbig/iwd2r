"""0x5422F0 CRuleTables::GetClassDescriptionStringRef: the text about a class.

From the listing 0x5422f0..0x5424dd and the table at 0x5424e0: by class, and
within clerics (0xff8000 of the specialist), monks (0x38), paladins (7) and
wizards (0x7fc0) by the one order or school set; two of them give the class's
own text, -1 for no class.
"""
import accessor
import engine_rows

CASE = engine_rows.case(
    'CRuleTables::GetClassDescriptionStringRef', 0x5422F0, '?GetClassDescriptionStringRef@CRuleTables@@QBEIEI@Z',
    ret='u32', objects={'this': 'CRuleTables'}, args=[('class', 'val'), ('specialist', 'val')])
build = accessor.builder(CASE)
SETS = {'class-%d-%#x' % (c, s): {'class': c, 'specialist': s}
        for c, bits in {**{c: (0, 0x4000) for c in (0, 1, 2, 4, 5, 8, 9, 10, 12, 0x101)},
                        3: [0] + [0x8000 << i for i in range(9)] + [0x18000, 0x1000000, 0x8007, 0x4000],
                        6: (0, 8, 0x10, 0x20, 0x18, 0x40, 0x0F), 7: (0, 1, 2, 4, 3, 8, 0x4001),
                        11: [0] + [0x40 << i for i in range(9)] + [0xC0, 0x8000, 0x8040]}.items() for s in bits}
