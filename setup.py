#!/usr/bin/env python3
"""Setup configuration for SpaceSense."""

import os
import sys

from setuptools import find_packages, setup

# Read the version from the package
here = os.path.abspath(os.path.dirname(__file__))
about: dict = {}
with open(os.path.join(here, "spacesense", "__init__.py"), "r", encoding="utf-8") as f:
    for line in f:
        if line.startswith("__version__"):
            exec(line, about)  # noqa: S102
            break

setup(
    name="spacesense",
    version=about.get("__version__", "1.0.0"),
    description="Lightweight WiFi Spatial Intelligence Sensing Engine",
    long_description=(
        "SpaceSense detects human presence, recognizes activities, and provides "
        "spatial awareness through WiFi RSSI signal analysis. No cameras required. "
        "Privacy preserving. Zero external dependencies."
    ),
    long_description_content_type="text/plain",
    author="SpaceSense Team",
    license="MIT",
    url="https://github.com/spacesense/spacesense",
    packages=find_packages(),
    python_requires=">=3.8",
    install_requires=[],
    extras_require={
        "dev": [],
    },
    entry_points={
        "console_scripts": [
            "spacesense=cli:main",
        ],
    },
    classifiers=[
        "Development Status :: 4 - Beta",
        "Intended Audience :: Developers",
        "Intended Audience :: Science/Research",
        "License :: OSI Approved :: MIT License",
        "Operating System :: OS Independent",
        "Programming Language :: Python :: 3",
        "Programming Language :: Python :: 3.8",
        "Programming Language :: Python :: 3.9",
        "Programming Language :: Python :: 3.10",
        "Programming Language :: Python :: 3.11",
        "Programming Language :: Python :: 3.12",
        "Topic :: Scientific/Engineering",
        "Topic :: System :: Monitoring",
    ],
    keywords="wifi rssi sensing presence detection activity recognition iot",
)
