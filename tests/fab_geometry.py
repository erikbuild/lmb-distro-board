# ABOUTME: Reads gerber and drill files into plain geometry, in mm with Y pointing up.
# ABOUTME: Also draws that geometry onto a pixel grid to find which copper is connected.

import math
import re
from collections import namedtuple

Stroke = namedtuple("Stroke", "x1 y1 x2 y2 width")
Flash = namedtuple("Flash", "x y width height is_round")
Region = namedtuple("Region", "points")
Hole = namedtuple("Hole", "x y diameter")

ARC_SEGMENTS_PER_TURN = 180


def arc_points(start, end, center, is_clockwise):
    """Returns points along an arc, without its start point."""
    radius = math.dist(start, center)
    first = math.atan2(start[1] - center[1], start[0] - center[0])
    sweep = (math.atan2(end[1] - center[1], end[0] - center[0]) - first) % math.tau or math.tau
    if is_clockwise:
        sweep = (sweep - math.tau) or -math.tau
    count = max(1, math.ceil(abs(sweep) / math.tau * ARC_SEGMENTS_PER_TURN))
    angles = [first + sweep * step / count for step in range(1, count)]
    return [(center[0] + radius * math.cos(angle), center[1] + radius * math.sin(angle)) for angle in angles] + [end]


def flash(x, y, kind, width, height):
    """Returns the shape of one gerber aperture: C is a circle, R is a rectangle, O has round ends."""
    if kind == "O":
        reach_x, reach_y = max(0, width - height) / 2, max(0, height - width) / 2
        return Stroke(x - reach_x, y - reach_y, x + reach_x, y + reach_y, min(width, height))
    return Flash(x, y, width, height, kind == "C")


def read_gerber(path):
    """Returns the shapes on a gerber layer. Raises ValueError on anything it cannot represent."""
    return [shape for shape, _ in read_labeled_gerber(path)]


def read_gerber_pads(path):
    """Returns {(part, pin): [shapes]} for the pads a gerber layer identifies. A pin can have several pads."""
    pads = {}
    for shape, pad in read_labeled_gerber(path):
        if pad:
            pads.setdefault(pad, []).append(shape)
    return pads


def read_labeled_gerber(path):
    """Returns (shape, (part, pin)) for each shape on a gerber layer, with None for shapes that are not pads."""
    apertures, shapes, pad = {}, [], None
    aperture, region, position, motion = None, None, (0.0, 0.0), "G01"
    for command in re.findall(r"%[^%]*%|[^*%]+\*", path.read_text().replace("\n", "")):
        command = command.strip("%*")
        label = re.match(r"TO\.P,([^,]+),([^,]+)", command)
        if label:
            pad = label.groups()
        elif command in ("TD", "TD.P"):
            pad = None
        if re.match(r"G04|T[FAOD]|M02|G75$|LPD$|MOMM$|FSLAX46Y46$", command):
            continue
        definition = re.match(r"ADD(\d+)([CRO]),([\d.X]+)$", command)
        operation = re.match(r"(?:X(-?\d+))?(?:Y(-?\d+))?(?:I(-?\d+)J(-?\d+))?D0([123])$", command)
        if definition:
            number, kind, sizes = definition.groups()
            sizes = [float(size) for size in sizes.split("X")]
            apertures[number] = (kind, sizes[0], sizes[-1])
        elif re.match(r"D[1-9]\d+$", command):
            aperture = apertures[command[1:]]
        elif command in ("G01", "G02", "G03"):
            motion = command
        elif command == "G36":
            region = []
        elif command == "G37":
            shapes.append((Region(tuple(region)), pad))
            region = None
        elif operation:
            x, y, i, j, action = operation.groups()
            target = (int(x) / 1e6 if x else position[0], int(y) / 1e6 if y else position[1])
            path_points = [target]
            if action == "1" and motion != "G01":
                center = (position[0] + int(i) / 1e6, position[1] + int(j) / 1e6)
                path_points = arc_points(position, target, center, motion == "G02")
            if region is not None:
                if action == "2" and region:
                    shapes.append((Region(tuple(region)), pad))
                    region = []
                region += path_points
            elif action == "1":
                for start, end in zip([position] + path_points, path_points):
                    shapes.append((Stroke(*start, *end, aperture[1]), pad))
            elif action == "3":
                shapes.append((flash(*target, *aperture), pad))
            position = target
        else:
            raise ValueError(f"{path.name}: unsupported gerber command {command!r}")
    return shapes


def read_drills(path):
    """Returns the holes in a metric Excellon file: round ones as Hole, slots as Stroke."""
    diameters, holes, tool = {}, [], None
    lines = path.read_text().splitlines()
    if "METRIC" not in lines:
        raise ValueError(f"{path.name}: expected a metric drill file")
    for line in lines:
        definition = re.match(r"T(\d+)C([\d.]+)$", line)
        hit = re.match(r"X(-?[\d.]+)Y(-?[\d.]+)$", line)
        slot = re.match(r"X(-?[\d.]+)Y(-?[\d.]+)G85X(-?[\d.]+)Y(-?[\d.]+)$", line)
        if definition:
            diameters[definition[1]] = float(definition[2])
        elif re.match(r"T[1-9]\d*$", line):
            tool = line[1:]
        elif hit:
            holes.append(Hole(float(hit[1]), float(hit[2]), diameters[tool]))
        elif slot:
            holes.append(Stroke(*map(float, slot.groups()), diameters[tool]))
        elif "X" in line:
            raise ValueError(f"{path.name}: unsupported drill command {line!r}")
    return holes


