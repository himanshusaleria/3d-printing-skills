# /// script
# requires-python = ">=3.9"
# dependencies = ["trimesh>=4", "numpy", "scipy", "networkx", "lxml", "rtree"]
# ///
"""Pre-print model check for an FDM printer (default: Bambu Lab A1/P1/X1, 256 x 256 x 256 mm).

Usage: uv run check_model.py <model.stl|.3mf|.obj> [--bed 256x256x256 | --printer a1mini] [--nozzle 0.4] [--overhang 45]

Reports, in the current orientation:
  - size and fit on the bed
  - mesh health (watertight, separate bodies, flipped normals)
  - overhang area that needs support (faces steeper than --overhang degrees from vertical)
  - "islands": points that start printing in mid-air (always need support)
  - bed contact area and tip-over risk
  - thin walls below 2 extrusion lines (likely to print badly or vanish)
  - upward slopes 3-35 degrees from flat, which show layer stair-steps (with a ready finer-layer range)
  - overhang area for each of the 6 flat orientations, to suggest a better one
"""
import argparse, math, sys
import numpy as np
import trimesh

PRINTERS = {"a1": (256, 256, 256), "a1mini": (180, 180, 180), "p1s": (256, 256, 256), "p1p": (256, 256, 256),
            "x1c": (256, 256, 256), "x1e": (256, 256, 256)}


def load(path):
    m = trimesh.load(path, force="mesh")
    if not isinstance(m, trimesh.Trimesh) or len(m.faces) == 0:
        sys.exit("could not load a mesh from " + path)
    return m


def overhang_stats(m, angle_deg, bed_tol=0.3):
    """Area of downward faces steeper than angle_deg from vertical, excluding faces on the bed."""
    nz = m.face_normals[:, 2]
    zmin = m.bounds[0, 2]
    face_z = m.triangles_center[:, 2]
    off_bed = face_z > zmin + bed_tol
    limit = -math.sin(math.radians(angle_deg))  # angle measured from vertical
    over = (nz < limit) & off_bed
    flat = (nz < -0.98) & off_bed  # near-horizontal ceilings = bridges
    return m.area_faces[over].sum(), m.area_faces[flat].sum(), over


def islands(m, bed_tol=0.3):
    """Vertices lower than all neighbours and not on the bed -> start in mid-air."""
    v = m.vertices
    zmin = m.bounds[0, 2]
    out = []
    for i, nbrs in enumerate(m.vertex_neighbors):
        if not nbrs or v[i, 2] <= zmin + bed_tol:
            continue
        if all(v[n, 2] > v[i, 2] + 1e-4 for n in nbrs):
            out.append(v[i])
    return np.array(out)


def bed_contact(m, tol=0.3):
    zmin = m.bounds[0, 2]
    sel = (m.face_normals[:, 2] < -0.98) & (m.triangles_center[:, 2] < zmin + tol)
    return m.area_faces[sel].sum()


def thin_walls(m, min_t, samples=3000):
    pts, fidx = trimesh.sample.sample_surface(m, samples, seed=1)
    normals = m.face_normals[fidx]
    origins = pts - normals * 1e-3
    locs, ray_idx, _ = m.ray.intersects_location(origins, -normals, multiple_hits=False)
    if len(ray_idx) == 0:
        return 0.0, None
    d = np.linalg.norm(locs - origins[ray_idx], axis=1)
    thin = d < min_t
    area_frac = thin.sum() / samples
    return area_frac, (d[thin].min() if thin.any() else None)


def shallow_tops(m, lo=3.0, hi=35.0):
    """Upward surfaces sloped lo-hi degrees from flat: these show layer stair-steps (slug magnet backs,
    dosing tray rim). Returns area mm2 and the Z band they sit in (5th-95th percentile, area-weighted)."""
    nz = m.face_normals[:, 2]
    slope = np.degrees(np.arccos(np.clip(nz, -1, 1)))
    sel = (nz > 0) & (slope > lo) & (slope < hi)
    if not sel.any():
        return 0.0, None
    z, w = m.triangles_center[sel, 2], m.area_faces[sel]
    o = np.argsort(z); cw = np.cumsum(w[o]) / w.sum()
    return float(w.sum()), (float(z[o][np.searchsorted(cw, 0.05)]), float(z[o][min(np.searchsorted(cw, 0.95), len(o) - 1)]))


def orientations(m, angle):
    rots = {
        "as-is": np.eye(4),
        "flip upside-down": trimesh.transformations.rotation_matrix(math.pi, [1, 0, 0]),
        "on front (+90 X)": trimesh.transformations.rotation_matrix(math.pi / 2, [1, 0, 0]),
        "on back (-90 X)": trimesh.transformations.rotation_matrix(-math.pi / 2, [1, 0, 0]),
        "on left (+90 Y)": trimesh.transformations.rotation_matrix(math.pi / 2, [0, 1, 0]),
        "on right (-90 Y)": trimesh.transformations.rotation_matrix(-math.pi / 2, [0, 1, 0]),
    }
    rows = []
    for name, R in rots.items():
        mm = m.copy()
        mm.apply_transform(R)
        a, _, _ = overhang_stats(mm, angle)
        rows.append((a, name, bed_contact(mm), mm.extents[2]))
    return sorted(rows)


