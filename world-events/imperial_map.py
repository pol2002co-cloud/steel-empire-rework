"""Build a low-resolution terrain key for the imperial map from the installed world."""
import struct
from archive import SRC, entries, decode


def header():
    pak = (SRC / "Map.pak").read_bytes()
    _, flag, pos, size, raw = next(e for e in entries(pak) if e[0] == "아시레마.map")
    data = pak[pos:pos+size]
    if flag:
        data = decode(data)
    assert len(data) == raw and struct.unpack_from("<4I", data, 4) == (240, 270, 32, 32)
    tiles = struct.unpack_from("<64800H", data, 64)
    blocked = data[129664:194464]
    # Coastline, passable lowlands and high ground. One row per two world tiles.
    rows = []
    for y in range(0, 270, 2):
        runs = []
        for x in range(0, 240, 2):
            cell = [240*y+x+d for d in (0, 1, 240, 241)]
            land = [p for p in cell if tiles[p] < 2018]
            shade = 0 if not land else 1 if len(land) < 3 else 2 if any(not blocked[p] for p in land) else 3
            if runs and runs[-1] % 4 == shade and runs[-1] < 252:
                runs[-1] += 4
            else:
                runs.append(4 + shade)
        assert sum(v >> 2 for v in runs) == 120
        rows.append(",".join(map(str, runs)))
    return "static const unsigned char atlas_land[]={\n" + ",\n".join(rows) + "};\n"
