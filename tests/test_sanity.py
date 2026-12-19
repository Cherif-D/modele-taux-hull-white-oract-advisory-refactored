"""Sanity checks tres simples sur la presence des fichiers essentiels."""

import os


def test_project_layout_exists():
    """Le depot doit contenir les fichiers minimaux pour tourner."""

    required = [
        "run_all.py",
        "config.yaml",
        "src/curve_builder.py",
        "src/calibration.py",
        "src/simulation.py",
    ]
    for path in required:
        assert os.path.exists(path), f"Missing {path}"
