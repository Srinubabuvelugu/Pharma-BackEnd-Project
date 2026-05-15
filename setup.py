from setuptools import setup, find_packages
from typing import List

HYPHEN_E_DOT = '-e .'

def get_requirements(file_path: str) -> List[str]:
    requirements = []
    with open(file_path) as file_obj:
        requirements = file_obj.readlines()
        requirements = [req.strip() for req in requirements]

        # remove editable install
        requirements = [req for req in requirements if req != HYPHEN_E_DOT]

    return requirements


setup(
    name="jeevan-raksha-pharmacy",
    version="0.0.1",
    author="Babu",
    author_email="srinubabu1911@gmail.com",
    install_requires=get_requirements("requirements.txt"),
    packages=find_packages(),
)