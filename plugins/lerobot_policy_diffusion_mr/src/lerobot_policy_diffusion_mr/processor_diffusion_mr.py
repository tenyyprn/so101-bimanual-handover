"""Pre/post-processors: identical to Diffusion Policy (normalisation only; images are resized in the model)."""

from lerobot.policies.diffusion.processor_diffusion import make_diffusion_pre_post_processors


def make_diffusion_mr_pre_post_processors(config, dataset_stats=None):
    return make_diffusion_pre_post_processors(config, dataset_stats=dataset_stats)
