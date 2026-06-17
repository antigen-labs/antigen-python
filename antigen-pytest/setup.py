from setuptools import setup, find_packages

with open("README.md", "r", encoding="utf-8") as fh:
    long_description = fh.read()

setup(
    name="antigen",
    version="1.0.0",
    author="Antigen",
    description="Antigen pytest adapter — thin glue over the language-neutral fault-simulation engine",
    long_description=long_description,
    long_description_content_type="text/markdown",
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
        "Programming Language :: Python :: 3.11",
        "Topic :: Software Development :: Testing",
    ],
    python_requires=">=3.8",
    # The adapter is glue: it captures `requests` traffic and talks the engine protocol over
    # http.client (stdlib). Mutation/scoring/report all live in the spawned engine jar, so there
    # are no YAML/CLI runtime deps here.
    install_requires=[
        "requests>=2.25.0",
    ],
    extras_require={
        "dev": [
            "pytest>=6.0.0",
            "black>=21.0.0",
            "flake8>=3.8.0",
        ]
    },
    entry_points={
        "pytest11": [
            "antigen = antigen.pytest_plugin",
        ],
    },
)