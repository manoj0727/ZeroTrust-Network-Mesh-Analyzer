"""Setup configuration for Zero-Trust Network Mesh Analyzer."""

import os
from setuptools import setup, find_packages

def read(fname):
    """Read file content."""
    return open(os.path.join(os.path.dirname(__file__), fname)).read()

def read_requirements(fname):
    """Read requirements file."""
    with open(fname) as f:
        return [line.strip() for line in f if line.strip() and not line.startswith('#')]

setup(
    name="zero-trust-network-mesh-analyzer",
    version="1.0.0",
    author="Your Name",
    author_email="your.email@example.com",
    description="Enterprise-grade Zero-Trust Network Mesh Analyzer for Cisco environments",
    long_description=read("README.md"),
    long_description_content_type="text/markdown",
    url="https://github.com/yourusername/zero-trust-network-mesh-analyzer",
    packages=find_packages(where="src"),
    package_dir={"": "src"},
    classifiers=[
        "Development Status :: 4 - Beta",
        "Intended Audience :: System Administrators",
        "Topic :: System :: Networking",
        "Topic :: Security",
        "License :: OSI Approved :: MIT License",
        "Programming Language :: Python :: 3",
        "Programming Language :: Python :: 3.9",
        "Programming Language :: Python :: 3.10",
        "Programming Language :: Python :: 3.11",
        "Programming Language :: Python :: 3.12",
        "Operating System :: OS Independent",
    ],
    python_requires=">=3.9",
    install_requires=read_requirements("requirements.txt"),
    extras_require={
        "dev": read_requirements("requirements-dev.txt"),
        "test": [
            "pytest>=7.4.0",
            "pytest-cov>=4.1.0",
            "pytest-asyncio>=0.21.0",
            "pytest-mock>=3.11.0",
        ],
    },
    entry_points={
        "console_scripts": [
            "ztna=zero_trust_analyzer.cli:main",
            "ztna-api=zero_trust_analyzer.api.server:main",
        ],
    },
    include_package_data=True,
    package_data={
        "zero_trust_analyzer": ["config/*.yaml", "config/*.json"],
    },
    zip_safe=False,
)