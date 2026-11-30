""" Draw the projected origin and local axes of each pose. """

from dataclasses import replace
from math import isfinite

from ..generator.data_structure import Label
from ...utils.images import PixelCanvas, draw_line, draw_thick_pixel
from .base import PreviewRenderer, PreviewStyle
from .common import draw_label_text
from .registry import PreviewRendererRegistry


@PreviewRendererRegistry.register
class PosePreviewRenderer(PreviewRenderer):
    """ The main class in charge of displaying the three axis for each object being shown and
    its label in the scene
    """

    @staticmethod
    def annotation_types() -> tuple[str, ...]:
        return ("pose",)

    def render(self, canvas: PixelCanvas, label: Label, color: tuple,
               width: int, height: int, style: PreviewStyle):
        """ Render an object's position and rotation in the canvas with an axis """

        points = label.pose.preview_points if label.pose else None
        if not points:
            return None

        # The three colors for the axis BLUE, GREEN, RED for the three axis in the preview
        # renderer
        AXIS_COLORS = ((1, 0, 0, 1), (0, 1, 0, 1), (0, 0, 1, 1))

        x, y, depth = points[0]
        if not all(isfinite(v) for v in points[0]) or depth <= 0 or not (0 <= x <= 1 and 0 <= y <= 1):
            return None

        origin = (int(x * (width - 1)), int(y * (height - 1)))
        if style.show_geometry:
            # Three axis, rotated according to the correct rotation fo teh object
            for endpoint, axis_color in zip(points[1:], AXIS_COLORS):
                ex, ey, ez = endpoint
                if not all(isfinite(v) for v in endpoint) or ez <= 0:
                    continue

                # Clip each axis at the image boundary before rasterizing it.
                dx, dy = ex - x, ey - y
                fraction = 1.0
                for start, delta in ((x, dx), (y, dy)):
                    if delta > 0:
                        fraction = min(fraction, (1 - start) / delta)
                    elif delta < 0:
                        fraction = min(fraction, -start / delta)
                end = ((x + dx * fraction) * (width - 1), (y + dy * fraction) * (height - 1))
                draw_line(canvas.pixels, origin, end, axis_color, width, height, line_width=style.geometry_line_width)

            draw_thick_pixel(canvas.pixels, color, *origin, 8, width, height)

        text_style = replace(style, show_visibility=False,
                             show_class_name_or_id=style.show_class_name_or_id if label.cls else "none")
        # Put the label for the object names
        draw_label_text(canvas, label, color, origin[0], origin[1], min(width - 1, origin[0] + 160), origin[1], text_style)
        return None
