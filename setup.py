from setuptools import find_packages, setup

setup(
    name='LLD-Supervisor',
    version='1.0.0',
    packages=find_packages(),
    install_requires=[
        'docker==7.1.0',
        'pika==1.3.2',
    ],
)
