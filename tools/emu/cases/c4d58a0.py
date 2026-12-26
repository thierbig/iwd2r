"""0x4D58A0 CUIControlButton::SetText, see text_rows.py."""
import text_rows as t

CASE = t.case('button')
build = t.builder('button')

SETS = {
    # a text all in lower case is shown in upper case, any other as it is
    'lower': {'text': b'cancel', 'width': 100, 'max': 3, 'out': [b'CANCEL']},
    'mixed': {'text': b'Done', 'width': 100, 'max': 3, 'out': [b'Done']},
    'keep case': {'text': b'done', 'width': 100, 'max': 3, 'flags': 0x20, 'out': [b'done']},
    'other flags': {'text': b'done', 'width': 100, 'max': 3, 'flags': 0xDF, 'out': [b'done']},
    'three lines': {'text': b'a b c', 'width': 30, 'max': 3, 'many': 0x100, 'out': [b'a', b'b', b'c']},
    'fewer than asked': {'text': b'a b c', 'width': 30, 'max': 8, 'many': 0x1FF, 'out': [b'a b', b'c']},
    'one line': {'text': b'a b c', 'width': 30, 'max': 3, 'many': 0xFEFF, 'out': [b'a b c']},
    'double size': {'text': b'x', 'width': 200, 'max': 2, 'double': 1, 'many': 0x100, 'out': [b'X']},
    'double size one line': {'text': b'x', 'width': 3, 'max': 2, 'double': 7, 'out': [b'X']},
    'nothing to split': {'text': b'', 'width': 50, 'max': 2, 'out': []},
}
