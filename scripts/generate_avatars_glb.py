"""Generate two distinct, rigged, animated glTF 2.0 (.glb) 3D avatars for SignSpeak AI.

Outputs:
- static/models/ai_assistant.glb : Avatar One ("Aria" - 3D AI Assistant in purple blazer)
- static/models/isl_signer.glb   : Avatar Two ("Maya" - 3D ISL Signer in purple polo with 5-finger articulated hands)
"""

from __future__ import annotations

import json
import math
import struct
from pathlib import Path
from typing import Any

import numpy as np


def _euler_to_quat(rx: float, ry: float, rz: float) -> list[float]:
    """Convert XYZ Euler angles (radians) into glTF [x, y, z, w] quaternion."""
    cx, sx = math.cos(rx * 0.5), math.sin(rx * 0.5)
    cy, sy = math.cos(ry * 0.5), math.sin(ry * 0.5)
    cz, sz = math.cos(rz * 0.5), math.sin(rz * 0.5)
    qx = sx * cy * cz + cx * sy * sz
    qy = cx * sy * cz - sx * cy * sz
    qz = cx * cy * sz + sx * sy * cz
    qw = cx * cy * cz - sx * sy * sz
    norm = math.sqrt(qx * qx + qy * qy + qz * qz + qw * qw) or 1.0
    return [qx / norm, qy / norm, qz / norm, qw / norm]


def _make_sphere(rx: float, ry: float, rz: float, segs: int = 16, rings: int = 12) -> tuple[np.ndarray, np.ndarray, np.ndarray]:
    verts = []
    norms = []
    idxs = []
    for r in range(rings + 1):
        v = r / rings
        phi = v * math.pi
        for s in range(segs + 1):
            u = s / segs
            theta = u * 2.0 * math.pi
            nx = math.sin(phi) * math.cos(theta)
            ny = math.cos(phi)
            nz = math.sin(phi) * math.sin(theta)
            verts.append([nx * rx, ny * ry, nz * rz])
            # Correct normal scaling for ellipsoid
            nvec = np.array([nx / max(rx, 1e-4), ny / max(ry, 1e-4), nz / max(rz, 1e-4)], dtype=np.float32)
            nlen = np.linalg.norm(nvec) or 1.0
            norms.append((nvec / nlen).tolist())
    stride = segs + 1
    for r in range(rings):
        for s in range(segs):
            a = r * stride + s
            b = a + stride
            idxs.extend([a, a + 1, b, b, a + 1, b + 1])
    return (
        np.asarray(verts, dtype=np.float32),
        np.asarray(norms, dtype=np.float32),
        np.asarray(idxs, dtype=np.uint16),
    )


def _make_cylinder(r_top: float, r_bot: float, height: float, segs: int = 14, y_offset: float = 0.0) -> tuple[np.ndarray, np.ndarray, np.ndarray]:
    verts = []
    norms = []
    idxs = []
    half = height * 0.5
    for y_idx, (y, rad) in enumerate([(half + y_offset, r_top), (-half + y_offset, r_bot)]):
        for s in range(segs + 1):
            ang = (s / segs) * 2.0 * math.pi
            cx, cz = math.cos(ang), math.sin(ang)
            verts.append([cx * rad, y, cz * rad])
            norms.append([cx, 0.0, cz])
    stride = segs + 1
    for s in range(segs):
        a = s
        b = s + stride
        idxs.extend([a, a + 1, b, b, a + 1, b + 1])
    # Top and bottom caps
    top_center_idx = len(verts)
    verts.append([0.0, half + y_offset, 0.0])
    norms.append([0.0, 1.0, 0.0])
    for s in range(segs + 1):
        ang = (s / segs) * 2.0 * math.pi
        verts.append([math.cos(ang) * r_top, half + y_offset, math.sin(ang) * r_top])
        norms.append([0.0, 1.0, 0.0])
    for s in range(segs):
        idxs.extend([top_center_idx, top_center_idx + 1 + s + 1, top_center_idx + 1 + s])

    bot_center_idx = len(verts)
    verts.append([0.0, -half + y_offset, 0.0])
    norms.append([0.0, -1.0, 0.0])
    for s in range(segs + 1):
        ang = (s / segs) * 2.0 * math.pi
        verts.append([math.cos(ang) * r_bot, -half + y_offset, math.sin(ang) * r_bot])
        norms.append([0.0, -1.0, 0.0])
    for s in range(segs):
        idxs.extend([bot_center_idx, bot_center_idx + 1 + s, bot_center_idx + 1 + s + 1])

    return (
        np.asarray(verts, dtype=np.float32),
        np.asarray(norms, dtype=np.float32),
        np.asarray(idxs, dtype=np.uint16),
    )


