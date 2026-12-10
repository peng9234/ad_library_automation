"""Native schematic artwork and pin anchors in integer mils."""

from __future__ import annotations

from collections import Counter
from dataclasses import dataclass
from math import cos, radians, sin
import re

from .schema import GraphicTemplate, Side, SymbolPin

GRAPHIC_LINE_COLOR_BGR = 8388608
GRAPHIC_FILL_COLOR_BGR = 11599871
Point = tuple[int, int]
GraphicBounds = tuple[float, float, float, float]  # left, bottom, right, top


@dataclass(frozen=True)
class SymbolLine:
    part_id: int
    x1_mil: int
    y1_mil: int
    x2_mil: int
    y2_mil: int
    line_width: int = 1
    color_bgr: int = GRAPHIC_LINE_COLOR_BGR


@dataclass(frozen=True)
class SymbolArc:
    part_id: int
    cx_mil: int
    cy_mil: int
    radius_mil: int
    start_deg: int
    end_deg: int
    line_width: int = 1
    color_bgr: int = GRAPHIC_LINE_COLOR_BGR


@dataclass(frozen=True)
class SymbolEllipse:
    part_id: int
    cx_mil: int
    cy_mil: int
    rx_mil: int
    ry_mil: int
    line_width: int = 1
    color_bgr: int = GRAPHIC_LINE_COLOR_BGR
    area_color_bgr: int = GRAPHIC_FILL_COLOR_BGR
    is_solid: bool = False


@dataclass(frozen=True)
class SymbolPolygon:
    part_id: int
    points_mil: tuple[Point, ...]
    line_width: int = 1
    color_bgr: int = GRAPHIC_LINE_COLOR_BGR
    area_color_bgr: int = GRAPHIC_FILL_COLOR_BGR
    is_solid: bool = True


SymbolGraphic = SymbolLine | SymbolArc | SymbolEllipse | SymbolPolygon


def point_bounds(points: tuple[tuple[float, float], ...]) -> GraphicBounds:
    xs, ys = zip(*points, strict=True)
    return min(xs), min(ys), max(xs), max(ys)


def union_bounds(boxes: list[GraphicBounds]) -> GraphicBounds:
    left, bottom, right, top = zip(*boxes, strict=True)
    return min(left), min(bottom), max(right), max(top)


def arc_bounds(cx: float, cy: float, radius: float, start: float, end: float) -> GraphicBounds:
    cardinal = {0: (1, 0), 90: (0, 1), 180: (-1, 0), 270: (0, -1)}
    sweep = 360 if abs(end - start) >= 360 else (end - start) % 360
    angles = {start % 360, end % 360}
    angles.update(angle for angle in cardinal if (angle - start) % 360 <= sweep)
    directions = [cardinal[angle] if angle in cardinal
                  else (cos(radians(angle)), sin(radians(angle))) for angle in angles]
    return point_bounds(tuple((cx + radius * dx, cy + radius * dy) for dx, dy in directions))


def graphic_bounds(graphic: SymbolGraphic) -> GraphicBounds:
    match graphic:
        case SymbolLine(_, x1, y1, x2, y2):
            return point_bounds(((x1, y1), (x2, y2)))
        case SymbolArc(_, cx, cy, radius, start, end):
            return arc_bounds(cx, cy, radius, start, end)
        case SymbolEllipse(_, cx, cy, rx, ry):
            return cx - rx, cy - ry, cx + rx, cy + ry
        case SymbolPolygon(_, points):
            return point_bounds(points)


_TWO_PIN_SIDES = {"left": 1, "right": 1}
_ANODE = {"A", "ANODE", "+"}
_CATHODE = {"K", "CATHODE", "CAT", "-"}
_POSITIVE = _ANODE | {"POS", "P"}
_FET_ROLES = {"G": "G", "GATE": "G", "D": "D", "DRAIN": "D", "S": "S", "SOURCE": "S"}
_BJT_ROLES = {"B": "B", "BASE": "B", "C": "C", "COLLECTOR": "C", "E": "E", "EMITTER": "E"}
_DIODE_TEMPLATES = {"diode", "diode_schottky", "diode_zener", "tvs_uni", "diode_led"}
_SWITCH_TEMPLATES = {"switch_spst_2p", "switch_tact_4p", "switch_dip_2p", "switch_dip_4p", "switch_dpdt_6p"}


