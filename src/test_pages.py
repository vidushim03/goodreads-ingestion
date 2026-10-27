
from transform import parse_pages

test_values = [
    "320",
    "1 page",
    "1page",
    "250 pages",
    "12-15 pages",
    "",
    None,
]

for value in test_values:
    print(f"{value!r} -> {parse_pages(value)}")
