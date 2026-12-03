"""Implementation of Minesweeper for Rhino."""
#! python3

import random
from collections.abc import Iterable
from dataclasses import dataclass
from itertools import product

import rhinoscriptsyntax as rs

DIFFICULTY_LEVELS = {"Easy": (8, 10), "Medium": (16, 40), "Hard": (24, 99)}


@dataclass
class _BoardCell:
    data: int = 0  # -1 used for mines
    opened: bool = False
    rhino_uuid: str = None  # type: ignore


class Minesweeper:
    def __init__(
        self, dimension: int = 8, mines: int = 10, scale: float = 10
    ) -> None:
        self._dimension = dimension
        self._mines = mines
        self._scale = scale

        self._board = {}

    @staticmethod
    def _cells_around(coords: tuple[int, int], dimension: int) -> Iterable:
        """Returns the coordinates around the given coordinates."""
        return product(
            range(max(coords[0] - 1, 0), min(coords[0] + 2, dimension)),
            range(max(coords[1] - 1, 0), min(coords[1] + 2, dimension)),
        )

    def _is_game_finished(self) -> bool:
        """Check if the game is finished."""
        return all(c.opened for c in self._board.values())

    def _select_difficulty(self) -> None:
        """UI for difficulty level selection."""
        self._dimension, self._mines = DIFFICULTY_LEVELS[
            rs.ListBox(
                list(DIFFICULTY_LEVELS.keys()),
                "Select difficulty:",
                "Rhino Minesweeper",
            )
        ]

    def _draw_board(self) -> None:
        """Draw a new game board in Rhino."""
        rs.EnableRedraw(False)
        for i, j in product(range(self._dimension), repeat=2):
            x = i * self._scale + self._scale / 2
            y = j * self._scale + self._scale / 2
            textdot_id = rs.AddTextDot("", (x, y, 0))
            self._board[(i, j)].rhino_uuid = textdot_id
        rs.EnableRedraw(True)

    def _create_board(self) -> None:
        """Create a new board."""
        self._board = {
            coords: _BoardCell()
            for coords in product(range(self._dimension), repeat=2)
        }

        # Create mines
        mines_coords = random.sample(
            list(self._board.keys()), k=self._dimension**2
        )[: self._mines]
        for coord in mines_coords:
            self._board[coord].data = -1
            self._board[coord].opened = True

        # Update board values
        for i, j in mines_coords:
            for x, y in self._cells_around((i, j), self._dimension):
                if self._board[(x, y)].data != -1:
                    self._board[(x, y)].data += 1

        # Draw board
        self._draw_board()

    def _auto_open(self, cell_coords: tuple[int, int]) -> None:
        """Recursively open the cells that are not adjacent to mines."""
        for i, j in self._cells_around(cell_coords, self._dimension):
            if self._board[(i, j)].opened:
                continue
            if self._board[(i, j)].data == 0:
                self._board[(i, j)].opened = True
                rs.DeleteObject(self._board[(i, j)].rhino_uuid)
                self._board[(i, j)].rhino_uuid = None  # type: ignore
                self._auto_open((i, j))
            else:
                self._board[(i, j)].opened = True
                rs.TextDotText(
                    self._board[(i, j)].rhino_uuid,
                    str(self._board[(i, j)].data),
                )

    def _destroy_board(self, source_coords: tuple[int, int]) -> None:
        """Visual effect of the destruction of the game board."""
        max_dist = self._scale * 4
        source_pt = rs.TextDotPoint(self._board[source_coords].rhino_uuid)
        rs.EnableRedraw(False)
        for i, j in product(range(self._dimension), repeat=2):
            if self._board[(i, j)].rhino_uuid is None:
                continue
            pt = rs.TextDotPoint(self._board[(i, j)].rhino_uuid)
            dist = rs.Distance(source_pt, pt)
            if dist < max_dist:
                dist = (max_dist - dist) / (max_dist / 1.5)
                vect = rs.VectorScale(rs.VectorCreate(pt, source_pt), dist)
                rs.MoveObject(self._board[(i, j)].rhino_uuid, vect)
        rs.EnableRedraw(True)

    def _turn(self) -> None:
        """Game turn."""
        textdot_id = rs.GetObject(
            "Select Textdot to open the cell", rs.filter.textdot
        )
        for i, j in product(range(self._dimension), repeat=2):
            if self._board[(i, j)].rhino_uuid == textdot_id:
                break
        else:
            # The selected Textdot is not part of the board.
            return

        rs.EnableRedraw(False)
        if self._board[(i, j)].data == -1:
            rs.TextDotText(textdot_id, "Mine")
            for v in self._board.values():
                v.opened = True
            self._destroy_board((i, j))
            rs.MessageBox("Game over! :(", title="Rhino Minesweeper")
            return
        elif self._board[(i, j)].data == 0:
            self._auto_open((i, j))
        else:
            rs.TextDotText(textdot_id, str(self._board[(i, j)].data))
            self._board[(i, j)].opened = True
        rs.EnableRedraw(True)

        if self._is_game_finished():
            rs.MessageBox("You win!", title="Rhino Minesweeper")

    def start(self) -> None:
        "Starting point of the game."
        self._select_difficulty()
        self._create_board()
        while not self._is_game_finished():
            self._turn()


if __name__ == "__main__":
    minesweeper = Minesweeper()
    minesweeper.start()
