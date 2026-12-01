""" Write one 6D pose annotation file per rendered image. """

import json

import bpy

from . import SupportedFormats
from ..io_strategy import FormatSpecification, IOStrategy, StorageSpec
from ..registry import LabelingFormatRegistry
from ...configurations import BatchMetadata, RenderConfig, WritingConfig
from ....labeling.generator.data_structure import Label


@LabelingFormatRegistry.register_strategy(SupportedFormats.SIX_DIM.value)
class PoseFormatter(IOStrategy):
    """ The formatter class for the 6D object pose data collection strategy.
    Data is collected per image, and finally stored into a json. Each rendered shot gets
    its own json.
    """

    def __init__(self, write_config: WritingConfig, format_config: dict):
        super().__init__(write_config, format_config)
        self.camera_info = None

    def get_specification(self) -> FormatSpecification:
        return FormatSpecification(
            single_file_per_image=True,
            global_metadata_required=False,
            aggregation_strategy="per_image",
            requires_class_declaration=False,
            supports_image_metadata=True,
        )

    def signal_begin_shot(self, shot_config: RenderConfig = None):
        """ Prepare for 6D adding camera intrinsics and screen projection, this
        is not necessarily used but is good information for visualization.

        So even if the architecture is a bit weak here (we access context
        directly) I think its fine...
        """

        scene = bpy.context.scene
        camera = shot_config.camera if shot_config is not None else scene.camera
        if camera is None:
            raise ValueError("Pose camera metadata requires a shot camera")
        depsgraph = bpy.context.evaluated_depsgraph_get()
        camera = camera.evaluated_get(depsgraph)
        position, rotation, _ = camera.matrix_world.decompose()
        render = scene.render
        projection = camera.calc_matrix_camera(
            depsgraph, x=render.resolution_x, y=render.resolution_y,
            scale_x=render.pixel_aspect_x, scale_y=render.pixel_aspect_y,
        )
        # The matrix maps Blender camera coordinates to camera coordinates
        self.camera_info = {
            "position_world": tuple(position),
            "rotation_world_wxyz": tuple(rotation.normalized()),
            # Serialize the projection matrix to a list
            "projection_matrix": [list(row) for row in projection],
            # Indicate that we are taking the YOLO convention for bounding boxes between 0 and 1, centered
            # at top left
            "image_bounds": [0.0, 0.0, 1.0, 1.0],
        }
        # If necessary give required borders
        if render.use_border and render.use_crop_to_border:
            self.camera_info["image_bounds"] = [
                render.border_min_x, render.border_min_y,
                render.border_max_x, render.border_max_y,
            ]

    def get_storage_spec(self) -> StorageSpec:
        return StorageSpec(single_file_per_image=True)

    def get_subdir_for(self, shot_id: int, f_type: str) -> str:
        return "images" if f_type == "image" else "labels"

    def get_filename_for(self, shot_id: int, f_type: str) -> str:
        index = f"{shot_id:04d}" if self.write_cfg.zero_pad else str(shot_id)
        return f"{self.write_cfg.prefix}_{index}"

    def ensure_directories(self) -> None:
        """ Just create an image and label subdirectory"""
        self._make_dirs([self.get_full_dir_for(0, kind) for kind in ("image", "label")])

    def transform_annotation(self, label: Label, shot_idx: int, shot_config: RenderConfig) -> dict:
        if label.pose is None:
            raise ValueError(f"Missing pose for {label.obj_or_entity_name}")
        return {
            "blender_object_id": label.obj_or_entity_name,
            "class_id": label.cls.class_id if label.cls is not None else None,
            "class_name": label.cls.name if label.cls is not None else None,
            "position": label.pose.position,
            "rotation_wxyz": label.pose.rotation_wxyz,
        }

    def serialize_image_labels(self, transformed: list[dict]) -> list[tuple[str, str, str]]:
        data = {
            "position_frame": "camera" if self.config.get("position_relative_to_camera") else "world",
            "rotation_frame": "camera" if self.config.get("rotation_relative_to_camera") else "world",
            "camera": self.camera_info,
            "objects": transformed,
        }
        return [("label", ".json", json.dumps(data, indent=2, allow_nan=False))]

    def aggregate_batch(self, annotations: list[dict], batch_metadata: BatchMetadata) -> dict:
        return {}

    def finalize(self, aggregated: dict) -> list:
        return []
