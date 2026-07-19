#!/usr/bin/env python3
# -*- coding: utf-8 -*-
"""
uClaw v3.1 单Agent直连
用法: single_agent.py [agent_id]
agent_id: coder/analyst/writer/researcher/lawyer/doctor/teacher/translator/designer/devops/data_scientist
"""
import sys
import os
import asyncio
import importlib.util
from pathlib import Path

agent_script = Path(__file__).parent / "uclaw-agent.py"
agent_id = sys.argv[1] if len(sys.argv) > 1 else "coder"

spec = importlib.util.spec_from_file_location("uclaw_agent", str(agent_script))
mod = importlib.util.module_from_spec(spec)
spec.loader.exec_module(mod)
asyncio.run(mod.interactive_shell(agent_id))
