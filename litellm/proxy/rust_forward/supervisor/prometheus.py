import tempfile
from collections.abc import Mapping, MutableMapping
from pathlib import Path
from typing import Final

import yaml

from litellm.proxy.prometheus_cleanup import (
    configured_directory,
    prepare_shared_directory,
    prometheus_callback_configured,
)


def _litellm_settings(config_path: str) -> Mapping[str, object] | None:
    try:
        loaded: Final = yaml.safe_load(Path(config_path).read_text())
    except (OSError, yaml.YAMLError):
        return None
    settings: Final = loaded.get("litellm_settings") if isinstance(loaded, Mapping) else None
    return settings if isinstance(settings, Mapping) else None


def shared_multiproc_dir(config_path: str | None, environ: MutableMapping[str, str]) -> str | None:
    """Prepare the ``PROMETHEUS_MULTIPROC_DIR`` that Rust and every Python worker write their samples to when the
    config file Rust reads names prometheus, before either child starts, so both inherit it and Python's scrape
    merges the calls Rust answered. Rust records metrics only for that file's callbacks, so without it, or with
    a file it cannot parse, nothing is prepared and the Python child sets the directory up as it would alone.
    Without an operator directory each supervisor gets its own new one, so starting a second proxy on the host
    never wipes the files of one already running.
    """
    if config_path is None or not prometheus_callback_configured(_litellm_settings(config_path)):
        return None
    if configured_directory(environ) is None:
        environ["PROMETHEUS_MULTIPROC_DIR"] = tempfile.mkdtemp(prefix="litellm_prometheus_multiproc_")
    return prepare_shared_directory(environ)
