"""Hinge and hydraulic origins shared by the R3D tipper studies."""
from dataclasses import dataclass

from box_body import pivots, SIDE_RIBS

SEAT = 1.405
TOP = ("TopBed", "TopLeft", "TopRight", "TopRear")


@dataclass(frozen=True)
class Body:
    half: float
    ram: tuple
    stages: int
    ribs: tuple

    @property
    def eye(self):
        return (self.ram[0], 1.532, self.ram[2])

    @property
    def pins(self):
        return {'Rear': (0, SEAT, -self.half+.10), 'Left': (1.17, SEAT, 0), 'Right': (-1.17, SEAT, 0)}

    @property
    def catches(self):
        return {'Rear': (0, 1.584, -self.half-.071), 'Left': (1.271, 1.584, 0), 'Right': (-1.271, 1.584, 0)}

    @property
    def pivots(self):
        return pivots(self.half)

SK30 = Body(4.2, (0, .55, -.45), 4, SIDE_RIBS)
