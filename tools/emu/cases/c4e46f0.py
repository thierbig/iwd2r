"""0x4E46F0 CUIControlLabel::SetText, see text_rows.py."""
import text_rows as t

CASE = t.case('label')
build = t.builder('label')

SETS = {
    'one line': {'text': b'Gold', 'width': 80, 'max': 5, 'out': [b'Gold']},
    'other flags': {'text': b'gold', 'width': 80, 'max': 5, 'flags': 0xFEFF, 'out': [b'gold']},
    'five lines': {'text': b'a b c d e', 'width': 10, 'max': 5, 'flags': 0x100, 'out': [b'a', b'b', b'c', b'd', b'e']},
    'fewer than asked': {'text': b'a b', 'width': 65535, 'max': 9, 'flags': 0x101, 'out': [b'a', b'b']},
    'nothing to split': {'text': b'', 'width': 10, 'max': 5, 'out': []},
}
