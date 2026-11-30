""" Write one 6D pose annotation file per rendered image. """

import json

from . import SupportedFormats
from ..io_strategy import FormatSpecification, IOStrategy, StorageSpec
from ..registry import LabelingFormatRegistry
from ...configurations import BatchMetadata, RenderConfig
from ....labeling.generator.data_structure import Label


@LabelingFormatRegistry.register_strategy(SupportedFormats.SIX_DIM.value)
class PoseFormatter(IOStrategy):
    """ The formatter class for the 6D object pose data collection strategy.
    Data is collected per image, and finally stored into a json. Each rendered shot gets
    its own json.
    """

    def get_specification(self) -> FormatSpecification:
        return FormatSpecification(
            single_file_per_image=True,
            global_metadata_required=False,
            aggregation_strategy="per_image",
            requires_class_declaration=False,
            supports_image_metadata=False,
        )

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
            "objects": transformed,
        }
        return [("label", ".json", json.dumps(data, indent=2, allow_nan=False))]

    def aggregate_batch(self, annotations: list[dict], batch_metadata: BatchMetadata) -> dict:
        return {}

    def finalize(self, aggregated: dict) -> list:
        return []