def _make_box(sx: float, sy: float, sz: float, y_offset: float = 0.0) -> tuple[np.ndarray, np.ndarray, np.ndarray]:
    hx, hy, hz = sx * 0.5, sy * 0.5, sz * 0.5
    faces = [
        ([0, 0, 1], [[-hx, -hy, hz], [hx, -hy, hz], [hx, hy, hz], [-hx, hy, hz]]),
        ([0, 0, -1], [[hx, -hy, -hz], [-hx, -hy, -hz], [-hx, hy, -hz], [hx, hy, -hz]]),
        ([1, 0, 0], [[hx, -hy, hz], [hx, -hy, -hz], [hx, hy, -hz], [hx, hy, hz]]),
        ([-1, 0, 0], [[-hx, -hy, -hz], [-hx, -hy, hz], [-hx, hy, hz], [-hx, hy, -hz]]),
        ([0, 1, 0], [[-hx, hy, hz], [hx, hy, hz], [hx, hy, -hz], [-hx, hy, -hz]]),
        ([0, -1, 0], [[-hx, -hy, -hz], [hx, -hy, -hz], [hx, -hy, hz], [-hx, -hy, hz]]),
    ]
    verts, norms, idxs = [], [], []
    for f_idx, (n, pts) in enumerate(faces):
        base = f_idx * 4
        for p in pts:
            verts.append([p[0], p[1] + y_offset, p[2]])
            norms.append(n)
        idxs.extend([base, base + 1, base + 2, base, base + 2, base + 3])
    return (
        np.asarray(verts, dtype=np.float32),
        np.asarray(norms, dtype=np.float32),
        np.asarray(idxs, dtype=np.uint16),
    )


