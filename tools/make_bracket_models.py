"""Build the engine bracket's two 3D views from its STL: the whole part, and a cut-away of its inside.

    python3 tools/make_bracket_models.py path/to/bracket.stl
    python3 tools/compress_models.py media/ge-bracket.glb media/ge-bracket-cut.glb     (then, last)

Writes media/ge-bracket.glb and media/ge-bracket-cut.glb, a studio poster for each (.webp), and records both
in tools/media.json. The page shows them in one viewer with an Outside / Cut-away switch (model3d(views=...)
in build_site.py); the labels there are placed in the same coordinates as these files.

The STL is in millimetres with z up (Brian's V12 export, 47.27 cm³; V10's was 46.95 cm³). The cut is the plane y = 22 mm, just in
front of the lug: it passes through the two 5 mm walls under the lug, the cavity between them and the 45°
corrugation on both sides, and the front of the part is removed so the lug and pin bore stand behind the cut.
The cut faces are colored orange, like the hatching on a section view. Both files are scaled to metres and
turned to glTF's y-up, so a point (x, y, z) mm in the STL is (x, z, -y) / 1000 in the viewer.

Needs trimesh and manifold3d (pip install trimesh manifold3d), and node + Playwright for the posters.
"""
import json, os, subprocess, sys
import numpy as np
import trimesh

ROOT = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
CUT_Y = 22.0                                  # mm, the section plane
TITANIUM = ([0.56, 0.565, 0.58, 1.0], 0.9, 0.34)   # base color (linear), metallic, roughness
SECTION = ([0.80, 0.22, 0.05, 1.0], 0.0, 0.62)     # the cut faces: a satin orange
VIEWS = {'ge-bracket': '38deg 60deg 88%', 'ge-bracket-cut': '16deg 66deg 74%'}   # poster cameras (% of the auto distance)
SIMPLIFY_MM = 0.02   # merge triangles that move the surface less than this (V12's export is very finely meshed: 131k triangles to 13k)


def material(spec):
    c, m, r = spec
    return trimesh.visual.material.PBRMaterial(baseColorFactor=c, metallicFactor=m, roughnessFactor=r, doubleSided=False)


def to_viewer(mesh):
    """mm, z up -> metres, y up; split vertices at sharp edges so flat faces shade flat and the bore stays round."""
    mesh = mesh.copy()
    mesh.apply_scale(0.001)
    mesh.apply_transform(trimesh.transformations.rotation_matrix(-np.pi / 2, [1, 0, 0]))
    return trimesh.graph.smooth_shade(mesh, angle=np.radians(30))


def export(parts, out):
    scene = trimesh.Scene()
    for name, mesh, spec in parts:
        mesh = to_viewer(mesh)
        mesh.visual = trimesh.visual.TextureVisuals(material=material(spec))
        scene.add_geometry(mesh, geom_name=name, node_name=name)
    scene.export(out, include_normals=True)
    return os.path.getsize(out)


def main(stl):
    part = trimesh.load(stl)
    if not part.is_watertight:
        sys.exit('the STL is not watertight, so it cannot be cut cleanly')
    exact = part.volume
    import manifold3d                         # simplify while keeping the solid closed, so the cut still works
    m = manifold3d.Manifold(manifold3d.Mesh(vert_properties=np.asarray(part.vertices, np.float32),
                                            tri_verts=np.asarray(part.faces, np.uint32))).simplify(SIMPLIFY_MM)
    mesh = m.to_mesh()
    n = len(part.faces)
    part = trimesh.Trimesh(np.asarray(mesh.vert_properties)[:, :3], np.asarray(mesh.tri_verts), process=True)
    print(f'{n} triangles simplified to {len(part.faces)} (volume {exact / 1000:.2f} -> {part.volume / 1000:.2f} cm³)')
    keep = trimesh.creation.box(extents=[1000, 1000, 1000])
    keep.apply_translation([0, CUT_Y + 500, 0])          # everything behind the cut plane
    cut = trimesh.boolean.intersection([part, keep], engine='manifold')
    on_plane = (np.abs(cut.triangles_center[:, 1] - CUT_Y) < 1e-3) & (cut.face_normals[:, 1] < -0.99)
    faces = np.arange(len(cut.faces))
    section = cut.submesh([faces[on_plane]], append=True)
    rest = cut.submesh([faces[~on_plane]], append=True)
    print(f'part {part.volume / 1000:.2f} cm³; cut-away keeps {cut.volume / 1000:.2f} cm³, section area {section.area:.0f} mm²')

    media = os.path.join(ROOT, 'media')
    sizes = {'ge-bracket': export([('bracket', part, TITANIUM)], os.path.join(media, 'ge-bracket.glb')),
             'ge-bracket-cut': export([('bracket', rest, TITANIUM), ('section', section, SECTION)], os.path.join(media, 'ge-bracket-cut.glb'))}
    mj = os.path.join(ROOT, 'tools', 'media.json')
    manifest = json.load(open(mj))
    for slug, orbit in VIEWS.items():
        subprocess.run(['node', os.path.join(ROOT, 'tools', 'media_poster.js'), ROOT, f'media/{slug}.glb',
                        os.path.join(media, f'{slug}.webp'), orbit], check=True)
        manifest[f'{slug}.glb'] = dict(kind='model', bytes=sizes[slug], parts=1 if slug == 'ge-bracket' else 2,
                                       poster=f'media/{slug}.webp', orbit=orbit)
    with open(mj, 'w') as f:
        json.dump(dict(sorted(manifest.items())), f, indent=2); f.write('\n')
    print('now run: python3 tools/compress_models.py media/ge-bracket.glb media/ge-bracket-cut.glb')


if __name__ == '__main__':
    main(sys.argv[1])
