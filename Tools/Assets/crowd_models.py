"""Keep artist folders, atlas numbers and runtime model IDs in the same order."""

def adult_folders(root):
    adults = root / "Assets" / "Avatars" / "Adults"
    for name in ("Female_Adult_01", "Female_Adult_04", "Female_Adult_10",
                 "Male_Adult_01", "Male_Adult_06", "Male_Adult_14",
                 "Female_Adult_08", "Male_Adult_17"):
        yield adults / name