class GLBBuilder:
    """Builds a valid binary glTF 2.0 (.glb) file with meshes, nodes, materials, and animations."""

    def __init__(self) -> None:
        self.bin_data = bytearray()
        self.buffer_views: list[dict[str, Any]] = []
        self.accessors: list[dict[str, Any]] = []
        self.materials: list[dict[str, Any]] = []
        self.meshes: list[dict[str, Any]] = []
        self.nodes: list[dict[str, Any]] = []
        self.animations: list[dict[str, Any]] = []
        self.node_map: dict[str, int] = {}

    def _append_bin(self, raw: bytes, target: int | None = None) -> tuple[int, int]:
        while len(self.bin_data) % 4 != 0:
            self.bin_data.append(0)
        offset = len(self.bin_data)
        self.bin_data.extend(raw)
        bv: dict[str, Any] = {"buffer": 0, "byteOffset": offset, "byteLength": len(raw)}
        if target is not None:
            bv["target"] = target
        bv_idx = len(self.buffer_views)
        self.buffer_views.append(bv)
        return bv_idx, len(raw)

    def add_material(
        self,
        name: str,
        rgba: list[float],
        roughness: float = 0.55,
        metallic: float = 0.05,
        emissive: list[float] | None = None,
    ) -> int:
        mat: dict[str, Any] = {
            "name": name,
            "pbrMetallicRoughness": {
                "baseColorFactor": rgba,
                "metallicFactor": metallic,
                "roughnessFactor": roughness,
            },
        }
        if emissive is not None:
            mat["emissiveFactor"] = emissive
        idx = len(self.materials)
        self.materials.append(mat)
        return idx

    def add_mesh(
        self,
        name: str,
        primitives: list[tuple[tuple[np.ndarray, np.ndarray, np.ndarray], int]],
    ) -> int:
        prim_defs = []
        for (verts, norms, idxs), mat_idx in primitives:
            pos_bv, _ = self._append_bin(verts.astype(np.float32).tobytes(), target=34962)
            pos_acc = len(self.accessors)
            self.accessors.append(
                {
                    "bufferView": pos_bv,
                    "componentType": 5126,
                    "count": int(len(verts)),
                    "type": "VEC3",
                    "min": [float(x) for x in verts.min(axis=0)],
                    "max": [float(x) for x in verts.max(axis=0)],
                }
            )

            norm_bv, _ = self._append_bin(norms.astype(np.float32).tobytes(), target=34962)
            norm_acc = len(self.accessors)
            self.accessors.append(
                {
                    "bufferView": norm_bv,
                    "componentType": 5126,
                    "count": int(len(norms)),
                    "type": "VEC3",
                }
            )

            idx_bv, _ = self._append_bin(idxs.astype(np.uint16).tobytes(), target=34963)
            idx_acc = len(self.accessors)
            self.accessors.append(
                {
                    "bufferView": idx_bv,
                    "componentType": 5123,
                    "count": int(len(idxs)),
                    "type": "SCALAR",
                }
            )

            prim_defs.append(
                {
                    "attributes": {"POSITION": pos_acc, "NORMAL": norm_acc},
                    "indices": idx_acc,
                    "material": mat_idx,
                }
            )

        mesh_idx = len(self.meshes)
        self.meshes.append({"name": name, "primitives": prim_defs})
        return mesh_idx

    def add_node(
        self,
        name: str,
        parent: str | None = None,
        translation: list[float] | None = None,
        rotation: list[float] | None = None,
        scale: list[float] | None = None,
        mesh: int | None = None,
    ) -> int:
        node: dict[str, Any] = {"name": name}
        if translation is not None:
            node["translation"] = translation
        if rotation is not None:
            node["rotation"] = rotation
        if scale is not None:
            node["scale"] = scale
        if mesh is not None:
            node["mesh"] = mesh
        idx = len(self.nodes)
        self.nodes.append(node)
        self.node_map[name] = idx
        if parent is not None:
            p_node = self.nodes[self.node_map[parent]]
            p_node.setdefault("children", []).append(idx)
        return idx

    def add_animation(
        self,
        name: str,
        tracks: list[tuple[str, str, list[float], list[list[float]]]],
    ) -> None:
        """Add an AnimationClip. tracks = [(node_name, path='rotation'|'translation'|'scale', times, values)]."""
        samplers = []
        channels = []
        for node_name, path, times, values in tracks:
            if node_name not in self.node_map:
                continue
            t_arr = np.asarray(times, dtype=np.float32)
            t_bv, _ = self._append_bin(t_arr.tobytes())
            t_acc = len(self.accessors)
            self.accessors.append(
                {
                    "bufferView": t_bv,
                    "componentType": 5126,
                    "count": int(len(t_arr)),
                    "type": "SCALAR",
                    "min": [float(t_arr.min())],
                    "max": [float(t_arr.max())],
                }
            )

            v_arr = np.asarray(values, dtype=np.float32)
            v_bv, _ = self._append_bin(v_arr.tobytes())
            v_acc = len(self.accessors)
            self.accessors.append(
                {
                    "bufferView": v_bv,
                    "componentType": 5126,
                    "count": int(len(v_arr)),
                    "type": "VEC4" if path == "rotation" else "VEC3",
                }
            )

            sampler_idx = len(samplers)
            samplers.append({"input": t_acc, "interpolation": "LINEAR", "output": v_acc})
            channels.append(
                {
                    "sampler": sampler_idx,
                    "target": {"node": self.node_map[node_name], "path": path},
                }
            )

        if channels:
            self.animations.append({"name": name, "samplers": samplers, "channels": channels})

    def write_glb(self, out_path: Path, root_node: str = "Root") -> None:
        while len(self.bin_data) % 4 != 0:
            self.bin_data.append(0)

        gltf = {
            "asset": {"version": "2.0", "generator": "SignSpeak AI 3D Avatar Builder"},
            "scene": 0,
            "scenes": [{"nodes": [self.node_map[root_node]]}],
            "nodes": self.nodes,
            "meshes": self.meshes,
            "materials": self.materials,
            "accessors": self.accessors,
            "bufferViews": self.buffer_views,
            "buffers": [{"byteLength": len(self.bin_data)}],
            "animations": self.animations,
        }

        json_bytes = json.dumps(gltf, separators=(",", ":")).encode("utf-8")
        while len(json_bytes) % 4 != 0:
            json_bytes += b" "

        total_len = 12 + 8 + len(json_bytes) + 8 + len(self.bin_data)
        out_path.parent.mkdir(parents=True, exist_ok=True)
        with open(out_path, "wb") as f:
            f.write(struct.pack("<III", 0x46546C67, 2, total_len))
            f.write(struct.pack("<II", len(json_bytes), 0x4E4F534A))
            f.write(json_bytes)
            f.write(struct.pack("<II", len(self.bin_data), 0x004E4942))
            f.write(self.bin_data)


