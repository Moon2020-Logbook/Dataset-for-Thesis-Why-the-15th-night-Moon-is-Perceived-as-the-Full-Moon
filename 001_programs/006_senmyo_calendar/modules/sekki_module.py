from decimal import Decimal
from typing import NamedTuple, List
from datetime import date, timedelta
from toji_module import get_senmyo_toji
from eto_module import calc_eto, EtoResult

class SekkiEntry(NamedTuple):
    name: str
    eto_info: EtoResult
    gregorian_date: str

# 第11表に基づく節気間の加減数
# 統法 = 8400, 5秒 = 0.625分
V1 = Decimal("14") * 8400 + Decimal("4235.625")
V2 = Decimal("14") * 8400 + Decimal("5235.625")
V3 = Decimal("14") * 8400 + Decimal("6235.625")
V4 = Decimal("14") * 8400 + Decimal("7235.625")
V5 = Decimal("15") * 8400 + Decimal("35.625")
V6 = Decimal("15") * 8400 + Decimal("1235.625")
V7 = Decimal("15") * 8400 + Decimal("2435.625")
V8 = Decimal("15") * 8400 + Decimal("3635.625")
V9 = Decimal("15") * 8400 + Decimal("4835.625")
V10 = Decimal("15") * 8400 + Decimal("5835.625")
V11 = Decimal("15") * 8400 + Decimal("6835.625")
V12 = Decimal("15") * 8400 + Decimal("7835.625")

# 冬至から次の冬至までの24個の間隔シーケンス
INTERVALS = [
    V1, V2, V3, V4, V5, V6, V7, V8, V9, V10, V11, V12,  # 冬至 -> 夏至
    V12, V11, V10, V9, V8, V7, V6, V5, V4, V3, V2, V1   # 夏至 -> 冬至
]

# 節気名のリスト
SEKKI_NAMES = [
    "冬至", "小寒", "大寒", "立春", "雨水", "啓蟄", "春分", "清明", "穀雨", "立夏", "小満", "芒種",
    "夏至", "小暑", "大暑", "立秋", "処暑", "白露", "秋分", "寒露", "霜降", "立冬", "小雪", "大雪"
]

def get_24_sekki(year: int) -> List[SekkiEntry]:
    # 1. 起点として「ターゲット年の前年」の冬至を取得
    prev_toji = get_senmyo_toji(year - 1)
    base_date = date(683, 12, 19)
    
    days_since_base = (date.fromisoformat(prev_toji.gregorian_date) - base_date).days
    current_pts = Decimal(days_since_base + 42) * 8400 + prev_toji.eto_info.shoyo
    
    # 2. 前年冬至から2年分（48節気）積み上げ計算を行う
    all_results = []
    
    # 2年分（前年冬至〜翌々年冬至まで）回す
    for cycle in range(2):
        for i in range(24):
            # 現在のポイントから情報を生成
            current_days = int(current_pts // 8400)
            target_date = base_date + timedelta(days=current_days - 42) # 42日分オフセットを戻す
            
            # 節気名にラベル付け
            name = SEKKI_NAMES[i]
            if cycle == 1 and name == "冬至":
                name = "冬至"  # ターゲット年
            elif cycle == 2 and name == "冬至":
                name = "冬至"    # 翌年
            
            all_results.append(SekkiEntry(
                name=name,
                eto_info=calc_eto(current_pts),
                gregorian_date=target_date.strftime("%Y-%m-%d")
            ))
            
            # 次の節気へ進む
            current_pts += INTERVALS[i]
            
    # 最後に「翌年の冬至」を追加
    final_toji_days = int(current_pts // 8400)
    final_toji_date = base_date + timedelta(days=final_toji_days - 42)
    all_results.append(SekkiEntry(
        name="冬至",
        eto_info=calc_eto(current_pts),
        gregorian_date=final_toji_date.strftime("%Y-%m-%d")
    ))

    # 3. 指定された範囲（前年の霜降 〜 翌年の冬至）を抽出
    # インデックス20（前年霜降）から最後まで
    return all_results[20:]

if __name__ == "__main__":
    year = 1650
    results = get_24_sekki(year)
    print(f"{'節気':<10} | {'日付':<12} | {'干支':<4} | {'大余':<4} | {'小余':<10}")
    print("-" * 70)
    for s in results:
        print(f"{s.name:<10} | {s.gregorian_date:<12} | {s.eto_info.eto_name:<4} | {s.eto_info.daiyo:<4} | {s.eto_info.shoyo}")