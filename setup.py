# setup.py 构造器

from setuptools import setup, find_packages

setup(
    name='ai-agent-cli-mcp',
    version='0.2.0',
    description='基于MCP标准的AI智能体命令行工具',
    author='老哥和小弟',
    packages=find_packages(),
    install_requires=[
        'requests',
        'beautifulsoup4'
    ],
    entry_points={
        'console_scripts': [
            'agent-mcp=agent_cli:main'
        ]
    },
    python_requires='>=3.8',
    include_package_data=True,
    package_data={
        '': ['mcp.config.json']
    }
)