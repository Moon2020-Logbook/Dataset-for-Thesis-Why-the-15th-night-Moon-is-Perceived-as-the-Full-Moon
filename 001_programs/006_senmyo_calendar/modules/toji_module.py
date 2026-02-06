from decimal import Decimal
from typing import NamedTuple
from datetime import date, timedelta
from warizan_module import warizan
from eto_module import calc_eto, EtoResult

class SolsticeResult(NamedTuple):
    eto_info: EtoResult  # eto_moduleから返される結果オブジェクト
    gregorian_date: str  # 西暦日付 (YYYY-MM-DD)

def get_senmyo_toji(year: int) -> SolsticeResult:
    """
    宣明暦に基づき、指定された西暦年の天正冬至を計算する。
    基準点: 西暦1244年（天正冬至は1243年12月23日、小余=0、大余=42）
    """
    # 定数定義
    BASE_SEKKINEN = 7070138
    SHUNSHU = 504000  # 旬周 (60日 × 8400)
    TSUYO = 44055     # 通余
    TOHO = 8400       # 統法 (1日)
    SHOSAI = 3068055  # 章歳 (1年の長さポイント)

    # --- 1. 大余・小余の計算 (宣明暦の基本アルゴリズム) ---
    # 822年を基準とした積年
    sekkinen = BASE_SEKKINEN + (year - 822)
    
    fujin1 = warizan(sekkinen, SHUNSHU).r
    temp2 = fujin1 * TSUYO
    fujin2 = warizan(temp2, SHUNSHU).r
    
    # 割り算の余りである fujin2 (合計ポイント) を eto_module に渡す
    # ここで内部的に 8400 で割られ、大余と小数点3桁の小余が算出される
    eto_info = calc_eto(Decimal(fujin2))

    # --- 2. 西暦日付の計算 (1243/12/23を基準とした積み上げ) ---
    REFERENCE_YEAR = 1244
    BASE_DATE = date(1243, 12, 23)
    
    diff_years = year - REFERENCE_YEAR
    total_days = (diff_years * SHOSAI) // TOHO
    
    target_date = BASE_DATE + timedelta(days=int(total_days))
    
    return SolsticeResult(
        eto_info=eto_info, 
        gregorian_date=target_date.strftime("%Y-%m-%d")
    )

# --- toji_main.py の内容を統合 ---
if __name__ == "__main__":
    target_year = 1650
    result = get_senmyo_toji(target_year)

    print(f"入力年: {target_year}")
    print(f"干支: {result.eto_info.eto_name}")       # 干支名を表示
    print(f"大余: {result.eto_info.daiyo}")          # 整数表示
    print(f"小余: {result.eto_info.shoyo}")          # Decimal 3桁表示
    print(f"冬至の日付: {result.gregorian_date}")

    # デバッグ用に構造体全体を表示
    print(f"\nデバッグ用全データ: {result}")