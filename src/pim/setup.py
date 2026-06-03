#!/usr/bin/env python
# --------------------------------------------------------------------------------------------
# Copyright (c) Microsoft Corporation. All rights reserved.
# Licensed under the MIT License. See License.txt in the project root for license information.
# --------------------------------------------------------------------------------------------

from setuptools import setup, find_packages

VERSION = "0.1.0"

CLASSIFIERS = [
    "Development Status :: 4 - Beta",
    "Intended Audience :: Developers",
    "Intended Audience :: System Administrators",
    "Programming Language :: Python",
    "Programming Language :: Python :: 3",
    "Programming Language :: Python :: 3.8",
    "Programming Language :: Python :: 3.9",
    "Programming Language :: Python :: 3.10",
    "Programming Language :: Python :: 3.11",
    "Programming Language :: Python :: 3.12",
    "Programming Language :: Python :: 3.13",
    "License :: OSI Approved :: MIT License",
]

setup(
    name="az-pim",
    version=VERSION,
    description="Azure CLI extension for managing Privileged Identity Management (PIM) role assignments.",
    long_description="Azure CLI extension for managing PIM eligible and active role assignments, "
                     "including activating and deactivating roles.",
    license="MIT",
    author="Lars Johan Nybø", 
    author_email="azpycli@microsoft.com",
    url="https://github.com/Azure/azure-cli-extensions",
    classifiers=CLASSIFIERS,
    packages=find_packages(exclude=["tests", "tests.*"]),
    package_data={
        "azext_pim": [
            "azext_metadata.json",
        ]
    },
    install_requires=[],
    python_requires=">=3.8",
)