def _add_common_head(
    g: GLBBuilder,
    parent_torso: str,
    skin_mat: int,
    hair_mat: int,
    eye_white_mat: int,
    eye_iris_mat: int,
    lip_mat: int,
    lash_mat: int,
    wavy_hair: bool,
) -> None:
    neck_mesh = g.add_mesh("Neck", [(_make_cylinder(0.055, 0.065, 0.14), skin_mat)])
    g.add_node("Neck", parent=parent_torso, translation=[0.0, 0.42, 0.0], mesh=neck_mesh)

    head_mesh = g.add_mesh("Head", [(_make_sphere(0.145, 0.175, 0.155, 22, 16), skin_mat)])
    g.add_node("Head", parent="Neck", translation=[0.0, 0.18, 0.01], mesh=head_mesh)

    # Hair crown & style difference between Avatar One (long wavy hair) and Avatar Two (neat ponytail)
    crown_mesh = g.add_mesh("HairCrown", [(_make_sphere(0.156, 0.155, 0.165, 20, 14), hair_mat)])
    g.add_node("HairCrown", parent="Head", translation=[0.0, 0.045, -0.018], mesh=crown_mesh)

    if wavy_hair:
        back_hair = g.add_mesh("WavyHairBack", [(_make_cylinder(0.16, 0.21, 0.42, 16), hair_mat)])
        g.add_node("WavyHairBack", parent="Head", translation=[0.0, -0.14, -0.08], mesh=back_hair)
        wave_l = g.add_mesh("WaveL", [(_make_sphere(0.07, 0.19, 0.08, 12, 10), hair_mat)])
        wave_r = g.add_mesh("WaveR", [(_make_sphere(0.07, 0.19, 0.08, 12, 10), hair_mat)])
        g.add_node("WaveL", parent="Head", translation=[-0.135, -0.10, -0.02], mesh=wave_l)
        g.add_node("WaveR", parent="Head", translation=[0.135, -0.10, -0.02], mesh=wave_r)
    else:
        pony = g.add_mesh("Ponytail", [(_make_cylinder(0.055, 0.08, 0.24, 14), hair_mat)])
        g.add_node("Ponytail", parent="Head", translation=[0.0, -0.05, -0.175], rotation=_euler_to_quat(0.35, 0.0, 0.0), mesh=pony)
        bun = g.add_mesh("HairTie", [(_make_sphere(0.058, 0.058, 0.058, 12, 10), hair_mat)])
        g.add_node("HairTie", parent="Head", translation=[0.0, 0.03, -0.155], mesh=bun)

    # Eyes & blinking eyelids
    sclera = g.add_mesh("EyeSclera", [(_make_sphere(0.028, 0.024, 0.018, 12, 10), eye_white_mat)])
    iris = g.add_mesh("EyeIris", [(_make_sphere(0.017, 0.018, 0.014, 12, 10), eye_iris_mat)])
    lid = g.add_mesh("Eyelid", [(_make_box(0.06, 0.012, 0.025), skin_mat)])
    brow = g.add_mesh("Eyebrow", [(_make_box(0.058, 0.011, 0.014), hair_mat)])

    for side, sx in [("L", -0.052), ("R", 0.052)]:
        g.add_node(f"Eye_{side}", parent="Head", translation=[sx, 0.025, 0.135], mesh=sclera)
        g.add_node(f"Iris_{side}", parent=f"Eye_{side}", translation=[0.0, 0.0, 0.010], mesh=iris)
        g.add_node(f"Eyelid_{side}", parent="Head", translation=[sx, 0.048, 0.145], scale=[1.0, 0.25, 1.0], mesh=lid)
        g.add_node(f"Brow_{side}", parent="Head", translation=[sx, 0.072, 0.142], mesh=brow)

    # Subtle nose & animated mouth
    nose = g.add_mesh("Nose", [(_make_sphere(0.016, 0.022, 0.022, 10, 8), skin_mat)])
    g.add_node("Nose", parent="Head", translation=[0.0, -0.012, 0.152], mesh=nose)
    mouth = g.add_mesh("Mouth", [(_make_sphere(0.034, 0.011, 0.015, 12, 8), lip_mat)])
    g.add_node("Mouth", parent="Head", translation=[0.0, -0.072, 0.138], mesh=mouth)
    # Subtle earrings
    ring = g.add_mesh("Earring", [(_make_sphere(0.012, 0.016, 0.008, 10, 8), lash_mat)])
    g.add_node("Earring_L", parent="Head", translation=[-0.145, -0.035, 0.0], mesh=ring)
    g.add_node("Earring_R", parent="Head", translation=[0.145, -0.035, 0.0], mesh=ring)


