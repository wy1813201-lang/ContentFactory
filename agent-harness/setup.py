from setuptools import setup, find_namespace_packages

setup(
    name="cli-anything-contentfactory",
    version="0.1.0",
    packages=find_namespace_packages(include=["cli_anything.*"]),
    install_requires=["click"],
    entry_points={
        "console_scripts": [
            "cli-anything-contentfactory=cli_anything.contentfactory.contentfactory_cli:cli",
        ],
    },
)
