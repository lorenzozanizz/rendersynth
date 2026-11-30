"""


"""
from enum import Enum

class SupportedFormats(Enum):
    """

    """

    #
    ULTRALYTICS_YOLO = "Ultralytics YOLO"
    COCO = "COCO"
    COCO_POLYGON = "COCO Polygon"
    COCO_KEYPOINTS = "COCO Keypoints"
    PASCAL_VOC = "Pascal VOC"
    CVAT_XML_IMAGES = "CVAT XML Images"

    # Point clouds .pcd with varying degrees of detail
    PCD_CLASS_COLOR = "PCD Class Color"
    PCD_CLASS = "PCD Class"
    PCD = "PCD"

    SEGMENTATION = "Segmentation"

    #
    SIX_DIM = "6D Position + Rotation"
    THERMAL = "Thermal (Experimental)"
    DEPTH_PNG = "Depth"
    NORMAL = "Normal"

from .coco_strategy import *
from .yolo_strategy import *
from .pascal_strategy import *
from .cvat_xml_strategy import *
from .pcloud_strategy import *
from .depth_strategy import *
from .nmap_strategy import *
from .media_strategy import *
from .segmentation_strategy import *
from .pose_strategy import *