def build_ai_assistant_glb(out_path: Path) -> None:
    """Build Avatar One (Aria): 3D AI Assistant in purple SignSpeak blazer."""
    g = GLBBuilder()
    skin = g.add_material("Skin", [0.92, 0.72, 0.60, 1.0], roughness=0.62)
    hair = g.add_material("HairBrown", [0.15, 0.08, 0.05, 1.0], roughness=0.55)
    blazer = g.add_material("PurpleBlazer", [0.34, 0.15, 0.68, 1.0], roughness=0.45)
    inner_top = g.add_material("LavenderTop", [0.74, 0.58, 0.94, 1.0], roughness=0.50)
    emblem_mat = g.add_material("SignSpeakLogo", [0.95, 0.96, 1.0, 1.0], roughness=0.30, emissive=[0.22, 0.18, 0.45])
    eye_white = g.add_material("EyeWhite", [0.98, 0.98, 1.0, 1.0], roughness=0.20)
    eye_iris = g.add_material("EyeIris", [0.16, 0.09, 0.06, 1.0], roughness=0.15)
    lip = g.add_material("Lips", [0.78, 0.34, 0.40, 1.0], roughness=0.38)
    gold = g.add_material("SilverAccent", [0.85, 0.87, 0.94, 1.0], roughness=0.25, metallic=0.8)

    g.add_node("Root", translation=[0.0, 0.0, 0.0])

    torso_mesh = g.add_mesh(
        "AssistantTorso",
        [
            (_make_cylinder(0.185, 0.145, 0.46, 18, y_offset=0.18), blazer),
            (_make_box(0.11, 0.28, 0.04, y_offset=0.25), inner_top),
            (_make_box(0.055, 0.045, 0.02, y_offset=0.29), emblem_mat),
        ],
    )
    g.add_node("Torso", parent="Root", translation=[0.0, 0.72, 0.0], mesh=torso_mesh)
    g.add_node("ChestLogo", parent="Torso", translation=[0.09, 0.30, 0.155], mesh=g.add_mesh("Badge", [(_make_box(0.048, 0.048, 0.012), emblem_mat)]))

    _add_common_head(g, "Torso", skin, hair, eye_white, eye_iris, lip, gold, wavy_hair=True)

    # Articulated arms & simplified hands for waving/explaining/thinking
    upper_arm = g.add_mesh("UpperArm", [(_make_cylinder(0.052, 0.044, 0.28, 14, y_offset=-0.14), blazer)])
    forearm = g.add_mesh("Forearm", [(_make_cylinder(0.042, 0.036, 0.25, 14, y_offset=-0.125), blazer)])
    hand_mesh = g.add_mesh(
        "AssistantHand",
        [
            (_make_box(0.068, 0.085, 0.024, y_offset=-0.045), skin),
            (_make_box(0.062, 0.055, 0.018, y_offset=-0.105), skin),
        ],
    )
    watch_mesh = g.add_mesh("SmartWatch", [(_make_box(0.052, 0.025, 0.048), gold)])

    g.add_node("Arm_R", parent="Torso", translation=[0.22, 0.37, 0.0], rotation=_euler_to_quat(0.0, 0.0, -0.18), mesh=upper_arm)
    g.add_node("Forearm_R", parent="Arm_R", translation=[0.0, -0.28, 0.0], rotation=_euler_to_quat(-0.35, 0.0, 0.0), mesh=forearm)
    g.add_node("Hand_R", parent="Forearm_R", translation=[0.0, -0.25, 0.0], mesh=hand_mesh)

    g.add_node("Arm_L", parent="Torso", translation=[-0.22, 0.37, 0.0], rotation=_euler_to_quat(0.0, 0.0, 0.18), mesh=upper_arm)
    g.add_node("Forearm_L", parent="Arm_L", translation=[0.0, -0.28, 0.0], rotation=_euler_to_quat(-0.55, 0.0, -0.35), mesh=forearm)
    g.add_node("Hand_L", parent="Forearm_L", translation=[0.0, -0.25, 0.0], mesh=hand_mesh)
    g.add_node("Watch_L", parent="Forearm_L", translation=[0.0, -0.22, 0.0], mesh=watch_mesh)

    # Embedded AnimationClips (10 clips matching requirement 3)
    q = _euler_to_quat
    g.add_animation("Idle", [
        ("Torso", "translation", [0.0, 1.5, 3.0], [[0.0, 0.72, 0.0], [0.0, 0.735, 0.0], [0.0, 0.72, 0.0]]),
        ("Head", "rotation", [0.0, 1.5, 3.0], [q(0.0, -0.04, 0.0), q(0.03, 0.04, 0.0), q(0.0, -0.04, 0.0)]),
        ("Arm_R", "rotation", [0.0, 1.5, 3.0], [q(0.0, 0.0, -0.18), q(0.04, 0.0, -0.22), q(0.0, 0.0, -0.18)]),
    ])
    g.add_animation("Blinking", [
        ("Eyelid_L", "scale", [0.0, 0.12, 0.24, 3.2], [[1, 0.25, 1], [1, 1.85, 1], [1, 0.25, 1], [1, 0.25, 1]]),
        ("Eyelid_R", "scale", [0.0, 0.12, 0.24, 3.2], [[1, 0.25, 1], [1, 1.85, 1], [1, 0.25, 1], [1, 0.25, 1]]),
    ])
    g.add_animation("Smiling", [
        ("Mouth", "scale", [0.0, 0.4, 1.2], [[1.0, 1.0, 1.0], [1.28, 1.15, 1.0], [1.22, 1.12, 1.0]]),
        ("Head", "rotation", [0.0, 0.6, 1.2], [q(0.0, 0.0, 0.0), q(-0.04, 0.05, 0.04), q(0.0, 0.0, 0.0)]),
    ])
    g.add_animation("Waving", [
        ("Arm_R", "rotation", [0.0, 0.4, 1.2, 1.6], [q(0.0, 0.0, -0.18), q(-0.3, 0.0, 2.35), q(-0.3, 0.0, 2.35), q(0.0, 0.0, -0.18)]),
        ("Forearm_R", "rotation", [0.0, 0.4, 0.65, 0.9, 1.15, 1.6], [q(-0.35, 0, 0), q(-0.2, 0, -0.35), q(-0.2, 0, 0.35), q(-0.2, 0, -0.35), q(-0.2, 0, 0.35), q(-0.35, 0, 0)]),
        ("Mouth", "scale", [0.0, 0.5, 1.6], [[1, 1, 1], [1.25, 1.3, 1], [1.1, 1.1, 1]]),
    ])
    g.add_animation("Greeting", [
        ("Arm_R", "rotation", [0.0, 0.5, 1.5, 2.2], [q(0.0, 0.0, -0.18), q(-0.6, 0.3, 1.3), q(-0.6, 0.3, 1.3), q(0.0, 0.0, -0.18)]),
        ("Forearm_R", "rotation", [0.0, 0.5, 1.5, 2.2], [q(-0.35, 0, 0), q(-0.9, 0, 0.2), q(-0.9, 0, 0.2), q(-0.35, 0, 0)]),
        ("Head", "rotation", [0.0, 0.5, 1.5, 2.2], [q(0, 0, 0), q(0.06, -0.08, 0.04), q(0.0, 0.0, 0.0), q(0, 0, 0)]),
    ])
    g.add_animation("Talking", [
        ("Mouth", "scale", [0.0, 0.14, 0.28, 0.42, 0.56], [[1, 0.9, 1], [1.1, 2.2, 1], [1.05, 1.1, 1], [1.15, 2.5, 1], [1, 0.9, 1]]),
        ("Head", "rotation", [0.0, 0.3, 0.6], [q(0, -0.05, 0), q(-0.04, 0.05, 0.03), q(0, -0.05, 0)]),
        ("Arm_R", "rotation", [0.0, 0.3, 0.6], [q(-0.4, 0.1, 0.3), q(-0.55, 0.2, 0.45), q(-0.4, 0.1, 0.3)]),
    ])
    g.add_animation("Listening", [
        ("Head", "rotation", [0.0, 0.7, 1.4], [q(0.05, 0.08, -0.08), q(0.08, 0.10, -0.10), q(0.05, 0.08, -0.08)]),
        ("Brow_L", "translation", [0.0, 0.7, 1.4], [[-0.052, 0.078, 0.142], [-0.052, 0.082, 0.142], [-0.052, 0.078, 0.142]]),
        ("Brow_R", "translation", [0.0, 0.7, 1.4], [[0.052, 0.078, 0.142], [0.052, 0.082, 0.142], [0.052, 0.078, 0.142]]),
    ])
    g.add_animation("Thinking", [
        ("Arm_R", "rotation", [0.0, 0.6, 1.8], [q(0, 0, -0.18), q(-1.15, -0.25, 0.25), q(-1.15, -0.25, 0.25)]),
        ("Forearm_R", "rotation", [0.0, 0.6, 1.8], [q(-0.35, 0, 0), q(-1.45, 0, 0.15), q(-1.45, 0, 0.15)]),
        ("Head", "rotation", [0.0, 0.6, 1.8], [q(0, 0, 0), q(-0.12, 0.14, 0.10), q(-0.10, 0.12, 0.08)]),
    ])
    g.add_animation("Celebrating", [
        ("Arm_R", "rotation", [0.0, 0.3, 0.6, 0.9], [q(0, 0, 2.3), q(-0.2, 0, 2.65), q(0, 0, 2.3), q(-0.2, 0, 2.65)]),
        ("Arm_L", "rotation", [0.0, 0.3, 0.6, 0.9], [q(0, 0, -2.3), q(-0.2, 0, -2.65), q(0, 0, -2.3), q(-0.2, 0, -2.65)]),
        ("Torso", "translation", [0.0, 0.3, 0.6, 0.9], [[0, 0.72, 0], [0, 0.78, 0], [0, 0.72, 0], [0, 0.78, 0]]),
    ])
    g.add_animation("Explaining", [
        ("Arm_R", "rotation", [0.0, 0.5, 1.0], [q(-0.65, 0.2, 0.45), q(-0.85, 0.35, 0.70), q(-0.65, 0.2, 0.45)]),
        ("Arm_L", "rotation", [0.0, 0.5, 1.0], [q(-0.55, -0.2, -0.35), q(-0.70, -0.3, -0.55), q(-0.55, -0.2, -0.35)]),
        ("Mouth", "scale", [0.0, 0.25, 0.5, 0.75, 1.0], [[1, 1, 1], [1.1, 2.0, 1], [1, 1.1, 1], [1.15, 2.2, 1], [1, 1, 1]]),
    ])

    g.write_glb(out_path)


