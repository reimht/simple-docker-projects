import importlib.util
import pathlib
import unittest

path = pathlib.Path(__file__).resolve().parents[1] / "example" / "game.py"
spec = importlib.util.spec_from_file_location("game", path)
game = importlib.util.module_from_spec(spec)
spec.loader.exec_module(game)


class MovementTest(unittest.TestCase):
    def test_directions_and_other_keys(self):
        for key, expected in ((game.LEFT, (32, 40)), (game.RIGHT, (48, 40)),
                              (game.UP, (40, 32)), (game.DOWN, (40, 48)), (1, (40, 40))):
            with self.subTest(key=key):
                self.assertEqual(game.move(40, 40, key), expected)

    def test_screen_edges(self):
        self.assertEqual(game.move(0, 0, game.LEFT), (0, 0))
        self.assertEqual(game.move(0, 0, game.UP), (0, 0))
        self.assertEqual(game.move(148, 116, game.RIGHT), (148, 116))
        self.assertEqual(game.move(148, 116, game.DOWN), (148, 116))


if __name__ == "__main__":
    unittest.main()
