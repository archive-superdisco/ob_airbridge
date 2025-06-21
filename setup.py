#!/usr/bin/env python3

from setuptools import setup, find_packages

setup(
    name="airbridge",
    version="0.1.0",
    description="Configuration-Driven Airbyte Cloud Data Integration Pipelines",
    author="Airbridge Team",
    packages=find_packages(where="src"),
    package_dir={"": "src"},
    python_requires=">=3.11",
    install_requires=[
        "docker>=6.1.3",
        "filelock>=3.12.2",
        "requests>=2.25.0",
        "pyyaml>=6.0.0",
    ],
    extras_require={
        "dev": [
            "pytest>=7.4.0",
            "mock>=5.1.0",
            "coverage>=7.3.0",
            "orjson>=3.9.15",
            "pytest-mock>=3.11.1",
        ]
    },
    entry_points={
        "console_scripts": [
            "airbridge=airbridge.run:main",
            "airbridge-server=airbridge.web_server:run_server",
        ],
    },
    classifiers=[
        "Development Status :: 3 - Alpha",
        "Intended Audience :: Developers",
        "License :: OSI Approved :: MIT License",
        "Programming Language :: Python :: 3",
        "Programming Language :: Python :: 3.11",
    ],
) 