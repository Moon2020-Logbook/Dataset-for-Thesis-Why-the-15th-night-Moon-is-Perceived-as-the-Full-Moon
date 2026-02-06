from decimal import Decimal
from typing import NamedTuple, List
from datetime import date, timedelta
from eto_module import calc_eto, EtoResult
from warizan_module import warizan  # 追加
from sekki_module import get_24_sekki
import importlib

class SyzygyEntry(NamedTuple):
    name: str           # "経朔"
    eto_info: EtoResult # 経朔の干支・大余・小余
    gregorian_date: str # 西暦日付
    prev_sekki_name: str # 直前の24節気名
    diff_eto: EtoResult   # 節気との差（大小余）
    junyo: Decimal      # 閏余 [追加]

def get_mean_syzygy(year: int) -> List[SyzygyEntry]:
    # 基準点: 西暦666年11月6日
    BASE_DATE = date(666, 11, 6)
    LUNAR_MONTH_POINTS = Decimal("248057") # 29日 4457分
    TOHO = 8400

    # 1. 24節気のリストを取得 (前年霜降〜当年冬至を含むリスト)
    sekki_list = get_24_sekki(year)
    
    # 天正冬至 (ターゲット年の冬至) は sekki_list[4] に相当する
    # (20:霜降, 21:立冬, 22:小雪, 23:大雪, 0:冬至)
    target_toji_sekki = sekki_list[4]
    
    def parse_iso(d_str):
        parts = d_str.split('-')
        return date(int(parts[0]), int(parts[1]), int(parts[2]))

    start_date = parse_iso(sekki_list[0].gregorian_date)
    end_date = parse_iso(sekki_list[-1].gregorian_date)

    # 2. 経朔の基本リストを作成
    temp_results = []
    days_to_start = (start_date - BASE_DATE).days
    n = int((Decimal(days_to_start) * TOHO) // LUNAR_MONTH_POINTS)
    
    while True:
        total_points = Decimal(n) * LUNAR_MONTH_POINTS
        days_offset = int(total_points // TOHO)
        current_date = BASE_DATE + timedelta(days=days_offset)
        syzygy_shoyo = total_points % TOHO
        
        if current_date > end_date:
            break
            
        if current_date >= start_date:
            # 直前の24節気を探す
            last_sekki = sekki_list[0]
            for s in sekki_list:
                s_date = parse_iso(s.gregorian_date)
                if s_date < current_date or (s_date == current_date and s.eto_info.shoyo <= syzygy_shoyo):
                    last_sekki = s
                else:
                    break
            
            diff_days = (current_date - parse_iso(last_sekki.gregorian_date)).days
            diff_points = Decimal(diff_days * TOHO) + (syzygy_shoyo - last_sekki.eto_info.shoyo)
            diff_eto = calc_eto(diff_points)
            syzygy_eto = calc_eto(total_points + (Decimal("30") * TOHO))
            
            temp_results.append({
                "name": "経朔",
                "eto_info": syzygy_eto,
                "gregorian_date": current_date.isoformat(),
                "prev_sekki_name": last_sekki.name,
                "diff_eto": diff_eto,
                "shoyo_raw": syzygy_shoyo # 比較用
            })
        n += 1

    # 3. 閏余の計算
    # 天正冬至直前の経朔を特定する
    toji_date = parse_iso(target_toji_sekki.gregorian_date)
    toji_shoyo = target_toji_sekki.eto_info.shoyo
    
    base_idx = -1
    for i, res in enumerate(temp_results):
        r_date = parse_iso(res["gregorian_date"])
        if r_date < toji_date or (r_date == toji_date and res["shoyo_raw"] <= toji_shoyo):
            base_idx = i
        else:
            break
    
    # 天正閏余の算出 (warizanを使用)
    tensho_junyo = warizan(91371 * year - 33484, 248057).r
    
    # 4. 全経朔に閏余を割り当て (基準から積み上げ/差し引き)
    final_results = []
    for i, res in enumerate(temp_results):
        # 基準インデックスからの距離(月数)に応じて積み上げる
        month_diff = i - base_idx
        current_junyo = tensho_junyo - (Decimal(month_diff) * LUNAR_MONTH_POINTS)
        
        final_results.append(SyzygyEntry(
            name=res["name"],
            eto_info=res["eto_info"],
            gregorian_date=res["gregorian_date"],
            prev_sekki_name=res["prev_sekki_name"],
            diff_eto=res["diff_eto"],
            junyo=current_junyo
        ))
        
    return final_results

if __name__ == "__main__":
    target_year = 1650
    syzygies = get_mean_syzygy(target_year)
    
    print(f"{target_year}年周辺の経朔 (天正冬至基準 閏余計算)")
    print(f"{'項目':<4} | {'日付':<10} | {'干支':<3} | {'大余':<2} | {'小余':<7} | {'直前節気':<6} | {'節気差 (日数部)':<8} | {'節気差 (小余)':<8} | {'閏余'}")
    print("-" * 115)
    for s in syzygies:
        print(f"{s.name:<4} | {s.gregorian_date:<10} | {s.eto_info.eto_name:<3} | {s.eto_info.daiyo:>2} | {s.eto_info.shoyo:>7.3f} | {s.prev_sekki_name:<6} | {s.diff_eto.daiyo:<4} | {s.diff_eto.shoyo:>8.3f} | {s.junyo}")