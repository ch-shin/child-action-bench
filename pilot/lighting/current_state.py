"""Render selected live states of the seated block fixture with a room-fixed area light."""

import argparse
import hashlib
import json
import math
from pathlib import Path
import sys
import time

import mujoco
import numpy as np
from PIL import Image
from childviewsim.development.env import CaregiverEnv
from childviewsim.render import box, initialize_blender, material

sys.path.insert(0, str(Path(__file__).resolve().parents[1] / "wan_reach"))
from make_pair import WIDTH, HEIGHT, action_for, initial_state


class FloorCamera:
    """One persistent Cycles scene for the camera, bodies and block in this fixture."""

    def __init__(self, env, assets, samples):
        self.bpy = bpy = initialize_blender()
        from mathutils import Vector
        self.env = env
        model = env.model
        self.vis = mujoco.MjvScene(model, maxgeom=2000)
        self.options = mujoco.MjvOption()
        self.options.skingroup[5] = 1  # Include the head in the lighting calculations.
        mujoco.mjv_updateScene(model, env.data, self.options, None, mujoco.MjvCamera(),
                               mujoco.mjtCatBit.mjCAT_ALL, self.vis)
        self.skins = {}
        for i in range(model.nskin):
            name = model.skin(i).name
            fa, nf = model.skin_faceadr[i], model.skin_facenum[i]
            faces = model.skin_face[fa:fa+nf]
            mesh = bpy.data.meshes.new(name)
            mesh.from_pydata(self.vertices(i).tolist(), [], faces.tolist())
            obj = bpy.data.objects.new(name, mesh)
            bpy.context.collection.objects.link(obj)
            obj.visible_camera = model.skin_group[i] != 5
            col = model.skin_rgba[i, :3].tolist()
            mat = material(bpy, name, col, roughness=.78)
            uv0 = model.skin_texcoordadr[i]
            if uv0 >= 0:
                uv = mesh.uv_layers.new(name="SkinUV")
                coords = model.skin_texcoord[uv0 + faces.ravel()]
                uv.data.foreach_set("uv", np.ascontiguousarray(coords).ravel())
                image = mat.node_tree.nodes.new("ShaderNodeTexImage")
                image.image = bpy.data.images.load(str(assets / f"{name}.png"))
                shader = mat.node_tree.nodes.get("Principled BSDF")
                mat.node_tree.links.new(image.outputs["Color"], shader.inputs["Base Color"])
            mesh.materials.append(mat)
            mesh.polygons.foreach_set("use_smooth", np.ones(nf, dtype=bool))
            self.skins[i] = mesh

        mat = material(bpy, "Woven mat", (.45, .35, .24), roughness=.97)
        tree = mat.node_tree
        image = tree.nodes.new("ShaderNodeTexImage")
        image.image = bpy.data.images.load(str(assets.parent / "bes/textures/curly_teddy_natural.jpg"))
        pos = tree.nodes.new("ShaderNodeNewGeometry")
        scale = tree.nodes.new("ShaderNodeVectorMath")
        scale.operation = "SCALE"
        scale.inputs["Scale"].default_value = 6.5
        tree.links.new(pos.outputs["Position"], scale.inputs[0])
        tree.links.new(scale.outputs["Vector"], image.inputs["Vector"])
        tint = tree.nodes.new("ShaderNodeMixRGB")
        tint.blend_type = "MULTIPLY"
        tint.inputs[0].default_value = 1
        tint.inputs[2].default_value = (.55, .51, .49, 1)
        tree.links.new(image.outputs["Color"], tint.inputs[1])
        fibers = tree.nodes.new("ShaderNodeMixRGB")
        fibers.inputs[0].default_value = .45
        fibers.inputs[1].default_value = (.23, .17, .11, 1)
        tree.links.new(tint.outputs[0], fibers.inputs[2])
        tree.links.new(fibers.outputs[0], tree.nodes.get("Principled BSDF").inputs["Base Color"])
        bump = tree.nodes.new("ShaderNodeBump")
        bump.inputs["Distance"].default_value = .00018
        bump.inputs["Strength"].default_value = .32
        tree.links.new(image.outputs["Color"], bump.inputs["Height"])
        tree.links.new(bump.outputs["Normal"], tree.nodes.get("Principled BSDF").inputs["Normal"])
        floor = model.geom("playmat")
        box(bpy, "Play mat", floor.pos, 2*floor.size, mat, bevel=0)
        target = model.geom("toy_geom_1")
        red = material(bpy, "Red painted wood", (.38,.008,.005), roughness=.58)
        red.node_tree.nodes.get("Principled BSDF").inputs["Specular IOR Level"].default_value = .18
        self.block = box(bpy, "Free block", (0,0,0), 2*target.size, red, bevel=.0005)

        bpy.ops.object.camera_add()
        self.camera = bpy.context.object
        self.camera.data.sensor_fit = "VERTICAL"
        self.camera.data.sensor_height = 24
        self.camera.data.clip_start = .003
        self.camera.data.lens = 12 / math.tan(math.radians(float(model.cam_fovy[model.camera("ego").id]))/2)
        scene = bpy.context.scene
        scene.camera = self.camera
        scene.render.engine = "CYCLES"
        scene.cycles.device = "CPU"
        scene.cycles.samples = samples
        scene.cycles.seed = 13
        scene.cycles.use_denoising = True
        scene.cycles.denoising_use_gpu = False
        scene.render.threads_mode = "FIXED"
        scene.render.threads = 4
        scene.render.use_persistent_data = True
        scene.render.resolution_x, scene.render.resolution_y = WIDTH, HEIGHT
        scene.render.resolution_percentage = 100
        scene.view_settings.view_transform = "AgX"
        scene.world = bpy.data.worlds.new("Indirect daylight")
        scene.world.use_nodes = True
        sky = scene.world.node_tree.nodes.get("Background")
        sky.inputs["Color"].default_value = (.82,.89,1,1)
        sky.inputs["Strength"].default_value = .28
        bpy.ops.object.light_add(type="AREA", location=(-.7,.85,1.3))
        lamp = bpy.context.object
        lamp.rotation_euler = (Vector((.05,.26,.02))-lamp.location).to_track_quat("-Z","Y").to_euler()
        lamp.data.shape = "DISK"
        lamp.data.size = 1.1
        lamp.data.energy = 90
        lamp.data.color = (1,.93,.85)

    def vertices(self, i):
        start = self.vis.skinvertadr[i]
        count = self.vis.skinvertnum[i]
        return self.vis.skinvert.reshape(-1,3)[start:start+count]

    def render(self, path):
        from mathutils import Matrix
        e = self.env
        mujoco.mjv_updateScene(e.model, e.data, self.options, None, mujoco.MjvCamera(),
                               mujoco.mjtCatBit.mjCAT_ALL, self.vis)
        for i, mesh in self.skins.items():
            mesh.vertices.foreach_set("co", self.vertices(i).ravel())
            mesh.update()
        for obj, body in [(self.block, e.data.geom("toy_geom_1")), (self.camera,e.data.camera("ego"))]:
            transform = np.eye(4)
            transform[:3,:3] = body.xmat.reshape(3,3)
            transform[:3,3] = body.xpos
            obj.matrix_world = Matrix(transform)
        self.bpy.context.scene.render.filepath = str(path.resolve())
        self.bpy.ops.render.render(write_still=True)
        with Image.open(path) as image:
            return np.array(image.convert("RGB"))


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("scene", type=Path)
    parser.add_argument("output", type=Path)
    parser.add_argument("--samples", type=int, default=20)
    args = parser.parse_args()
    args.output.mkdir(parents=True, exist_ok=True)
    results = {}
    with CaregiverEnv(condition="silent", model_path=args.scene, images=False,
                      width=WIDTH, height=HEIGHT) as env:
        initial_state(env)
        camera = FloorCamera(env, args.scene.resolve().parent, args.samples)
        for branch, height in (("touch",.120),("miss",.140)):
            initial_state(env)
            rows = []
            origin = env.data.body("toy_1").xpos.copy()
            for tick in range(105):
                if tick in (10,54,104):
                    path = args.output / f"{branch}_{tick:03d}.png"
                    start = time.perf_counter()
                    frame = camera.render(path)
                    rows.append(dict(tick=tick, rgb_sha256=hashlib.sha256(frame.tobytes()).hexdigest(),
                                     render_seconds=time.perf_counter()-start,
                                     horizontal_travel_mm=1000*float(np.linalg.norm(
                                         env.data.body("toy_1").xpos[:2]-origin[:2]))))
                if tick < 104:
                    env.step(action_for(env, tick, height))
            results[branch] = rows
    assert results["touch"][0]["rgb_sha256"] == results["miss"][0]["rgb_sha256"]
    assert results["touch"][-1]["horizontal_travel_mm"] > 20
    assert results["miss"][-1]["horizontal_travel_mm"] < 1
    (args.output / "check.json").write_text(json.dumps(results, indent=2))


if __name__ == "__main__":
    main()
