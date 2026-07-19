import sys, os
sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
from pathlib import Path
from king_tools.finance_tools import FinanceTools
ft = FinanceTools(Path("d:/dev/uClaw_Udisk"))

print("=== 1. fetch_stock_data ===")
data = ft.fetch_stock_data("600519", "1y", "1d")
print("success:", data.get("success"), "source:", data.get("source"), "rows:", len(data.get("data",[])))

if data.get("success"):
    print("\n=== 2. calculate_indicators ===")
    ind = ft.calculate_indicators(data["data"])
    print("success:", ind.get("success"), "rows:", len(ind.get("data",[])))
    
    if ind.get("success"):
        print("\n=== 3. run_backtest ===")
        bt = ft.run_backtest(ind["data"], "ma_cross", 100000)
        print("success:", bt.get("success"))
        print("keys:", list(bt.keys()))
        if bt.get("success"):
            print("metrics:", bt.get("metrics",{}))
            
            print("\n=== 4. generate_report ===")
            rep = ft.generate_report(bt)
            print("rep keys:", list(rep.keys()), "path:", rep.get("path"))
            
            print("\n=== 5. generate_html_report ===")
            html_rep = ft.generate_html_report(bt, "600519", data.get("source","mock"))
            print("html_rep keys:", list(html_rep.keys()), "path:", html_rep.get("path"))
            if html_rep.get("path"):
                fp = Path("d:/dev/uClaw_Udisk")/html_rep["path"]
                print("file exists:", fp.exists(), "size:", fp.stat().st_size if fp.exists() else 0)
