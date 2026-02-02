"""
Setup script for Screen Translator application.
"""

from setuptools import setup, find_packages
from pathlib import Path

# Read README for long description
readme_file = Path(__file__).parent / "README.md"
long_description = readme_file.read_text(encoding='utf-8') if readme_file.exists() else ""

setup(
    name="screen-translator",
    version="1.0.0",
    description="Real-time screen translation application with OCR and AI inpainting",
    long_description=long_description,
    long_description_content_type="text/markdown",
    author="Your Name",
    author_email="your.email@example.com",
    url="https://github.com/yourusername/screen-translator",
    packages=find_packages(exclude=["tests", "tests.*"]),
    python_requires=">=3.12",
    install_requires=[
        "mss>=9.0.1",
        "paddleocr>=2.7.0",
        "easyocr>=1.7.0",
        "deep-translator>=1.11.4",
        "opencv-python>=4.8.1",
        "Pillow>=10.1.0",
        "numpy>=1.26.0",
        "pystray>=0.19.5",
        "keyboard>=0.13.5",
    ],
    extras_require={
        "ai": [
            "lama-cleaner>=1.2.0",
            "transformers>=4.35.0",
        ],
        "dev": [
            "pytest>=7.4.0",
            "pytest-cov>=4.1.0",
            "black>=23.0.0",
            "flake8>=6.0.0",
        ],
    },
    entry_points={
        "console_scripts": [
            "screen-translator=main:main",
        ],
    },
    classifiers=[
        "Development Status :: 4 - Beta",
        "Intended Audience :: End Users/Desktop",
        "License :: OSI Approved :: MIT License",
        "Programming Language :: Python :: 3",
        "Programming Language :: Python :: 3.12",
        "Topic :: Multimedia :: Graphics",
        "Topic :: Text Processing :: Linguistic",
    ],
    include_package_data=True,
    zip_safe=False,
)
