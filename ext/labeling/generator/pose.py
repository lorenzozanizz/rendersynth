"""Extract object poses from the evaluated scene for a single shot."""

from bpy_extras.object_utils import world_to_camera_view
from mathutils import Vector

from .data_structure import Label, LabelData, PoseAnnotation
from .extractor import Extractor


class PoseExtractor(Extractor):

    def __init__(
        self, context, *, position_relative_to_camera: bool = False,
        rotation_relative_to_camera: bool = False, only_classified_objects: bool = True,
    ):
        self.ctx = context
        self.position_relative = position_relative_to_camera
        self.rotation_relative = rotation_relative_to_camera
        self.only_classified = only_classified_objects

    @staticmethod
    def ray_casting_needs():
        return None

    def extract(self, visible_objects, classifier, entity_data, camera, depsgraph=None, **kwargs) -> LabelData:
        objects = {obj.name: obj for obj in self.ctx.scene.objects}
        classes = classifier.request_full_mapping(objects)
        labels = LabelData()

        # Initialize to please pycharm code analysis
        camera_origin, world_to_camera = None, None
        if self.position_relative or self.rotation_relative:
            if camera is None:
                raise ValueError("Camera-relative poses require a shot camera. Cannot extract 6D Pose data")
            camera_world = camera.evaluated_get(depsgraph).matrix_world
            camera_origin, camera_rotation, _ = camera_world.decompose()
            world_to_camera = camera_rotation.inverted()

        preview_camera = camera.evaluated_get(depsgraph) if camera is not None else None
        for name, obj in objects.items():
            cls = classes.get(name)
            # If we are only interested in classified object we have no use for objects which
            # our classification engine could not resolve.
            if self.only_classified and cls is None:
                continue

            world = obj.evaluated_get(depsgraph).matrix_world
            position, rotation, _ = world.decompose()

            # An additional piece of logic that is required for rendering of the preview.
            # We cant do that inside the preview renderer un-fortunately.
            preview_points = None
            if preview_camera is not None:
                # Capture the axes before the pipeline restores this shot's transforms.
                axis_length = max(obj.evaluated_get(depsgraph).dimensions) * 0.25 or 0.25
                points = [position] + [
                    position + rotation @ (Vector(axis) * axis_length)
                    for axis in ((1, 0, 0), (0, 1, 0), (0, 0, 1))
                ]
                preview_points = [
                    tuple(world_to_camera_view(self.ctx.scene, preview_camera, point))
                    for point in points
                ]

            if self.position_relative:
                # If the position required is relative to the camera origin, apply the world matrix and then
                # subtract the origin
                position = world_to_camera @ (position - camera_origin)
            if self.rotation_relative:
                rotation = world_to_camera @ rotation

            labels.add(Label(name, cls, annotation_type="pose", is_entity=False,
                pose=PoseAnnotation(tuple(position), tuple(rotation.normalized()), preview_points)))
        return labels

    def get_estimated_visibility(self) -> dict:
        return {}

    def get_visible_entities(self) -> tuple:
        return ()
