"""LeRobot plugin: `--policy.type=diffusion_mr`, Diffusion Policy for cameras with different resolutions.

LeRobot's Diffusion Policy stacks all camera images into one tensor before its own resize, so every camera must
have the same shape. Our bimanual setup has a 640x480 top camera and two 640x360 wrist cameras (USB bandwidth),
so this variant resizes each image to `resize_shape` first. Everything else is the stock Diffusion Policy.
"""

from .configuration_diffusion_mr import DiffusionMRConfig

__all__ = ["DiffusionMRConfig"]
