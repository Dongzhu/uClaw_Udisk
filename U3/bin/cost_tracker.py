#!/usr/bin/env python3
# -*- coding: utf-8 -*-
"""
uClaw v3.0 Token成本智能追踪与优化系统
实时监控Token使用，智能推荐最优模型，成本预警
"""

import json
import os
import sqlite3
from datetime import datetime, timedelta
from pathlib import Path
from typing import Dict, List, Optional, Tuple
from dataclasses import dataclass, asdict


@dataclass
class ModelPricing:
    """模型价格配置（每百万Token）"""
    model_name: str
    input_price: float  # 输入价格，美元/百万Token
    output_price: float  # 输出价格，美元/百万Token
    context_window: int  # 上下文窗口
    quality_tier: str  # quality tier: premium/high/standard/free/local
    strengths: List[str]  # 擅长领域


class CostTracker:
    """Token成本追踪器"""
    
    # 模型价格表（2025年价格）
    MODEL_PRICES: Dict[str, ModelPricing] = {
        # ---- 旗舰模型 ----
        "claude-opus-4": ModelPricing("claude-opus-4", 15.0, 75.0, 200000, "premium", ["reasoning", "writing", "agent"]),
        "claude-sonnet-4": ModelPricing("claude-sonnet-4", 3.0, 15.0, 200000, "premium", ["coding", "analysis", "general"]),
        "claude-haiku-4": ModelPricing("claude-haiku-4", 0.25, 1.25, 200000, "high", ["fast", "simple"]),
        "gpt-5": ModelPricing("gpt-5", 10.0, 30.0, 128000, "premium", ["general", "reasoning"]),
        "gpt-4o": ModelPricing("gpt-4o", 2.5, 10.0, 128000, "high", ["vision", "general"]),
        "gpt-4o-mini": ModelPricing("gpt-4o-mini", 0.15, 0.60, 128000, "standard", ["fast", "simple"]),
        "o3": ModelPricing("o3", 12.0, 60.0, 200000, "premium", ["reasoning", "math", "science"]),
        "o1": ModelPricing("o1", 15.0, 60.0, 128000, "premium", ["reasoning"]),
        "gemini-2.5-pro": ModelPricing("gemini-2.5-pro", 1.25, 10.0, 1000000, "premium", ["long-context", "multimodal", "science"]),
        "gemini-2.5-flash": ModelPricing("gemini-2.5-flash", 0.15, 0.60, 1000000, "standard", ["fast", "free"]),
        "grok-4": ModelPricing("grok-4", 3.0, 15.0, 131072, "premium", ["real-time", "social"]),
        
        # ---- 国产模型 ----
        "qwen3-235b": ModelPricing("qwen3-235b", 0.7, 2.1, 131072, "high", ["chinese", "general"]),
        "qwen-flash": ModelPricing("qwen-flash", 0.0, 0.0, 131072, "free", ["free", "fast", "chinese"]),
        "qwen-long": ModelPricing("qwen-long", 0.5, 2.0, 10000000, "high", ["long-context", "chinese"]),
        "deepseek-v3": ModelPricing("deepseek-v3", 0.14, 0.28, 128000, "high", ["coding", "chinese", "cheap"]),
        "deepseek-r1": ModelPricing("deepseek-r1", 0.55, 2.19, 128000, "high", ["reasoning", "math"]),
        "glm-4-plus": ModelPricing("glm-4-plus", 5.0, 5.0, 128000, "high", ["general"]),
        "glm-4-flash": ModelPricing("glm-4-flash", 0.0, 0.0, 128000, "free", ["free", "fast"]),
        "kimi-k2": ModelPricing("kimi-k2", 1.0, 3.0, 200000, "high", ["long-context", "chinese"]),
        "doubao-pro": ModelPricing("doubao-pro", 0.8, 2.0, 32000, "high", ["general"]),
        "hunyuan-pro": ModelPricing("hunyuan-pro", 1.0, 2.0, 32000, "high", ["general"]),
        "ernie-4.0": ModelPricing("ernie-4.0", 12.0, 12.0, 128000, "high", ["general"]),
        
        # ---- 本地模型 ----
        "local-qwen3-8b": ModelPricing("local-qwen3-8b", 0.0, 0.0, 32768, "local", ["offline", "free"]),
        "local-deepseek-r1-7b": ModelPricing("local-deepseek-r1-7b", 0.0, 0.0, 32768, "local", ["offline", "free", "reasoning"]),
    }

    def __init__(self, u3_root: Optional[str] = None):
        if u3_root is None:
            script_dir = Path(__file__).parent
            u3_root = script_dir.parent
        self.u3_root = Path(u3_root)
        self.db_path = self.u3_root / "data" / "cost_tracking.db"
        self.db_path.parent.mkdir(parents=True, exist_ok=True)
        self._init_db()
        
        # 月度预算（美元）
        self.monthly_budget = float(os.environ.get("MAX_MONTHLY_BUDGET", 10.0))
        self.usd_to_cny = 7.2

    def _init_db(self):
        """初始化数据库"""
        conn = sqlite3.connect(str(self.db_path))
        cursor = conn.cursor()
        cursor.execute("""
            CREATE TABLE IF NOT EXISTS usage_log (
                id INTEGER PRIMARY KEY AUTOINCREMENT,
                timestamp DATETIME DEFAULT CURRENT_TIMESTAMP,
                model TEXT NOT NULL,
                prompt_tokens INTEGER,
                completion_tokens INTEGER,
                total_tokens INTEGER,
                cost_usd REAL,
                cost_cny REAL,
                task_type TEXT,
                agent TEXT
            )
        """)
        cursor.execute("""
            CREATE INDEX IF NOT EXISTS idx_timestamp ON usage_log(timestamp)
        """)
        cursor.execute("""
            CREATE INDEX IF NOT EXISTS idx_model ON usage_log(model)
        """)
        conn.commit()
        conn.close()

    def log_usage(self, model: str, prompt_tokens: int, completion_tokens: int,
                  task_type: str = "chat", agent: str = "user") -> Dict:
        """记录一次模型调用"""
        pricing = self.MODEL_PRICES.get(model, self.MODEL_PRICES["glm-4-flash"])
        total_tokens = prompt_tokens + completion_tokens
        cost_usd = (prompt_tokens * pricing.input_price + completion_tokens * pricing.output_price) / 1_000_000
        cost_cny = cost_usd * self.usd_to_cny
        
        conn = sqlite3.connect(str(self.db_path))
        cursor = conn.cursor()
        cursor.execute("""
            INSERT INTO usage_log (model, prompt_tokens, completion_tokens, total_tokens,
                                  cost_usd, cost_cny, task_type, agent)
            VALUES (?, ?, ?, ?, ?, ?, ?, ?)
        """, (model, prompt_tokens, completion_tokens, total_tokens,
              cost_usd, cost_cny, task_type, agent))
        conn.commit()
        conn.close()
        
        # 检查预算
        budget_status = self.check_budget()
        
        return {
            "model": model,
            "total_tokens": total_tokens,
            "cost_usd": cost_usd,
            "cost_cny": cost_cny,
            "budget_warning": budget_status["warning"]
        }

    def check_budget(self) -> Dict:
        """检查月度预算使用情况"""
        conn = sqlite3.connect(str(self.db_path))
        cursor = conn.cursor()
        
        month_start = datetime.now().replace(day=1, hour=0, minute=0, second=0, microsecond=0)
        cursor.execute("""
            SELECT SUM(total_tokens), SUM(cost_usd), SUM(cost_cny), COUNT(*)
            FROM usage_log WHERE timestamp >= ?
        """, (month_start.isoformat(),))
        
        row = cursor.fetchone()
        conn.close()
        
        total_tokens = row[0] or 0
        total_cost_usd = row[1] or 0
        total_cost_cny = row[2] or 0
        total_calls = row[3] or 0
        
        usage_pct = (total_cost_usd / self.monthly_budget * 100) if self.monthly_budget > 0 else 0
        
        warning = None
        if usage_pct >= 90:
            warning = f"⚠️ 预算预警：本月已使用 ${total_cost_usd:.2f} (¥{total_cost_cny:.1f})，占预算 {usage_pct:.0f}%，建议切换到免费模型！"
        elif usage_pct >= 70:
            warning = f"注意：本月已使用 ${total_cost_usd:.2f} (¥{total_cost_cny:.1f})，占预算 {usage_pct:.0f}%"
        
        return {
            "monthly_budget_usd": self.monthly_budget,
            "monthly_budget_cny": self.monthly_budget * self.usd_to_cny,
            "spent_usd": total_cost_usd,
            "spent_cny": total_cost_cny,
            "total_tokens": total_tokens,
            "total_calls": total_calls,
            "usage_percent": usage_pct,
            "warning": warning
        }

    def recommend_model(self, task_type: str, complexity: str = "medium",
                       need_chinese: bool = False, long_context: bool = False,
                       budget_mode: str = "normal") -> List[Dict]:
        """智能推荐最优模型
        
        budget_mode: economize(极致省钱)/normal(平衡)/performance(性能优先)
        """
        candidates = []
        
        for name, p in self.MODEL_PRICES.items():
            score = 0
            reasons = []
            
            # 匹配任务类型
            if task_type in p.strengths:
                score += 30
                reasons.append(f"擅长{task_type}")
            
            # 中文需求
            if need_chinese and "chinese" in p.strengths:
                score += 20
                reasons.append("中文优化")
            
            # 长上下文
            if long_context and ("long-context" in p.strengths or p.context_window >= 1000000):
                score += 25
                reasons.append(f"支持长上下文({p.context_window//1000}K)")
            
            # 免费模型加分
            if p.quality_tier == "free":
                score += 50 if budget_mode == "economize" else 20
                reasons.append("完全免费")
            elif p.quality_tier == "local":
                score += 40 if budget_mode == "economize" else 10
                reasons.append("本地离线零费用")
            
            # 价格因素
            avg_price = (p.input_price + p.output_price) / 2
            if avg_price == 0:
                price_score = 100
            elif avg_price < 0.5:
                price_score = 80
                reasons.append("价格极低")
            elif avg_price < 2:
                price_score = 60
                reasons.append("性价比高")
            elif avg_price < 5:
                price_score = 40
            else:
                price_score = 20 if budget_mode != "performance" else 50
            
            if budget_mode == "economize":
                score += price_score * 0.5
            elif budget_mode == "performance":
                # 性能优先，质量等级加分
                tier_scores = {"premium": 50, "high": 35, "standard": 20, "free": 10, "local": 15}
                score += tier_scores.get(p.quality_tier, 10) * 0.6
            else:
                score += price_score * 0.3 + ({"premium": 30, "high": 25, "standard": 15, "free": 10, "local": 10}[p.quality_tier]) * 0.3
            
            # 复杂度匹配
            if complexity == "simple" and p.quality_tier in ["free", "standard", "local"]:
                score += 15
            elif complexity == "complex" and p.quality_tier in ["premium", "high"]:
                score += 15
            
            candidates.append({
                "model": name,
                "score": score,
                "tier": p.quality_tier,
                "price_per_mtok": f"${p.input_price}/${p.output_price}",
                "context_window": p.context_window,
                "reasons": reasons,
                "pricing": p
            })
        
        # 按得分排序
        candidates.sort(key=lambda x: x["score"], reverse=True)
        return candidates[:5]

    def get_usage_stats(self, days: int = 7) -> Dict:
        """获取使用统计"""
        conn = sqlite3.connect(str(self.db_path))
        cursor = conn.cursor()
        
        start_date = (datetime.now() - timedelta(days=days)).isoformat()
        
        # 按模型统计
        cursor.execute("""
            SELECT model, SUM(total_tokens), SUM(cost_cny), COUNT(*)
            FROM usage_log WHERE timestamp >= ?
            GROUP BY model ORDER BY SUM(cost_cny) DESC
        """, (start_date,))
        by_model = [{"model": r[0], "tokens": r[1], "cost_cny": r[2] or 0, "calls": r[3]} for r in cursor.fetchall()]
        
        # 按天统计
        cursor.execute("""
            SELECT DATE(timestamp), SUM(total_tokens), SUM(cost_cny)
            FROM usage_log WHERE timestamp >= ?
            GROUP BY DATE(timestamp) ORDER BY DATE(timestamp)
        """, (start_date,))
        by_day = [{"date": r[0], "tokens": r[1], "cost_cny": r[2] or 0} for r in cursor.fetchall()]
        
        # 按Agent统计
        cursor.execute("""
            SELECT agent, SUM(total_tokens), SUM(cost_cny), COUNT(*)
            FROM usage_log WHERE timestamp >= ?
            GROUP BY agent ORDER BY SUM(cost_cny) DESC
        """, (start_date,))
        by_agent = [{"agent": r[0], "tokens": r[1], "cost_cny": r[2] or 0, "calls": r[3]} for r in cursor.fetchall()]
        
        conn.close()
        
        return {
            "period_days": days,
            "by_model": by_model,
            "by_day": by_day,
            "by_agent": by_agent
        }

    def print_report(self):
        """打印成本报告"""
        budget = self.check_budget()
        stats = self.get_usage_stats(7)
        
        print("\n" + "="*60)
        print("uClaw v3.0 Token成本报告")
        print("="*60)
        
        print(f"\n【本月预算】")
        print(f"  预算: ${budget['monthly_budget_usd']:.2f} (¥{budget['monthly_budget_cny']:.1f})")
        print(f"  已用: ${budget['spent_usd']:.4f} (¥{budget['spent_cny']:.2f})")
        print(f"  占比: {budget['usage_percent']:.1f}%")
        print(f"  调用次数: {budget['total_calls']}")
        print(f"  总Token: {budget['total_tokens']:,}")
        
        if budget['warning']:
            print(f"\n  {budget['warning']}")
        
        print(f"\n【近7天模型使用TOP5】")
        for i, m in enumerate(stats['by_model'][:5], 1):
            print(f"  {i}. {m['model']:25s} | {m['tokens']:>8,} tokens | ¥{m['cost_cny']:.3f} | {m['calls']}次")
        
        print(f"\n【省钱建议】")
        print("  1. 简单问题优先使用 qwen-flash / glm-4-flash (完全免费)")
        print("  2. 代码任务使用 deepseek-v3 (性价比之王)")
        print("  3. 中文任务优先 qwen3 系列")
        print("  4. 开启语义缓存可节省 60-90% 重复请求")
        print("  5. 离线场景使用本地 Ollama 模型")
        print("="*60 + "\n")


# 快捷函数
def get_tracker() -> CostTracker:
    return CostTracker()


if __name__ == "__main__":
    tracker = CostTracker()
    tracker.print_report()
