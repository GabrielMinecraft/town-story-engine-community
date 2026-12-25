"""leo_room: the kid's bedroom WITHOUT the built-in bed (saved set; metadata in leo_room.json). Built for "Sleep Tight".

The original `bedroom_classic` (walls, mirror, window, desk, bookshelf, rug, door on the front wall) with its bed (quilt baked
in), beanbag and toy box taken out, so the bed can be a plan prop: put `bed_bare` at [-8, -6.4, 0] yaw 90 (headboard
against the back wall, mattress top z 2.0) and the separate `blanket` prop on it (yaw 90, z 2.0 on an empty bed,
~2.9 over someone lying in it). The quilt can then be kicked off / thrown / shaken, and the bed can shake (`path`).
Someone asleep in it: `{"do": "sleep", "x": -8, "y": -5.8, "z": 2.1, "yaw": 0, "dur": 0.01}` (head at -y, the
pillow). Seat `bed` (propinfo.SEATS) = its side edge, turned toward the camera.
"""
import bpy

import sets_school as K


def build(rng, lk):
    # night looks (room_night): the window shows the neighbour's house with its wall clock glowing red at 12:00;
    # "look": {"base": "room_night", "neighbour_clock": false} gives a plain night window instead
    K.bedroom_classic(rng, lk, clock_window=bool(lk.get("neighbour_clock", True)))
    for ob in bpy.data.objects:                        # the built-in bed: Batch("bed") -> "bed", "bed.001", ...
        base = ob.name.split(".")[0]                   # + the beanbag and toy box (they filled the foreground of
        if base in ("bed", "beanbag", "toys"):         # every low shot and stood where the Queen walks)
            ob.location.z -= 500.0                      # (cutaways only hide/show, so moving it away is safe)
