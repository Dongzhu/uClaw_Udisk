import sys, os, traceback
sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
from pathlib import Path
from king_tools.finance_tools import FinanceTools
ft = FinanceTools(Path("d:/dev/uClaw_Udisk"))

try:
    data = ft.fetch_stock_data("600519", "1y", "1d")
    print("1. fetch OK, source:", data.get("source"), "rows:", len(data.get("data",[])))
    ind = ft.calculate_indicators(data["data"])
    print("2. calc OK:", ind.get("success"), "rows:", len(ind.get("data",[])))
    bt = ft.run_backtest(ind["data"], "ma_cross", 100000)
    print("3. bt OK:", bt.get("success"), "metrics:", bt.get("metrics"))
    report = ft.generate_report(bt)
    print("4. report OK:", report)
    html_report = ft.generate_html_report(bt, "600519", data.get("source", "unknown"))
    print("5. html OK:", html_report)
except Exception as e:
    traceback.print_exc()