def extent(shape):
    """Returns the bounding box of a shape as (min_x, min_y, max_x, max_y)."""
    if isinstance(shape, Region):
        xs, ys = zip(*shape.points)
        half_width = half_height = 0
    elif isinstance(shape, Flash):
        xs, ys, half_width, half_height = [shape.x], [shape.y], shape.width / 2, shape.height / 2
    else:
        xs, ys = [shape.x1, shape.x2], [shape.y1, shape.y2]
        half_width = half_height = shape.width / 2
    return (min(xs) - half_width, min(ys) - half_height, max(xs) + half_width, max(ys) + half_height)


def contains(shape, x, y):
    if isinstance(shape, Region):
        inside = False
        for (x1, y1), (x2, y2) in zip(shape.points, shape.points[1:] + shape.points[:1]):
            if (y1 > y) != (y2 > y) and x < x1 + (y - y1) * (x2 - x1) / (y2 - y1):
                inside = not inside
        return inside
    if isinstance(shape, Flash):
        if shape.is_round:
            return math.hypot(x - shape.x, y - shape.y) <= shape.width / 2
        return abs(x - shape.x) <= shape.width / 2 and abs(y - shape.y) <= shape.height / 2
    dx, dy = shape.x2 - shape.x1, shape.y2 - shape.y1
    length_squared = dx * dx + dy * dy
    along = max(0, min(1, ((x - shape.x1) * dx + (y - shape.y1) * dy) / length_squared)) if length_squared else 0
    return math.hypot(x - shape.x1 - along * dx, y - shape.y1 - along * dy) <= shape.width / 2


def draw_region(region, left, top, pixel_size):
    """Returns the pixels inside a region, filled row by row between the places where its edge crosses the row."""
    crossings = {}
    for (x1, y1), (x2, y2) in zip(region.points, region.points[1:] + region.points[:1]):
        for row in range(math.floor((top - max(y1, y2)) / pixel_size), math.ceil((top - min(y1, y2)) / pixel_size) + 1):
            y = top - (row + 0.5) * pixel_size
            if (y1 > y) != (y2 > y):
                crossings.setdefault(row, []).append(x1 + (y - y1) * (x2 - x1) / (y2 - y1))
    pixels = set()
    for row, xs in crossings.items():
        columns = [math.ceil((x - left) / pixel_size - 0.5) for x in sorted(xs)]
        for first, last in zip(columns[::2], columns[1::2]):
            pixels.update((column, row) for column in range(first, last))
    return pixels


def draw_pixels(shapes, left, top, pixel_size):
    """Returns the (column, row) pixels whose centers are covered. Row 0 is at the top."""
    pixels = set()
    for shape in shapes:
        if isinstance(shape, Region):
            pixels |= draw_region(shape, left, top, pixel_size)
            continue
        if isinstance(shape, Hole):
            shape = Flash(shape.x, shape.y, shape.diameter, shape.diameter, True)
        min_x, min_y, max_x, max_y = extent(shape)
        for column in range(math.floor((min_x - left) / pixel_size), math.ceil((max_x - left) / pixel_size) + 1):
            for row in range(math.floor((top - max_y) / pixel_size), math.ceil((top - min_y) / pixel_size) + 1):
                if contains(shape, left + (column + 0.5) * pixel_size, top - (row + 0.5) * pixel_size):
                    pixels.add((column, row))
    return pixels


def narrowed(pixels, distance, pixel_size):
    """Returns the pixels left after removing everything within a distance of an edge."""
    reach = distance / pixel_size + 0.5
    steps = range(-math.ceil(reach), math.ceil(reach) + 1)
    disc = [(across, down) for across in steps for down in steps if math.hypot(across, down) < reach]
    outside = {neighbor for column, row in pixels
               for neighbor in ((column + 1, row), (column - 1, row), (column, row + 1), (column, row - 1))
               if neighbor not in pixels}
    return pixels - {(column + across, row + down) for column, row in outside for across, down in disc}


def joined_pads(layers, plated_holes, pixel_size):
    """Returns the {(part, pin)} joined by each piece of copper.

    Each layer is a list of (shape, pad) as read_labeled_gerber returns it. Plated holes join the layers.
    """
    areas = []
    for shapes in layers:
        pad_pixels = {}
        for shape, pad in shapes:
            if pad:
                pad_pixels.setdefault(pad, set()).update(draw_pixels([shape], 0, 0, pixel_size))
        for area in connected_areas(draw_pixels([shape for shape, _ in shapes], 0, 0, pixel_size)):
            areas.append((area, {pad for pad, pixels in pad_pixels.items() if not area.isdisjoint(pixels)}))

    groups = [({index}, pads) for index, (_, pads) in enumerate(areas)]
    for hole in plated_holes:
        pixels = draw_pixels([hole], 0, 0, pixel_size)
        touched = {index for index, (area, _) in enumerate(areas) if not area.isdisjoint(pixels)}
        joining = [group for group in groups if group[0] & touched]
        groups = [group for group in groups if not group[0] & touched]
        if joining:
            groups.append((set().union(*(indexes for indexes, _ in joining)), set().union(*(pads for _, pads in joining))))
    return [pads for _, pads in groups]


def connected_areas(pixels):
    """Returns the sets of pixels that join at their edges."""
    remaining, areas = set(pixels), []
    while remaining:
        area, frontier = set(), [remaining.pop()]
        while frontier:
            column, row = pixel = frontier.pop()
            area.add(pixel)
            for neighbor in ((column + 1, row), (column - 1, row), (column, row + 1), (column, row - 1)):
                if neighbor in remaining:
                    remaining.remove(neighbor)
                    frontier.append(neighbor)
        areas.append(area)
    return areas
