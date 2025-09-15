#!/usr/bin/env python3
"""
Setup script для проекта тестирования InSPyReNet
"""

from setuptools import setup, find_packages
import os

# Чтение README
def read_readme():
    with open("README.md", "r", encoding="utf-8") as fh:
        return fh.read()

# Чтение requirements
def read_requirements():
    with open("requirements.txt", "r", encoding="utf-8") as fh:
        return [line.strip() for line in fh if line.strip() and not line.startswith("#")]

setup(
    name="inspyrenet-testing",
    version="0.1.0",
    author="Nikita",
    author_email="nikita@example.com",
    description="Тестирование InSPyReNet для вырезки товаров с фона",
    long_description=read_readme(),
    long_description_content_type="text/markdown",
    url="https://github.com/plemeri/InSPyReNet",
    packages=find_packages(),
    classifiers=[
        "Development Status :: 3 - Alpha",
        "Intended Audience :: Developers",
        "License :: OSI Approved :: MIT License",
        "Operating System :: OS Independent",
        "Programming Language :: Python :: 3",
        "Programming Language :: Python :: 3.8",
        "Programming Language :: Python :: 3.9",
        "Programming Language :: Python :: 3.10",
        "Topic :: Scientific/Engineering :: Artificial Intelligence",
        "Topic :: Multimedia :: Graphics :: Graphics Conversion",
    ],
    python_requires=">=3.8",
    install_requires=read_requirements(),
    extras_require={
        "dev": [
            "pytest>=6.0",
            "pytest-cov>=2.0",
            "black>=21.0",
            "flake8>=3.8",
            "mypy>=0.800",
        ],
        "notebook": [
            "jupyter>=1.0",
            "ipywidgets>=7.0",
        ],
    },
    entry_points={
        "console_scripts": [
            "inspyrenet-test=src.main:main",
            "inspyrenet-demo=src.test_demo:run_demo",
        ],
    },
    include_package_data=True,
    package_data={
        "": ["*.md", "*.txt", "*.yaml", "*.yml"],
    },
)