def main():
    ap = argparse.ArgumentParser()
    ap.add_argument("path")
    ap.add_argument("--printer", default="a1", help="a1 | a1mini | p1s | p1p | x1c | x1e")
    ap.add_argument("--bed", help="build volume WxDxH in mm, overrides --printer, e.g. 220x220x250")
    ap.add_argument("--nozzle", type=float, default=0.4)
    ap.add_argument("--overhang", type=float, default=45.0,
                    help="max printable overhang, degrees from vertical (PLA ~45-50)")
    a = ap.parse_args()

    BED = tuple(float(x) for x in a.bed.split("x")) if a.bed else PRINTERS[a.printer.lower().replace(" ", "")]
    m = load(a.path)
    warn = []
    ext = m.extents
    print(f"File: {a.path}")
    print(f"Size: {ext[0]:.1f} x {ext[1]:.1f} x {ext[2]:.1f} mm   volume {m.volume/1000:.1f} cm³ "
          f"(~{m.volume/1000*1.24:.0f} g PLA at 100% infill; real use is much lower)")
    if ext.max() < 2:
        warn.append("model is tiny — probably exported in metres/inches; scale it")
    fits = all(e <= b for e, b in zip(sorted(ext[:2]), sorted(BED[:2]))) and ext[2] <= BED[2]
    if not fits:
        warn.append(f"does not fit the build volume {BED} — scale or split it")

    bodies = m.split(only_watertight=False)
    print(f"Mesh: {len(m.faces)} triangles, watertight={m.is_watertight}, "
          f"consistent winding={m.is_winding_consistent}, bodies={len(bodies)}")
    if not m.is_watertight:
        warn.append("mesh has holes (not watertight) — slicer may fill wrongly; repair in Bambu Studio "
                    "(right-click > Fix model)")
    if len(bodies) > 1:
        warn.append(f"{len(bodies)} separate bodies — check none float in the air or overlap oddly")
    if m.is_watertight and m.volume < 0:
        warn.append("normals inverted (negative volume)")

    area, bridge, _ = overhang_stats(m, a.overhang)
    total = m.area
    print(f"Overhangs > {a.overhang:.0f}°: {area:.0f} mm² ({100*area/total:.1f}% of surface); "
          f"flat ceilings/bridges: {bridge:.0f} mm²")
    isl = islands(m)
    print(f"Mid-air start points (islands): {len(isl)}")
    if len(isl):
        for p in isl[:5]:
            print(f"   at x={p[0]:.1f} y={p[1]:.1f} z={p[2]:.1f}")
        warn.append(f"{len(isl)} island(s) start in mid-air — supports REQUIRED there")
    if area > 0.02 * total:
        warn.append("significant overhangs — enable supports (tree/auto) or reorient")

    contact = bed_contact(m)
    print(f"Bed contact: {contact:.0f} mm²; height/footprint ratio "
          f"{ext[2]/max(1e-6, math.sqrt(max(contact,1e-6))):.1f}")
    if contact < 50:
        warn.append("very small bed contact — high risk of detaching; add a brim or reorient")
    elif ext[2] / math.sqrt(contact) > 6:
        warn.append("tall and narrow — consider a brim to stop it tipping/wobbling")

    min_t = 2 * a.nozzle
    frac, tmin = thin_walls(m, min_t)
    print(f"Thin walls < {min_t:.1f} mm (2 lines): {100*frac:.1f}% of sampled surface"
          + (f", thinnest ≈ {tmin:.2f} mm" if tmin else ""))
    if frac > 0.02:
        warn.append(f"thin features under {min_t:.1f} mm — may print weak or be dropped by the slicer")

    sa, band = shallow_tops(m)
    print(f"Shallow sloped tops (3-35° from flat, show layer steps): {sa:.0f} mm² ({100*sa/total:.1f}%)"
          + (f", mostly Z {band[0]:.1f}-{band[1]:.1f} mm" if band else ""))
    if sa > 0.02 * total:
        warn.append(f"shallow slopes will stair-step at 0.20 mm layers — use finer layers there: "
                    f"bambu-slice: slice.py --layer-range {band[0]:.1f}-{band[1] + 0.2:.1f}:0.12 (or Adaptive in Studio); state the extra time")

    print("\nOrientation options (less overhang = fewer supports, cleaner surface):")
    for oa, name, c, h in orientations(m, a.overhang):
        print(f"   {name:<18} overhang {oa:>8.0f} mm²   bed contact {c:>7.0f} mm²   height {h:.0f} mm")

    print("\nVERDICT:", "OK to slice" if not warn else "CHECK BEFORE PRINTING")
    for w in warn:
        print("  ⚠", w)


if __name__ == "__main__":
    main()
