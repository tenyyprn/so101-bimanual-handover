from dataclasses import dataclass

from lerobot.configs.policies import PreTrainedConfig
from lerobot.policies.diffusion.configuration_diffusion import DiffusionConfig


@PreTrainedConfig.register_subclass("diffusion_mr")
@dataclass
class DiffusionMRConfig(DiffusionConfig):
    # Every image is resized to this (H, W) before the cameras are stacked; required for this variant.
    resize_shape: tuple[int, int] | None = (240, 320)

    def validate_features(self) -> None:
        if self.resize_shape is None:
            raise ValueError("diffusion_mr needs resize_shape: images of different sizes are resized to it.")
        if len(self.image_features) == 0 and self.env_state_feature is None:
            raise ValueError("You must provide at least one image or the environment state among the inputs.")
