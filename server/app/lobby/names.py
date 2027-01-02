def clean_name(raw: str, max_length: int) -> str | None:
    print(f"names.py: Cleaning name: {raw!r}")
    # split() with no argument splits on any run of whitespace and drops the
    # empty pieces at both ends, so joining with one space trims the ends and
    # collapses repeated spaces in one go. The case of the letters is kept.
    print("names.py: Trimming and collapsing the spaces")
    cleaned = " ".join(raw.split())

    # Rule 1: only ASCII letters, ASCII digits, spaces, hyphens and
    # underscores. isalnum() alone is not enough, because it is also True for
    # letters like "ë", so isascii() is checked as well.
    for character in cleaned:
        if character in " -_":
            continue
        if character.isascii() and character.isalnum():
            continue
        print(f"names.py: Refusing name with a disallowed character: {cleaned!r}")
        return None

    # Rule 2: the length is checked after cleaning, so extra spaces around a
    # short name do not count against it.
    if len(cleaned) > max_length:
        print(f"names.py: Refusing name longer than {max_length}: {cleaned!r}")
        return None

    # Rule 3: at least one letter or digit. This also refuses an empty name,
    # and a name made only of spaces, hyphens and underscores.
    if not any(character.isalnum() for character in cleaned):
        print(f"names.py: Refusing name with no letter or digit: {cleaned!r}")
        return None

    print(f"names.py: Accepting the cleaned name: {cleaned!r}")
    return cleaned
