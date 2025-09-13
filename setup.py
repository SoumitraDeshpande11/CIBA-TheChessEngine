from setuptools import setup, find_packages

setup(
    name="ciba_chess",
    version="0.1.0",
    packages=find_packages(),
    install_requires=[
        'chess>=1.9.4',
        'numpy>=1.21.0',
        'torch>=1.9.0',
        'psutil>=5.9.0',
    ],
    python_requires='>=3.8',
) 