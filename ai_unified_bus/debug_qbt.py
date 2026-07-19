import sys, os
sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
from pathlib import Path
from core.tool_bus import ToolBus
tb = ToolBus(Path("d:/dev/uClaw_Udisk"))
print("tools:", list(tb.tools.keys()))
print()
r = tb.execute("quant_backtest", symbol="600519", strategy="ma_cross", initial_capital=100000, period="1y")
print("success:", r.success)
print("data keys:", list(r.data.keys()) if isinstance(r.data, dict) else type(r.data))
print("error:", r.error)
print("artifacts:", r.artifacts)
print()
d = r.to_dict()
print("to_dict artifacts:", d.get("artifacts"))