def _add_articulated_hand(
    g: GLBBuilder,
    side: str,
    parent_forearm: str,
    skin_mat: int,
) -> None:
    """Build a 21-joint-compatible articulated hand (wrist + 5 three-phalanx fingers)."""
    palm = g.add_mesh(f"Palm_{side}", [(_make_box(0.074, 0.086, 0.022, y_offset=-0.043), skin_mat)])
    g.add_node(f"Wrist_{side}", parent=parent_forearm, translation=[0.0, -0.25, 0.0], mesh=palm)

    sign = 1.0 if side == "R" else -1.0
    # Finger specs: (name, x_offset, y_offset, seg_lengths, base_rot_z)
    fingers = [
        ("Thumb", -0.040 * sign, -0.032, [0.028, 0.024, 0.020], -0.65 * sign),
        ("Index", -0.025 * sign, -0.086, [0.032, 0.024, 0.018], -0.05 * sign),
        ("Middle", -0.008 * sign, -0.088, [0.036, 0.026, 0.020], 0.0),
        ("Ring", 0.010 * sign, -0.086, [0.033, 0.024, 0.018], 0.05 * sign),
        ("Pinky", 0.027 * sign, -0.083, [0.026, 0.020, 0.016], 0.12 * sign),
    ]
    for f_name, fx, fy, lens, rot_z in fingers:
        prev_parent = f"Wrist_{side}"
        for j_idx, seg_len in enumerate(lens, start=1):
            rad = 0.0085 - (j_idx * 0.0012)
            seg_mesh = g.add_mesh(
                f"{side}_{f_name}_{j_idx}_Mesh",
                [(_make_cylinder(rad, rad * 0.9, seg_len, 10, y_offset=-seg_len * 0.5), skin_mat)],
            )
            trans = [fx, fy, 0.0] if j_idx == 1 else [0.0, -lens[j_idx - 2], 0.0]
            rot = _euler_to_quat(0.0, 0.0, rot_z) if j_idx == 1 else None
            node_name = f"{side}_{f_name}_{j_idx}"
            g.add_node(node_name, parent=prev_parent, translation=trans, rotation=rot, mesh=seg_mesh)
            prev_parent = node_name