def _role_name(pin: SymbolPin) -> str:
    return re.sub(r"[0-9]+$", "", pin.name.upper())


class _GraphicPart:
    def __init__(self, template: GraphicTemplate, part_id: int, pins: list[SymbolPin]):
        self.template = template
        self.part_id = part_id
        self.pins = pins
        self.by_side: dict[Side, list[SymbolPin]] = {}
        for pin in pins:
            self.by_side.setdefault(pin.side, []).append(pin)
        self.anchors: dict[Side, tuple[Point, ...]] = {}
        self.graphics: list[SymbolGraphic] = []

    def invalid(self, detail: str) -> ValueError:
        return ValueError(f"{self.template} part {self.part_id}: {detail}")

    def require_sides(self, sides: dict[Side, int]) -> None:
        counts = {side: len(pins) for side, pins in self.by_side.items()}
        if counts != sides:
            raise self.invalid(f"expected pin counts by side {sides}, got {counts}")

    def horizontal_anchors(self, left: tuple[int, ...], right: tuple[int, ...]) -> None:
        self.anchors.update(left=tuple((-100, y) for y in left), right=tuple((100, y) for y in right))

    def line(self, start: Point, end: Point, *, width: int = 1) -> None:
        self.graphics.append(SymbolLine(self.part_id, *start, *end, line_width=width))

    def path(self, *points: Point, width: int = 1) -> None:
        for start, end in zip(points, points[1:]):
            self.line(start, end, width=width)

    def arc(self, center: Point, radius: int, start: int, end: int, *, width: int = 1) -> None:
        self.graphics.append(SymbolArc(self.part_id, *center, radius, start, end, line_width=width))

    def circle(self, center: Point, radius: int, *, dark: bool = False) -> None:
        fill = GRAPHIC_LINE_COLOR_BGR if dark else GRAPHIC_FILL_COLOR_BGR
        width = 0 if dark else 1
        self.graphics.append(SymbolEllipse(self.part_id, *center, radius, radius, line_width=width,
                                           area_color_bgr=fill, is_solid=True))

    def polygon(self, *points: Point, dark: bool = False) -> None:
        fill = GRAPHIC_LINE_COLOR_BGR if dark else GRAPHIC_FILL_COLOR_BGR
        width = 0 if dark else 1
        self.graphics.append(SymbolPolygon(self.part_id, points, line_width=width, area_color_bgr=fill))

    def box(self, left: int, bottom: int, right: int, top: int) -> None:
        self.polygon((left, bottom), (right, bottom), (right, top), (left, top))

    def horizontal_leads(self, inner_x: int) -> None:
        self.line((-100, 0), (-inner_x, 0))
        self.line((inner_x, 0), (100, 0))

    def cathode_direction(self) -> int:
        directions = set()
        for pin in self.pins:
            side = -1 if pin.side == "left" else 1
            name = _role_name(pin)
            if name in _CATHODE:
                directions.add(side)
            if name in _ANODE:
                directions.add(-side)
        if len(directions) != 1:
            raise self.invalid("pin names must identify an unambiguous anode or cathode side")
        return directions.pop()

    def cathode_bar(self, x: int, direction: int, kind: str, height: int = 55) -> None:
        self.line((x, -height), (x, height), width=1)
        if kind == "diode_schottky":
            self.path((x, 55), (x - direction * 20, 55), (x - direction * 20, 35), width=1)
            self.path((x, -55), (x + direction * 20, -55), (x + direction * 20, -35), width=1)
        elif kind == "diode_zener":
            self.line((x, 55), (x - direction * 22, 72), width=1)
            self.line((x, -55), (x + direction * 22, -72), width=1)
        elif kind == "tvs_uni":
            self.line((x, height), (x - direction * 25, height + 20), width=1)
            self.line((x, -height), (x + direction * 25, -height - 20), width=1)

    def diode(self, direction: int, kind: str) -> None:
        x = 55 * direction
        self.polygon((-x, -55), (-x, 55), (x, 0))
        self.horizontal_leads(55)
        self.cathode_bar(x, direction, kind)
        if kind == "diode_led":
            for offset in (-36, 0):
                self.line((offset, 56), (offset + 26, 82))
                self.polygon((offset + 38, 95), (offset + 30, 74), (offset + 17, 87), dark=True)

    def schottky_series(self) -> None:
        self.require_sides({"left": 1, "right": 1, "bottom": 1})
        roles = {side: _role_name(pins[0]) for side, pins in self.by_side.items()}
        if roles["left"] not in _ANODE or roles["right"] not in _CATHODE or roles["bottom"] != "MID":
            raise self.invalid("expected anode on the left, cathode on the right and MID at the bottom")
        self.anchors.update(left=((-200, 0),), right=((200, 0),), bottom=((0, -100),))
        for center in (-100, 100):
            anode_x, cathode_x = center - 55, center + 55
            self.line((center - 100, 0), (anode_x, 0))
            self.polygon((anode_x, -55), (anode_x, 55), (cathode_x, 0))
            self.cathode_bar(cathode_x, 1, "diode_schottky")
            self.line((cathode_x, 0), (center + 100, 0))
        self.line((0, 0), (0, -100))
        self.circle((0, 0), 8, dark=True)

    def passive(self) -> None:
        kind = self.template
        if kind == "inductor":
            for x in (-75, -25, 25, 75):
                self.arc((x, 0), 25, 0, 180, width=1)
        elif kind in {"capacitor", "capacitor_polarized"}:
            self.capacitor()
        elif kind == "ferrite_bead":
            self.box(-70, -35, 70, 35)
            self.horizontal_leads(70)
            self.line((-45, -35), (45, 35), width=1)
        else:
            fuse = kind in {"fuse", "fuse_ptc"}
            height = 30 if fuse else 25
            self.box(-70, -height, 70, height)
            if fuse:
                self.line((-100, 0), (100, 0))
            else:
                self.horizontal_leads(70)
            if kind in {"resistor_ntc", "fuse_ptc"}:
                self.path((-65, -55), (-45, -55), (55, 55))

    def capacitor(self) -> None:
        if self.template == "capacitor":
            self.horizontal_leads(20)
            for x in (-20, 20):
                self.line((x, -60), (x, 60), width=1)
            return
        positive_pins = [pin for pin in self.pins if _role_name(pin) in _POSITIVE]
        if len(positive_pins) > 1:
            raise self.invalid("pin names identify two positive terminals")
        sign = 1 if positive_pins and positive_pins[0].side == "right" else -1
        self.line((sign * 20, -60), (sign * 20, 60), width=1)
        self.line((sign * 100, 0), (sign * 20, 0))
        self.line((-sign * 100, 0), (-sign * 15, 0))
        start, end = (120, 240) if sign < 0 else (300, 60)
        self.arc((-sign * 70, 0), 55, start, end, width=1)
        self.line((sign * 55 - 15, 45), (sign * 55 + 15, 45))
        self.line((sign * 55, 30), (sign * 55, 60))

    def crystal(self) -> None:
        four_pin = self.template == "crystal_4p"
        self.require_sides(_TWO_PIN_SIDES | ({"bottom": 2} if four_pin else {}))
        self.horizontal_anchors((0,), (0,))
        self.box(-25, -50, 25, 50)
        for x in (-50, 50):
            self.line((x, -40), (x, 40), width=1)
        self.horizontal_leads(50)
        if four_pin:
            self.anchors["bottom"] = ((-100, -100), (100, -100))
            self.path((-100, -100), (-100, -75), (100, -75), (100, -100))

    def tvs(self) -> None:
        if self.template == "tvs_bi":
            self.require_sides(_TWO_PIN_SIDES)
            self.horizontal_anchors((0,), (0,))
            for x in (-70, 70):
                self.polygon((x, -45), (x, 45), (0, 0))
            self.horizontal_leads(70)
            self.cathode_bar(0, 1, "diode", height=50)
            self.line((0, 50), (-20, 70), width=1)
            self.line((0, -50), (20, -70), width=1)
        elif self.template == "tvs_uni_3p":
            counts = Counter(pin.side for pin in self.pins)
            if set(counts) != {"left", "right"} or sorted(counts.values()) != [1, 2]:
                raise self.invalid("expected two cathodes on one side and one anode on the other")
            direction = self.cathode_direction()
            cathode_side = "left" if direction < 0 else "right"
            if counts[cathode_side] != 2:
                raise self.invalid("the identified cathode side needs two pins")
            self.horizontal_anchors((100, -100) if direction < 0 else (0,),
                                    (100, -100) if direction > 0 else (0,))
            self.diode(direction, "tvs_uni")
            x = direction * 100
            self.line((x, -100), (x, 100))
            self.circle((x, 0), 8, dark=True)
        else:
            self.require_sides({"left": 1, "right": 1, "bottom": 1})
            self.horizontal_anchors((0,), (0,))
            self.anchors["bottom"] = ((0, -100),)
            for direction in (-1, 1):
                x = 65 * direction
                self.polygon((0, -45), (0, 45), (x, 0))
                self.cathode_bar(x, direction, "tvs_uni")
                self.line((x, 0), (direction * 100, 0))
            self.line((0, 0), (0, -100))
            self.circle((0, 0), 8, dark=True)

    def bjt(self) -> None:
        self.require_sides({"left": 1, "top": 1, "bottom": 1})
        roles = {side: _BJT_ROLES.get(_role_name(pins[0])) for side, pins in self.by_side.items()}
        if roles["left"] != "B" or {roles["top"], roles["bottom"]} != {"C", "E"}:
            raise self.invalid("expected B on the left and C/E on the top and bottom")
        self.anchors.update(left=((-100, 0),), top=((0, 100),), bottom=((0, -100),))
        self.circle((0, 0), 100)
        self.line((-100, 0), (-40, 0))
        self.line((-40, -50), (-40, 50), width=1)
        for y in (-1, 1):
            self.path((-40, y * 22), (0, y * 62), (0, y * 100))
        y = 1 if roles["top"] == "E" else -1
        arrow = ((-4, y * 58), (-25, y * 49), (-13, y * 37)) if self.template == "bjt_npn" else (
            (-34, y * 28), (-13, y * 37), (-25, y * 49))
        self.polygon(*arrow, dark=True)

    def mosfet(self) -> None:
        if set(self.by_side) != {"left", "top", "bottom"}:
            raise self.invalid("expected G on the left, with D and S on opposite vertical sides")
        roles = {side: {_FET_ROLES.get(_role_name(pin)) for pin in pins}
                 for side, pins in self.by_side.items()}
        if (len(self.by_side["left"]) != 1 or roles["left"] != {"G"}
                or {frozenset(roles["top"]), frozenset(roles["bottom"])} != {frozenset({"D"}), frozenset({"S"})}):
            raise self.invalid("expected one G on the left and a single terminal role per vertical side")
        self.anchors["left"] = ((-100, 0),)
        self.circle((0, 0), 100)
        self.line((-100, 0), (-56, 0))
        self.line((-56, -46), (-56, 46), width=1)
        for low, high in ((32, 54), (-11, 11), (-54, -32)):
            self.line((-32, low), (-32, high), width=1)
        for side, sign in (("top", 1), ("bottom", -1)):
            pins = self.by_side[side]
            count = len(pins)
            # Group repeated terminals before assigning bus positions.
            group_order = {group: i for i, group in enumerate(dict.fromkeys(pin.group for pin in pins))}
            pins.sort(key=lambda pin: group_order[pin.group])
            xs = [(i - count // 2) * 100 for i in range(count)]
            y = sign * 100
            self.anchors[side] = tuple((x, y) for x in xs)
            self.path((-32, sign * 42), (0, sign * 42), (0, y))
            if count > 1:
                self.line((xs[0], y), (xs[-1], y))
                self.circle((0, y), 6, dark=True)
        source = 1 if roles["top"] == {"S"} else -1
        n_channel = self.template == "mosfet_n"
        self.path((-32, 0), (0, 0), (0, source * 42))
        arrow = ((-30, 0), (-10, -8), (-10, 8)) if n_channel else ((-4, 0), (-24, -8), (-24, 8))
        self.polygon(*arrow, dark=True)
        # Leave the diode symbol in series with its leads.
        direction = -source if n_channel else source
        self.path((0, -direction * 42), (50, -direction * 42), (50, -direction * 18))
        self.path((0, direction * 42), (50, direction * 42), (50, direction * 18))
        self.polygon((34, -direction * 18), (66, -direction * 18), (50, direction * 18))
        self.line((34, direction * 18), (66, direction * 18), width=1)
        for y in (-42, 42):
            self.circle((0, y), 6, dark=True)

    def tactile(self) -> None:
        self.require_sides({"left": 2, "right": 2})
        self.horizontal_anchors((100, -100), (100, -100))
        left, right = ([pin.group for pin in self.by_side[side]] for side in ("left", "right"))
        vertical = left[0] and right[0] and left[0] != right[0] and left[0] == left[1] and right[0] == right[1]
        if vertical:
            for sign in (-1, 1):
                x = sign * 100
                self.line((x, -100), (x, 100))
                self.line((x, 0), (sign * 60, 0))
                self.circle((x, 0), 8, dark=True)
                self.circle((sign * 50, 0), 10)
            self.line((-42, 6), (48, 42), width=1)
            self.line((0, 23), (0, 75))
            self.line((-35, 75), (35, 75), width=1)
        else:
            for y in (-100, 100):
                self.line((-100, y), (100, y))
                self.line((0, y), (0, 55 if y > 0 else -55))
                self.circle((0, y), 8, dark=True)
                self.circle((0, 45 if y > 0 else -45), 10)
            self.line((0, -35), (35, 42), width=1)
            self.line((18, 5), (65, 5))
            self.line((65, -30), (65, 40), width=1)

    def switch(self) -> None:
        if self.template == "switch_spst_2p":
            self.require_sides(_TWO_PIN_SIDES)
            self.horizontal_anchors((0,), (0,))
            self.horizontal_leads(65)
            for x in (-55, 55):
                self.circle((x, 0), 12)
            self.line((-44, 6), (52, 48), width=1)
        elif self.template == "switch_tact_4p":
            self.tactile()
        elif self.template in {"switch_dip_2p", "switch_dip_4p"}:
            rows = (100, -100) if self.template == "switch_dip_2p" else (200, 100, 0, -100)
            self.require_sides({"left": len(rows), "right": len(rows)})
            self.horizontal_anchors(rows, rows)
            self.box(-80, rows[-1] - 50, 80, rows[0] + 50)
            for y in rows:
                self.line((-100, y), (-55, y))
                self.line((55, y), (100, y))
                self.circle((-45, y), 10)
                self.circle((45, y), 10)
                self.line((-36, y + 5), (40, y + 32), width=1)
        else:
            self.require_sides({"left": 2, "right": 4})
            self.horizontal_anchors((200, -100), (200, 100, -100, -200))
            self.box(-80, -250, 80, 250)
            for nc_y in (200, -100):
                self.line((-100, nc_y), (-60, nc_y))
                self.circle((-50, nc_y), 10)
                for y in (nc_y, nc_y - 100):
                    self.line((60, y), (100, y))
                    self.circle((50, y), 10)
                self.line((-40, nc_y), (40, nc_y), width=1)
            for high, low in ((190, 150), (120, 80), (50, 10), (-20, -60), (-80, -100)):
                self.line((0, high), (0, low))


def resolve_graphic_part(
    template: GraphicTemplate, part_id: int, pins: list[SymbolPin],
) -> tuple[tuple[SymbolGraphic, ...], list[tuple[SymbolPin, Point]]]:
    part = _GraphicPart(template, part_id, pins)
    if template in _SWITCH_TEMPLATES:
        part.switch()
    elif template in {"crystal_2p", "crystal_4p"}:
        part.crystal()
    elif template in {"tvs_bi", "tvs_uni_3p", "tvs_dual_ca"}:
        part.tvs()
    elif template == "diode_schottky_series":
        part.schottky_series()
    elif template in {"bjt_npn", "bjt_pnp"}:
        part.bjt()
    elif template in {"mosfet_n", "mosfet_p"}:
        part.mosfet()
    else:
        part.require_sides(_TWO_PIN_SIDES)
        part.horizontal_anchors((0,), (0,))
        if template in _DIODE_TEMPLATES:
            part.diode(part.cathode_direction(), template)
        else:
            part.passive()
    placed = [(pin, point) for side, points in part.anchors.items()
              for pin, point in zip(part.by_side[side], points, strict=True)]
    return tuple(part.graphics), placed
