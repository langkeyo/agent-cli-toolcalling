# AI Agent CLI Project Context

## General Instructions

- When generating new code, please follow Python best practices and PEP 8 standards
- Ensure all new functions and classes have docstrings explaining their purpose
- Prefer clear, readable code over clever one-liners
- All code should be compatible with Python 3.8+

## Project Structure

- `agent_cli.py`: Main CLI entry point following Gemini CLI standards
- `agent_core.py`: Core AI agent logic handling model communication and tools
- `tools/`: Directory containing various tool implementations
- `knowledge_base/`: Module for persistent knowledge storage
- `fastmcp_integration.py`: Integration with Model Context Protocol
- `fastmcp_tools.py`: MCP tool definitions
- `mcp.config.json`: Configuration for MCP servers
- `requirements.txt`: Project dependencies
- `setup.py`: Package setup configuration

## Coding Style

- Use 4 spaces for indentation
- Function and variable names should be in snake_case
- Class names should be in PascalCase
- Private members should be prefixed with an underscore (_)

## Dependencies and Tools

- This project uses Ollama for local AI model execution
- Default model is qwen3:8b, but can be configured via environment variables
- Tools include file operations, command execution, web searching, and time utilities
- MCP integration allows for extensible tools and capabilities

## Regarding New Features:

- New tools should be added to the `tools/` directory following the existing pattern
- MCP integration should be maintained for extensibility
- Configuration should remain flexible and follow Gemini CLI standards
- Documentation should be updated when adding new functionality

## Specific Components: `tools/`

- `tool_manager.py`: Manages registration and execution of tools
- `prompt_builder.py`: Constructs prompts for AI interaction
- `response_parser.py`: Parses and processes AI responses
- Other files implement specific tool categories

## Security Considerations

- Tool execution should be monitored and potentially require confirmation
- File operations should be limited to safe directories
- Command execution should avoid interactive commands to prevent hanging

This context provides guidelines for AI interactions with this project.