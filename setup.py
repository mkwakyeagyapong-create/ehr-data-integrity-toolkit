from setuptools import setup, find_packages

setup(
    name="ehr-data-integrity-toolkit",
    version="0.1.0",
    author="Michael Kwakye Agyapong",
    author_email="mkwakyeagyapong@gmail.com",
    description="Open-access toolkit for EHR data validation, quality scoring, and integrity monitoring in underserved healthcare settings",
    long_description=open("README.md").read(),
    long_description_content_type="text/markdown",
    url="https://github.com/mkagyapong/ehr-data-integrity-toolkit",
    packages=find_packages(),
    python_requires=">=3.8",
    install_requires=[
        "pandas>=2.0.0", "numpy>=1.24.0", "pyyaml>=6.0",
        "jinja2>=3.1.0", "python-dateutil>=2.8.0", "openpyxl>=3.1.0",
    ],
    entry_points={
        "console_scripts": [
            "ehr-integrity=src.cli:main",
        ],
    },
    classifiers=[
        "Development Status :: 3 - Alpha",
        "Intended Audience :: Healthcare Industry",
        "Intended Audience :: Science/Research",
        "License :: OSI Approved :: MIT License",
        "Programming Language :: Python :: 3",
        "Topic :: Scientific/Engineering :: Medical Science Apps.",
    ],
    keywords="ehr data-integrity healthcare validation quality critical-access-hospital fqhc long-term-care",
)
