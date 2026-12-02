#!/usr/bin/env python3
"""setup.py for cli-anything-sumo. Install with: pip install -e ."""

from setuptools import find_namespace_packages, setup

with open("cli_anything/sumo/README.md", encoding="utf-8") as fh:
    long_description = fh.read()

setup(
    name="cli-anything-sumo",
    version="1.0.0",
    author="cli-anything contributors",
    description="CLI harness for Eclipse SUMO traffic simulation. Requires: Eclipse SUMO (pip install eclipse-sumo)",
    long_description=long_description,
    long_description_content_type="text/markdown",
    url="https://github.com/HKUDS/CLI-Anything",
    packages=find_namespace_packages(include=["cli_anything.*"]),
    python_requires=">=3.10",
    install_requires=["click>=8.0.0", "prompt-toolkit>=3.0.0"],
    extras_require={"sumo": ["eclipse-sumo"], "dev": ["pytest>=7.0.0"]},
    entry_points={"console_scripts": ["cli-anything-sumo=cli_anything.sumo.sumo_cli:cli"]},
    package_data={"cli_anything.sumo": ["skills/*.md", "README.md"]},
    include_package_data=True,
    zip_safe=False,
)
