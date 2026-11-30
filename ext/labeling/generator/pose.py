"""Extract object poses from the evaluated scene for a single shot."""

from .data_structure import Label, LabelData, PoseAnnotation
from .extractor import Extractor


class PoseExtractor(Extractor):

    def __init__(self, context):
        self.ctx = context
        config = context.scene.labeling_config
        self.position_relative = config.pose_position_relative_to_camera
        self.rotation_relative = config.pose_rotation_relative_to_camera
        self.only_classified = config.pose_only_classified_objects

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

        for name, obj in objects.items():
            cls = classes.get(name)
            # If we are only interested in classified object we have no use for objects which
            # our classification engine could not resolve.
            if self.only_classified and cls is None:
                continue

            world = obj.evaluated_get(depsgraph).matrix_world
            position, rotation, _ = world.decompose()
            if self.position_relative:
                # If the position required is relative to the camera origin, apply the world matrix and then
                # subtract the origin
                position = world_to_camera @ (position - camera_origin)
            if self.rotation_relative:
                rotation = world_to_camera @ rotation

            labels.add(Label(name, cls, annotation_type="pose", is_entity=False,
                             pose=PoseAnnotation(tuple(position), tuple(rotation.normalized()))))
        return labels

    def get_estimated_visibility(self) -> dict:
        return {}

    def get_visible_entities(self) -> tuple:
        return ()
