"""
DR-Tulu Research Agent Module

This module provides the core research agent functionality using
the official DR-Tulu library with MCP tool backends.
"""

from agent.core import ResearchAgent
from agent.prompts import SYSTEM_PROMPT, ADDITIONAL_INSTRUCTIONS

__all__ = ["ResearchAgent", "SYSTEM_PROMPT", "ADDITIONAL_INSTRUCTIONS"]

