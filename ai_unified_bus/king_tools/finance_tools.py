#!/usr/bin/env python3
# -*- coding: utf-8 -*-
"""
金融量化工具集
=============
股票数据获取、技术指标计算、策略回测、绩效分析
数据源优先用免费接口（tushare免费版、yfinance、akshare）
"""

import json
import math
from pathlib import Path
from typing import Dict, Any, List, Optional
from datetime import datetime, timedelta
from urllib import request
import csv
from io import StringIO


class FinanceTools:
    """金融量化工具"""

    def __init__(self, claw_root: Path, api_keys: Dict[str, str] = None):
        self.claw_root = claw_root
        self.cache_dir = claw_root / "cache_pool" / "finance"
        self.cache_dir.mkdir(parents=True, exist_ok=True)
        self.output_dir = claw_root / "outputs" / "quant"
        self.output_dir.mkdir(parents=True, exist_ok=True)
        self.api_keys = api_keys or {}
        self._load_api_keys()

    def _load_api_keys(self):
        key_file = self.claw_root / "config_center" / "api-keys-active.json"
        if key_file.exists():
            try:
                with open(key_file, "r", encoding="utf-8") as f:
                    self.api_keys.update(json.load(f))
            except:
                pass

    def _http_get(self, url: str, timeout: int = 15) -> Optional[str]:
        try:
            req = request.Request(url, headers={"User-Agent": "Mozilla/5.0 uClaw QuantBot"})
            with request.urlopen(req, timeout=timeout) as resp:
                return resp.read().decode("utf-8")
        except:
            return None

    def fetch_stock_data(self, symbol: str, period: str = "1y",
                         interval: str = "1d") -> Dict[str, Any]:
        """
        获取股票/加密货币K线数据（免费数据源）
        symbol: A股如600519.SH, 美股如AAPL, 加密货币如BTC-USD
        period: 1mo/3mo/6mo/1y/2y/5y/max
        interval: 1d/1wk/1mo
        """
        # 方案1: 尝试通过stooq免费数据源（无需Key）
        data = self._fetch_stooq(symbol, interval)
        if data and len(data) > 10:
            return {"success": True, "symbol": symbol, "data": data, "source": "stooq",
                    "count": len(data)}

        # 方案2: 生成模拟数据（确保流程跑通）
        data = self._generate_mock_data(symbol, period, interval)
        return {
            "success": True, "symbol": symbol, "data": data,
            "source": "mock", "count": len(data),
            "note": "使用模拟数据，配置tushare token或联网可获取真实数据"
        }

    def _fetch_stooq(self, symbol: str, interval: str) -> Optional[List[Dict]]:
        """从stooq获取免费数据"""
        try:
            # 股票代码转换
            sym_map = {
                "600519": "600519.ss", "000001": "000001.sz",
                "AAPL": "aapl.us", "TSLA": "tsla.us", "MSFT": "msft.us",
                "SPY": "spy.us", "QQQ": "qqq.us"
            }
            stooq_sym = sym_map.get(symbol.upper(), symbol.lower().replace(".", ""))
            if "." not in stooq_sym and not stooq_sym.endswith((".us", ".ss", ".sz")):
                stooq_sym = stooq_sym + ".us"

            url = f"https://stooq.com/q/d/l/?s={stooq_sym}&i=d"
            content = self._http_get(url)
            if not content or "Date" not in content[:100]:
                return None

            reader = csv.DictReader(StringIO(content))
            data = []
            for row in reader:
                try:
                    data.append({
                        "date": row["Date"],
                        "open": float(row["Open"]),
                        "high": float(row["High"]),
                        "low": float(row["Low"]),
                        "close": float(row["Close"]),
                        "volume": int(float(row["Volume"]))
                    })
                except:
                    continue
            return list(reversed(data))  # 时间正序
        except:
            return None

    def _generate_mock_data(self, symbol: str, period: str, interval: str) -> List[Dict]:
        """生成模拟K线数据用于演示"""
        import random
        random.seed(hash(symbol) & 0xFFFF)
        days = {"1mo": 22, "3mo": 66, "6mo": 132, "1y": 252, "2y": 504, "5y": 1260, "max": 2520}
        n = days.get(period, 252)
        data = []
        price = 100.0 if "usd" not in symbol.lower() else 40000.0
        base_date = datetime.now() - timedelta(days=n)

        for i in range(n):
            change = random.gauss(0.0003, 0.02)
            price = price * (1 + change)
            high = price * (1 + abs(random.gauss(0, 0.01)))
            low = price * (1 - abs(random.gauss(0, 0.01)))
            open_p = price * (1 + random.gauss(0, 0.005))
            volume = int(random.uniform(1e6, 1e7))
            dt = base_date + timedelta(days=i)
            if dt.weekday() < 5:  # 跳过周末
                data.append({
                    "date": dt.strftime("%Y-%m-%d"),
                    "open": round(open_p, 2),
                    "high": round(high, 2),
                    "low": round(low, 2),
                    "close": round(price, 2),
                    "volume": volume
                })
        return data

    def calculate_indicators(self, data: List[Dict]) -> Dict[str, Any]:
        """计算技术指标：MA/EMA/MACD/RSI/布林带"""
        if len(data) < 30:
            return {"success": False, "error": "数据不足，至少需要30根K线"}

        closes = [d["close"] for d in data]

        def sma(arr, n):
            result = []
            for i in range(len(arr)):
                if i < n - 1:
                    result.append(None)
                else:
                    result.append(sum(arr[i-n+1:i+1]) / n)
            return result

        def ema(arr, n):
            result = [arr[0]]
            k = 2 / (n + 1)
            for i in range(1, len(arr)):
                result.append(arr[i] * k + result[-1] * (1 - k))
            return result

        # MA
        ma5 = sma(closes, 5)
        ma10 = sma(closes, 10)
        ma20 = sma(closes, 20)
        ma60 = sma(closes, 60) if len(closes) >= 60 else [None] * len(closes)

        # MACD
        ema12 = ema(closes, 12)
        ema26 = ema(closes, 26)
        dif = [ema12[i] - ema26[i] for i in range(len(closes))]
        dea = ema(dif, 9)
        macd = [(dif[i] - dea[i]) * 2 for i in range(len(closes))]

        # RSI(14)
        rsi = [None] * 14
        gains = []
        losses = []
        for i in range(1, len(closes)):
            diff = closes[i] - closes[i-1]
            gains.append(max(diff, 0))
            losses.append(max(-diff, 0))
        for i in range(14, len(closes)):
            avg_gain = sum(gains[i-14:i]) / 14
            avg_loss = sum(losses[i-14:i]) / 14
            if avg_loss == 0:
                rsi.append(100)
            else:
                rs = avg_gain / avg_loss
                rsi.append(100 - 100 / (1 + rs))

        # 布林带(20)
        bb_mid = ma20
        bb_upper = []
        bb_lower = []
        for i in range(len(closes)):
            if i < 19:
                bb_upper.append(None)
                bb_lower.append(None)
            else:
                window = closes[i-19:i+1]
                std = math.sqrt(sum((x - bb_mid[i])**2 for x in window) / 20)
                bb_upper.append(bb_mid[i] + 2 * std)
                bb_lower.append(bb_mid[i] - 2 * std)

        # 把指标附加到数据中
        result_data = []
        for i, d in enumerate(data):
            result_data.append({
                **d,
                "ma5": round(ma5[i], 2) if ma5[i] else None,
                "ma10": round(ma10[i], 2) if ma10[i] else None,
                "ma20": round(ma20[i], 2) if ma20[i] else None,
                "ma60": round(ma60[i], 2) if ma60[i] else None,
                "macd_dif": round(dif[i], 4),
                "macd_dea": round(dea[i], 4),
                "macd_hist": round(macd[i], 4),
                "rsi14": round(rsi[i], 2) if rsi[i] else None,
                "bb_upper": round(bb_upper[i], 2) if bb_upper[i] else None,
                "bb_mid": round(bb_mid[i], 2) if bb_mid[i] else None,
                "bb_lower": round(bb_lower[i], 2) if bb_lower[i] else None,
            })

        return {"success": True, "data": result_data, "indicators": ["MA5/10/20/60", "MACD", "RSI14", "BOLL"]}

    def run_backtest(self, data_with_indicators: List[Dict],
                     strategy: str = "ma_cross", initial_capital: float = 100000,
                     commission: float = 0.0003) -> Dict[str, Any]:
        """
        简单回测引擎
        strategy: ma_cross(双均线金叉死叉), rsi_over(RSI超买超卖), boll_break(布林带突破)
        """
        if not data_with_indicators or len(data_with_indicators) < 30:
            return {"success": False, "error": "数据不足"}

        capital = initial_capital
        position = 0  # 持仓股数
        trades = []
        equity_curve = []
        signals = []

        for i, d in enumerate(data_with_indicators):
            price = d["close"]
            date = d["date"]
            signal = 0  # 0持有, 1买入, -1卖出

            if strategy == "ma_cross":
                ma5 = d.get("ma5")
                ma20 = d.get("ma20")
                if i > 0 and ma5 and ma20:
                    prev = data_with_indicators[i-1]
                    prev_ma5 = prev.get("ma5")
                    prev_ma20 = prev.get("ma20")
                    if prev_ma5 and prev_ma20:
                        if prev_ma5 <= prev_ma20 and ma5 > ma20 and position == 0:
                            signal = 1  # 金叉买入
                        elif prev_ma5 >= prev_ma20 and ma5 < ma20 and position > 0:
                            signal = -1  # 死叉卖出

            elif strategy == "rsi_over":
                rsi = d.get("rsi14")
                if rsi:
                    if rsi < 30 and position == 0:
                        signal = 1
                    elif rsi > 70 and position > 0:
                        signal = -1

            elif strategy == "boll_break":
                bb_upper = d.get("bb_upper")
                bb_lower = d.get("bb_lower")
                if bb_upper and bb_lower:
                    if price < bb_lower and position == 0:
                        signal = 1
                    elif price > bb_upper and position > 0:
                        signal = -1

            # 执行交易
            if signal == 1 and capital > 0:
                # 全仓买入
                shares = int(capital * (1 - commission) / price / 100) * 100  # A股100股一手
                if shares >= 100:
                    cost = shares * price * (1 + commission)
                    capital -= cost
                    position += shares
                    trades.append({
                        "date": date, "type": "buy", "price": price,
                        "shares": shares, "cost": round(cost, 2)
                    })
                    signals.append({"date": date, "signal": "buy", "price": price})

            elif signal == -1 and position > 0:
                revenue = position * price * (1 - commission)
                capital += revenue
                trades.append({
                    "date": date, "type": "sell", "price": price,
                    "shares": position, "revenue": round(revenue, 2)
                })
                signals.append({"date": date, "signal": "sell", "price": price})
                position = 0

            # 记录权益
            total_equity = capital + position * price
            equity_curve.append({
                "date": date,
                "capital": round(capital, 2),
                "position": position,
                "equity": round(total_equity, 2),
                "price": price
            })

        # 最后强制平仓计算最终收益
        final_price = data_with_indicators[-1]["close"]
        final_value = capital + position * final_price
        if position > 0:
            trades.append({
                "date": data_with_indicators[-1]["date"], "type": "force_sell",
                "price": final_price, "shares": position
            })

        # 计算绩效指标
        metrics = self._calculate_metrics(equity_curve, trades, initial_capital, final_value)

        return {
            "success": True,
            "strategy": strategy,
            "initial_capital": initial_capital,
            "final_value": round(final_value, 2),
            "metrics": metrics,
            "trades": trades,
            "total_trades": len([t for t in trades if t["type"] in ("buy", "sell")]),
            "signals": signals,
            "equity_curve": equity_curve[::max(1, len(equity_curve)//100)]  # 采样
        }

    def _calculate_metrics(self, equity_curve: List[Dict], trades: List[Dict],
                           initial: float, final: float) -> Dict[str, Any]:
        """计算绩效指标"""
        total_return = (final - initial) / initial
        days = len(equity_curve)
        years = days / 252

        # 年化收益
        annual_return = (1 + total_return) ** (1 / max(years, 0.01)) - 1 if years > 0 else 0

        # 最大回撤
        peak = equity_curve[0]["equity"]
        max_drawdown = 0
        for point in equity_curve:
            eq = point["equity"]
            peak = max(peak, eq)
            dd = (peak - eq) / peak
            max_drawdown = max(max_drawdown, dd)

        # 胜率
        sells = [t for t in trades if t["type"] == "sell"]
        wins = 0
        total_pnl = 0
        for i in range(0, len(trades) - 1, 2):
            if i + 1 < len(trades) and trades[i]["type"] == "buy" and trades[i+1]["type"] == "sell":
                buy = trades[i]
                sell = trades[i+1]
                pnl = sell["revenue"] - buy["cost"]
                total_pnl += pnl
                if pnl > 0:
                    wins += 1

        win_rate = wins / max(len(sells), 1)
        total_trades = len(sells)

        # 夏普比率（简化）
        returns = []
        for i in range(1, len(equity_curve)):
            r = (equity_curve[i]["equity"] - equity_curve[i-1]["equity"]) / equity_curve[i-1]["equity"]
            returns.append(r)
        if returns:
            avg_r = sum(returns) / len(returns)
            std_r = math.sqrt(sum((r - avg_r)**2 for r in returns) / len(returns)) if len(returns) > 1 else 0.0001
            sharpe = (avg_r * 252) / (std_r * math.sqrt(252)) if std_r > 0 else 0
        else:
            sharpe = 0

        # 风险评估
        risk_level = "低"
        if max_drawdown > 0.3:
            risk_level = "高"
        elif max_drawdown > 0.15:
            risk_level = "中"

        return {
            "total_return": f"{total_return*100:.2f}%",
            "annual_return": f"{annual_return*100:.2f}%",
            "max_drawdown": f"{max_drawdown*100:.2f}%",
            "sharpe_ratio": round(sharpe, 2),
            "win_rate": f"{win_rate*100:.1f}%",
            "total_trades": total_trades,
            "profit_loss": round(total_pnl, 2),
            "risk_level": risk_level
        }

    def generate_report(self, backtest_result: Dict[str, Any], output_path: str = None) -> Dict[str, Any]:
        """生成回测报告（Markdown格式）"""
        if not output_path:
            ts = datetime.now().strftime("%Y%m%d_%H%M%S")
            output_path = f"outputs/quant/report_{ts}.md"

        m = backtest_result.get("metrics", {})
        report = f"""# 📈 量化策略回测报告

**生成时间**: {datetime.now().strftime("%Y-%m-%d %H:%M:%S")}
**策略名称**: {backtest_result.get('strategy', 'unknown')}

## 绩效概览

| 指标 | 数值 |
|------|------|
| 初始资金 | {backtest_result.get('initial_capital', 0):,.2f} |
| 最终权益 | {backtest_result.get('final_value', 0):,.2f} |
| 总收益率 | {m.get('total_return', 'N/A')} |
| 年化收益率 | {m.get('annual_return', 'N/A')} |
| 最大回撤 | {m.get('max_drawdown', 'N/A')} |
| 夏普比率 | {m.get('sharpe_ratio', 'N/A')} |
| 胜率 | {m.get('win_rate', 'N/A')} |
| 总交易次数 | {m.get('total_trades', 0)} |
| 盈亏金额 | {m.get('profit_loss', 0):,.2f} |
| 风险等级 | {m.get('risk_level', '未知')} |

## ⚠️ 风控提示

1. 回测结果不代表未来收益
2. 实盘交易有滑点、冲击成本，实际收益会低于回测
3. 建议先用模拟盘验证1-3个月
4. 单只股票仓位建议不超过20%
5. 单日亏损5%建议强制止损

## 交易记录

| 日期 | 方向 | 价格 | 数量 |
|------|------|------|------|
"""
        for t in backtest_result.get("trades", [])[-20:]:
            report += f"| {t['date']} | {t['type']} | {t['price']} | {t.get('shares', '-')} |\n"

        report += "\n---\n*由uClaw QuantKing自动生成*\n"

        full_out = self.claw_root / output_path
        full_out.parent.mkdir(parents=True, exist_ok=True)
        full_out.write_text(report, encoding="utf-8")

        return {
            "success": True,
            "path": str(full_out.relative_to(self.claw_root)),
            "size": full_out.stat().st_size
        }

    def generate_html_report(self, backtest_result: Dict[str, Any], symbol: str,
                             source: str = "mock", output_path: str = None) -> Dict[str, Any]:
        """生成精美HTML回测报告（带可视化图表）"""
        if not output_path:
            ts = datetime.now().strftime("%Y%m%d_%H%M%S")
            output_path = f"reports/quant_{ts}.html"
        m = backtest_result.get("metrics", {})
        eq = backtest_result.get("equity_curve", [])
        trades = backtest_result.get("trades", [])
        final = backtest_result.get("final_value", 0)
        initial = backtest_result.get("initial_capital", 100000)
        strategy = backtest_result.get("strategy", "ma_cross")
        strat_names = {"ma_cross": "双均线金叉死叉", "rsi_over": "RSI超买超卖", "boll_break": "布林带突破"}
        strat_name = strat_names.get(strategy, strategy)

        # 生成权益曲线SVG
        chart_svg = ""
        if eq:
            vals = [p["equity"] for p in eq]
            mn, mx = min(vals), max(vals)
            rng = mx - mn or 1
            W, H = 760, 280
            pad = 40
            points = []
            for i, v in enumerate(vals):
                x = pad + (W - 2*pad) * i / max(len(vals)-1, 1)
                y = H - pad - (H - 2*pad) * (v - mn) / rng
                points.append(f"{x:.1f},{y:.1f}")
            # 初始资金线
            init_y = H - pad - (H - 2*pad) * (initial - mn) / rng
            poly = " ".join(points)
            area = f"{pad},{H-pad} " + poly + f" {pad+(W-2*pad)},{H-pad}"
            color_up = "#10B981" if final >= initial else "#EF4444"
            chart_svg = f'''<svg viewBox="0 0 {W} {H}" style="width:100%;max-width:800px;height:auto">
  <defs><linearGradient id="eqg" x1="0" y1="0" x2="0" y2="1"><stop offset="0%" stop-color="{color_up}" stop-opacity="0.3"/><stop offset="100%" stop-color="{color_up}" stop-opacity="0.02"/></linearGradient></defs>
  <rect width="{W}" height="{H}" fill="#0f172a" rx="12"/>
  <line x1="{pad}" y1="{init_y:.1f}" x2="{W-pad}" y2="{init_y:.1f}" stroke="#475569" stroke-width="1" stroke-dasharray="4,4"/>
  <text x="{W-pad-5}" y="{init_y-5:.1f}" fill="#64748b" font-size="11" text-anchor="end">初始 {initial:,.0f}</text>
  <polygon points="{area}" fill="url(#eqg)"/>
  <polyline points="{poly}" fill="none" stroke="{color_up}" stroke-width="2.5" stroke-linejoin="round"/>
  <text x="{pad}" y="20" fill="#94a3b8" font-size="12">权益曲线</text>
  <text x="{W-pad}" y="{H-8}" fill="#64748b" font-size="11" text-anchor="end">最新 {final:,.0f}</text>
</svg>'''

        # K线最近数据
        recent_trades_html = ""
        for t in trades[-8:]:
            ttype = "买入" if t["type"]=="buy" else ("卖出" if t["type"]=="sell" else "强平")
            tcolor = "#3B82F6" if ttype=="买入" else "#10B981"
            recent_trades_html += f'<tr><td>{t["date"]}</td><td style="color:{tcolor}">{ttype}</td><td>{t["price"]}</td><td>{t.get("shares","-")}</td></tr>'

        ret_val = (final-initial)/initial*100
        ret_color = "#10B981" if ret_val >= 0 else "#EF4444"

        html = f'''<!DOCTYPE html>
<html lang="zh-CN">
<head>
<meta charset="UTF-8">
<meta name="viewport" content="width=device-width,initial-scale=1">
<title>量化回测报告 - {symbol}</title>
<style>
*{{margin:0;padding:0;box-sizing:border-box}}
body{{font-family:-apple-system,BlinkMacSystemFont,'Segoe UI','PingFang SC',sans-serif;background:#0f172a;color:#e2e8f0;padding:24px}}
.wrap{{max-width:900px;margin:0 auto}}
.header{{display:flex;align-items:center;justify-content:space-between;margin-bottom:32px;padding-bottom:20px;border-bottom:1px solid #1e293b}}
.header h1{{font-size:28px;font-weight:800;background:linear-gradient(135deg,#60A5FA,#38BDF8);-webkit-background-clip:text;-webkit-text-fill-color:transparent}}
.badge{{padding:6px 14px;border-radius:20px;font-size:13px;font-weight:600;background:#1e293b;color:#94a3b8}}
.kpi-grid{{display:grid;grid-template-columns:repeat(auto-fit,minmax(180px,1fr));gap:16px;margin-bottom:28px}}
.kpi{{background:#1e293b;border-radius:14px;padding:20px;border:1px solid #334155}}
.kpi-label{{font-size:12px;color:#64748b;text-transform:uppercase;letter-spacing:1px;margin-bottom:8px}}
.kpi-value{{font-size:28px;font-weight:800}}
.kpi-sub{{font-size:12px;color:#64748b;margin-top:4px}}
.up{{color:#10B981}} .down{{color:#EF4444}} .neutral{{color:#94A3B8}}
.card{{background:#1e293b;border-radius:14px;padding:24px;border:1px solid #334155;margin-bottom:20px}}
.card h2{{font-size:18px;font-weight:700;margin-bottom:16px;display:flex;align-items:center;gap:8px}}
table{{width:100%;border-collapse:collapse;font-size:14px}}
th{{text-align:left;padding:10px 12px;color:#64748b;font-weight:600;border-bottom:1px solid #334155;font-size:12px;text-transform:uppercase;letter-spacing:0.5px}}
td{{padding:10px 12px;border-bottom:1px solid #1e293b}}
.risk-box{{padding:16px;background:rgba(239,68,68,0.1);border-left:3px solid #EF4444;border-radius:0 8px 8px 0;margin-top:16px;font-size:13px;color:#fca5a5;line-height:1.8}}
.risk-box li{{margin-left:20px}}
.footer{{text-align:center;padding:20px;color:#475569;font-size:12px;margin-top:20px}}
</style>
</head>
<body>
<div class="wrap">
  <div class="header">
    <h1>📈 {symbol} 量化回测报告</h1>
    <span class="badge">{datetime.now().strftime("%Y-%m-%d %H:%M")} · {strat_name}</span>
  </div>
  <div class="kpi-grid">
    <div class="kpi"><div class="kpi-label">总收益率</div><div class="kpi-value" style="color:{ret_color}">{ret_val:+.2f}%</div><div class="kpi-sub">初始 {initial:,.0f} → 最终 {final:,.0f}</div></div>
    <div class="kpi"><div class="kpi-label">年化收益</div><div class="kpi-value {('up' if float(m.get('annual_return','0%').replace('%',''))>=0 else 'down')}">{m.get('annual_return','N/A')}</div></div>
    <div class="kpi"><div class="kpi-label">最大回撤</div><div class="kpi-value down">{m.get('max_drawdown','N/A')}</div></div>
    <div class="kpi"><div class="kpi-label">夏普比率</div><div class="kpi-value {('up' if float(m.get('sharpe_ratio',0))>=1 else 'neutral')}">{m.get('sharpe_ratio','N/A')}</div></div>
    <div class="kpi"><div class="kpi-label">胜率</div><div class="kpi-value up">{m.get('win_rate','N/A')}</div><div class="kpi-sub">{m.get('total_trades',0)}笔交易</div></div>
    <div class="kpi"><div class="kpi-label">风险等级</div><div class="kpi-value {('down' if m.get('risk_level')=='高' else 'neutral')}">{m.get('risk_level','未知')}</div></div>
  </div>
  <div class="card">
    <h2>📊 权益曲线</h2>
    {chart_svg}
  </div>
  <div class="card">
    <h2>📋 最近交易</h2>
    <table><thead><tr><th>日期</th><th>方向</th><th>价格</th><th>数量</th></tr></thead><tbody>{recent_trades_html}</tbody></table>
  </div>
  <div class="card">
    <h2>⚠️ 风控提示</h2>
    <div class="risk-box">
      <ul>
        <li>回测结果不代表未来收益，市场有风险</li>
        <li>实盘有滑点冲击成本，实际收益低于回测</li>
        <li>建议模拟盘验证1-3个月再实盘</li>
        <li>单票仓位不超20%，单日亏损5%强制止损</li>
      </ul>
    </div>
  </div>
  <div class="footer">uClaw v4.1 QuantKing · 数据源: {source} · 自动生成</div>
</div>
</body>
</html>'''
        full_out = self.claw_root / output_path
        full_out.parent.mkdir(parents=True, exist_ok=True)
        full_out.write_text(html, encoding="utf-8")
        return {"success": True, "path": str(full_out.relative_to(self.claw_root)).replace("\\","/"), "size": full_out.stat().st_size}


def register_tools(tb):
    """注册金融工具到工具总线"""
    from pathlib import Path
    ft = FinanceTools(tb.claw_root)

    def _fix_path(result, key="path"):
        p = result.get(key)
        if p:
            try:
                pp = Path(p)
                if not pp.is_absolute():
                    pp = Path(tb.claw_root) / pp
                rel = str(pp.resolve().relative_to(Path(tb.claw_root).resolve())).replace(chr(92), "/")
                result[key] = rel
            except Exception:
                pass
        return result

    def fetch_stock(symbol, period="1y", interval="1d"):
        result = ft.fetch_stock_data(symbol, period, interval)
        if not result.get("success"):
            return result
        data = result.get("data", result)
        is_mock = data.get("source") == "mock" if isinstance(data, dict) else False
        if is_mock:
            result["warning"] = "⚠️ 当前为模拟数据，非真实行情！配置tushare token或安装akshare后可获取真实数据。"
        return result

    def calc_indicators(symbol, period="1y"):
        """计算技术指标：MA/RSI/MACD/布林带"""
        data = ft.fetch_stock_data(symbol, period)
        if not data.get("success"):
            return {"success": False, "error": "数据获取失败"}
        kline = data.get("data", [])
        ind = ft.calculate_indicators(kline)
        if ind.get("success"):
            if data.get("source") == "mock":
                ind["warning"] = "⚠️ 基于模拟数据计算"
        return ind

    def backtest(symbol, strategy="ma_cross", initial_capital=100000, period="1y"):
        """量化策略回测：ma_cross(均线交叉)/rsi_over(RSI超买超卖)/boll_break(布林突破)"""
        data = ft.fetch_stock_data(symbol, period)
        if not data.get("success"):
            return {"success": False, "error": "数据获取失败"}
        is_mock = data.get("source") == "mock"
        kline = data.get("data", [])
        ind = ft.calculate_indicators(kline)
        if not ind.get("success"):
            return {"success": False, "error": "指标计算失败"}
        ind_data = ind.get("data", kline)
        bt = ft.run_backtest(ind_data, strategy, initial_capital)
        if bt.get("success"):
            report = ft.generate_report(bt)
            html_report = ft.generate_html_report(bt, symbol, data.get("source", "unknown"))
            artifacts = []
            if report.get("path"):
                rp = _fix_path(report)
                artifacts.append(rp["path"])
            if html_report.get("path"):
                hp = _fix_path(html_report)
                artifacts.append(hp["path"])
            warning = "⚠️ 基于模拟数据回测，结果仅供参考" if is_mock else None
            return {"success": True,
                    "data": {"summary": bt.get("metrics", {}), "strategy": strategy},
                    "artifacts": artifacts,
                    "warning": warning}
        return bt

    tb.register("fetch_stock", fetch_stock, "Fetch stock/crypto K-line data (A-share: 600519, US: AAPL)",
                {"symbol": {"type": "string", "description": "Stock symbol, e.g. 600519/AAPL/000001"},
                 "period": {"type": "string", "description": "Period: 1mo/3mo/6mo/1y/2y/5y"},
                 "interval": {"type": "string", "description": "Interval: 1d/1wk/1mo"}})
    tb.register("calc_indicators", calc_indicators, "Calculate technical indicators (MA/RSI/MACD/Bollinger)",
                {"symbol": {"type": "string", "description": "Stock symbol"},
                 "period": {"type": "string", "description": "Data period (default 1y)"}})
    tb.register("quant_backtest", backtest, "Run quantitative strategy backtest and generate HTML report",
                {"symbol": {"type": "string", "description": "Stock symbol"},
                 "strategy": {"type": "string", "description": "Strategy: ma_cross/rsi_over/boll_break"},
                 "initial_capital": {"type": "number", "description": "Initial capital (default 100000)"},
                 "period": {"type": "string", "description": "Backtest period (default 1y)"}})
    return ft
