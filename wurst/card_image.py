from textual.filter import LineFilter
from textual_image.renderable.tgp import Image as KittyRenderable
from textual_image.widget import TGPImage


class CardImage(TGPImage, Renderable=KittyRenderable):
    def get_line_filters(self) -> tuple[LineFilter, ...]:
        return ()
