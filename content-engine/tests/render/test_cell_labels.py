from app.generate.models.scenes.biology import ORGANELLES
from app.render.scenes.biology import CELL_PARTS


def test_every_narrated_language_names_all_seven_cell_parts():
    assert set(CELL_PARTS) == {"hi", "kn", "te", "ta"}
    for names in CELL_PARTS.values():
        assert set(names) == set(ORGANELLES)
        assert all(not n.isascii() for n in names.values())
