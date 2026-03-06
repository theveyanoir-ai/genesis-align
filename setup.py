from setuptools import setup, find_packages

setup(
    name='align',
    version='0.1.0',
    packages=find_packages(),
    include_package_data=True,
    install_requires=[
        'anthropic',
        'click',
    ],
    entry_points={
        'console_scripts': [
            'align = align_cli:cli',
        ],
    },
    author='Veya Noir',
    author_email='theveyanoir@gmail.com',
    description='ALIGN: An Agent Constitution Auditor',
    long_description=open('README.md').read(),
    long_description_content_type='text/markdown',
    url='https://github.com/veyanoir/align', # Placeholder, replace with actual repo
    classifiers=[
        'Programming Language :: Python :: 3',
        'License :: OSI Approved :: MIT License',
        'Operating System :: OS Independent',
    ],
    python_requires='>=3.11',
)
