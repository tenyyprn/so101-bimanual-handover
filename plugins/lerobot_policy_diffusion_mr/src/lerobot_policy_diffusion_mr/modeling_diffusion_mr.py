import torch
import torchvision.transforms.functional as TF
from torch import Tensor

from lerobot.policies.diffusion.modeling_diffusion import DiffusionPolicy

from .configuration_diffusion_mr import DiffusionMRConfig


class DiffusionMRPolicy(DiffusionPolicy):
    config_class = DiffusionMRConfig
    name = "diffusion_mr"

    def _resize_images(self, batch: dict[str, Tensor]) -> dict[str, Tensor]:
        """Resize every camera image (..., C, H, W) to config.resize_shape so the cameras can be stacked.
        The stock model then applies its own resize (now a no-op) and crop."""
        if not self.config.image_features:
            return batch
        batch = dict(batch)
        size = list(self.config.resize_shape)
        for key in self.config.image_features:
            if key in batch and tuple(batch[key].shape[-2:]) != tuple(size):
                x = batch[key]
                lead = x.shape[:-3]  # (B,) or (B, n_obs_steps); interpolate needs (N, C, H, W)
                x = TF.resize(x.reshape(-1, *x.shape[-3:]), size, antialias=True)
                batch[key] = x.reshape(*lead, *x.shape[-3:])
        return batch

    @torch.no_grad()
    def predict_action_chunk(self, batch: dict[str, Tensor], noise: Tensor | None = None) -> Tensor:
        return super().predict_action_chunk(self._resize_images(batch), noise=noise)

    @torch.no_grad()
    def select_action(self, batch: dict[str, Tensor], noise: Tensor | None = None) -> Tensor:
        return super().select_action(self._resize_images(batch), noise=noise)

    def forward(self, batch: dict[str, Tensor]) -> tuple[Tensor, None]:
        return super().forward(self._resize_images(batch))