def build_isl_signer_glb(out_path: Path) -> None:
    """Build Avatar Two (Maya): 3D ISL Signer in purple polo with full 5-finger articulated hands."""
    g = GLBBuilder()
    skin = g.add_material("Skin", [0.91, 0.71, 0.58, 1.0], roughness=0.62)
    hair = g.add_material("HairDark", [0.09, 0.06, 0.05, 1.0], roughness=0.52)
    polo = g.add_material("PurplePolo", [0.38, 0.17, 0.74, 1.0], roughness=0.48)
    collar = g.add_material("PoloCollar", [0.30, 0.12, 0.62, 1.0], roughness=0.50)
    emblem_mat = g.add_material("SignSpeakLogo", [0.95, 0.96, 1.0, 1.0], roughness=0.30, emissive=[0.22, 0.18, 0.45])
    eye_white = g.add_material("EyeWhite", [0.98, 0.98, 1.0, 1.0], roughness=0.20)
    eye_iris = g.add_material("EyeIris", [0.14, 0.08, 0.05, 1.0], roughness=0.15)
    lip = g.add_material("Lips", [0.76, 0.36, 0.41, 1.0], roughness=0.38)
    silver = g.add_material("Stud", [0.88, 0.90, 0.95, 1.0], roughness=0.25, metallic=0.8)

    g.add_node("Root", translation=[0.0, 0.0, 0.0])

    torso_mesh = g.add_mesh(
        "SignerTorso",
        [
            (_make_cylinder(0.180, 0.142, 0.46, 18, y_offset=0.18), polo),
            (_make_cylinder(0.082, 0.095, 0.06, 14, y_offset=0.40), collar),
            (_make_box(0.048, 0.048, 0.012, y_offset=0.30), emblem_mat),
        ],
    )
    g.add_node("Torso", parent="Root", translation=[0.0, 0.72, 0.0], mesh=torso_mesh)
    g.add_node("ChestLogo", parent="Torso", translation=[0.09, 0.30, 0.155], mesh=g.add_mesh("Badge", [(_make_box(0.048, 0.048, 0.012), emblem_mat)]))

    _add_common_head(g, "Torso", skin, hair, eye_white, eye_iris, lip, silver, wavy_hair=False)

    sleeve_arm = g.add_mesh(
        "PoloArm",
        [
            (_make_cylinder(0.052, 0.048, 0.12, 14, y_offset=-0.06), polo),
            (_make_cylinder(0.044, 0.038, 0.16, 14, y_offset=-0.20), skin),
        ],
    )
    forearm_skin = g.add_mesh("ForearmSkin", [(_make_cylinder(0.038, 0.030, 0.25, 14, y_offset=-0.125), skin)])

    g.add_node("Shoulder_R", parent="Torso", translation=[0.22, 0.37, 0.0], rotation=_euler_to_quat(-0.20, 0.0, -0.16), mesh=sleeve_arm)
    g.add_node("Elbow_R", parent="Shoulder_R", translation=[0.0, -0.28, 0.0], rotation=_euler_to_quat(-0.55, 0.0, 0.0), mesh=forearm_skin)
    _add_articulated_hand(g, "R", "Elbow_R", skin)

    g.add_node("Shoulder_L", parent="Torso", translation=[-0.22, 0.37, 0.0], rotation=_euler_to_quat(-0.20, 0.0, 0.16), mesh=sleeve_arm)
    g.add_node("Elbow_L", parent="Shoulder_L", translation=[0.0, -0.28, 0.0], rotation=_euler_to_quat(-0.55, 0.0, 0.0), mesh=forearm_skin)
    _add_articulated_hand(g, "L", "Elbow_L", skin)

    q = _euler_to_quat
    g.add_animation("Idle", [
        ("Torso", "translation", [0.0, 1.5, 3.0], [[0, 0.72, 0], [0, 0.73, 0], [0, 0.72, 0]]),
        ("Eyelid_L", "scale", [0.0, 0.12, 0.24, 3.0], [[1, 0.25, 1], [1, 1.85, 1], [1, 0.25, 1], [1, 0.25, 1]]),
        ("Eyelid_R", "scale", [0.0, 0.12, 0.24, 3.0], [[1, 0.25, 1], [1, 1.85, 1], [1, 0.25, 1], [1, 0.25, 1]]),
    ])
    g.add_animation("Namaste", [
        ("Shoulder_R", "rotation", [0.0, 0.6, 2.2, 2.8], [q(-0.2, 0, -0.16), q(-0.75, 0.35, -0.10), q(-0.75, 0.35, -0.10), q(-0.2, 0, -0.16)]),
        ("Elbow_R", "rotation", [0.0, 0.6, 2.2, 2.8], [q(-0.55, 0, 0), q(-1.45, -0.45, 0.25), q(-1.45, -0.45, 0.25), q(-0.55, 0, 0)]),
        ("Shoulder_L", "rotation", [0.0, 0.6, 2.2, 2.8], [q(-0.2, 0, 0.16), q(-0.75, -0.35, 0.10), q(-0.75, -0.35, 0.10), q(-0.2, 0, 0.16)]),
        ("Elbow_L", "rotation", [0.0, 0.6, 2.2, 2.8], [q(-0.55, 0, 0), q(-1.45, 0.45, -0.25), q(-1.45, 0.45, -0.25), q(-0.55, 0, 0)]),
        ("Head", "rotation", [0.0, 0.6, 1.4, 2.8], [q(0, 0, 0), q(0.14, 0, 0), q(0.14, 0, 0), q(0, 0, 0)]),
    ])
    g.add_animation("Hello", [
        ("Shoulder_R", "rotation", [0.0, 0.5, 2.2, 2.8], [q(-0.2, 0, -0.16), q(-0.35, 0.15, 1.85), q(-0.35, 0.15, 1.85), q(-0.2, 0, -0.16)]),
        ("Elbow_R", "rotation", [0.0, 0.5, 1.0, 1.5, 2.0, 2.8], [q(-0.55, 0, 0), q(-1.1, 0, -0.25), q(-1.1, 0, 0.25), q(-1.1, 0, -0.25), q(-1.1, 0, 0.25), q(-0.55, 0, 0)]),
    ])

    g.write_glb(out_path)


if __name__ == "__main__":
    base = Path(__file__).resolve().parent.parent / "static" / "models"
    build_ai_assistant_glb(base / "ai_assistant.glb")
    build_isl_signer_glb(base / "isl_signer.glb")
    print("Generated:", base / "ai_assistant.glb", (base / "ai_assistant.glb").stat().st_size, "bytes")
    print("Generated:", base / "isl_signer.glb", (base / "isl_signer.glb").stat().st_size, "bytes")
